#!/usr/bin/env python3
import numpy as np
import open3d as o3d
import argparse
import os
import threading
import time
from scipy.spatial.transform import Rotation as R

# ROS2 imports
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CameraInfo
from cv_bridge import CvBridge


class PointCloudVisualizerROS2(Node):
    """RGB点云可视化器 (ROS2版本)，支持手眼标定变换"""
    
    def __init__(self, calibration_file: str = None, depth_scale: float = 0.001):
        super().__init__('pointcloud_visualizer')
        
        self.depth_scale = depth_scale
        self.calibration_transform = np.eye(4)
        
        # 加载标定结果
        if calibration_file and os.path.exists(calibration_file):
            self.load_calibration(calibration_file)
        else:
            self.get_logger().info("未提供标定文件，使用单位变换矩阵")
        
        # CV Bridge
        self.bridge = CvBridge()
        
        # 图像缓存
        self.color_image = None
        self.depth_image = None
        self.camera_info_received = False
        self.fx = None
        self.fy = None
        self.cx = None
        self.cy = None
        
        # 锁
        self.lock = threading.Lock()
        
        # 订阅话题
        self.color_sub = self.create_subscription(
            Image,
            '/camera/color/image_raw',
            self.color_callback,
            10
        )
        
        self.depth_sub = self.create_subscription(
            Image,
            '/camera/aligned_depth_to_color/image_raw',
            self.depth_callback,
            10
        )
        
        self.camera_info_sub = self.create_subscription(
            CameraInfo,
            '/camera/aligned_depth_to_color/camera_info',
            self.camera_info_callback,
            10
        )
        
        self.get_logger().info("ROS2点云可视化节点已启动")
        self.get_logger().info("等待相机数据...")
        
    def load_calibration(self, calibration_file: str):
        """加载手眼标定结果"""
        self.get_logger().info(f"加载标定文件: {calibration_file}")
        
        try:
            with open(calibration_file, 'r') as f:
                content = f.read()
            
            translation = {}
            rotation = {}
            
            lines = content.strip().split('\n')
            current_section = None
            
            for line in lines:
                line = line.strip()
                if line.startswith('Translation'):
                    current_section = 'translation'
                elif line.startswith('Rotation'):
                    current_section = 'rotation'
                elif line and current_section:
                    if ':' in line:
                        line = line.rstrip(')')
                        key, value = line.split(':')
                        key = key.strip()
                        value = float(value.strip())
                        if current_section == 'translation':
                            translation[key] = value
                        else:
                            rotation[key] = value
            
            tx = translation.get('x', 0)
            ty = translation.get('y', 0)
            tz = translation.get('z', 0)
            
            qx = rotation.get('x', 0)
            qy = rotation.get('y', 0)
            qz = rotation.get('z', 0)
            qw = rotation.get('w', 1)
            
            r = R.from_quat([qx, qy, qz, qw])
            rotation_matrix = r.as_matrix()
            
            self.calibration_transform = np.eye(4)
            self.calibration_transform[:3, :3] = rotation_matrix
            self.calibration_transform[:3, 3] = [tx, ty, tz]
            
            self.get_logger().info("标定变换矩阵:")
            print(self.calibration_transform)
            self.get_logger().info(f"平移: ({tx:.4f}, {ty:.4f}, {tz:.4f})")
            self.get_logger().info(f"四元数: ({qx:.4f}, {qy:.4f}, {qz:.4f}, {qw:.4f})")
            
        except Exception as e:
            self.get_logger().error(f"加载标定文件失败: {e}")
            self.calibration_transform = np.eye(4)
    
    def color_callback(self, msg):
        """RGB图像回调"""
        try:
            with self.lock:
                self.color_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        except Exception as e:
            self.get_logger().error(f"处理RGB图像失败: {e}")
    
    def depth_callback(self, msg):
        """深度图像回调"""
        try:
            with self.lock:
                self.depth_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
        except Exception as e:
            self.get_logger().error(f"处理深度图像失败: {e}")
    
    def camera_info_callback(self, msg):
        """相机内参回调"""
        if not self.camera_info_received:
            self.fx = msg.k[0]
            self.fy = msg.k[4]
            self.cx = msg.k[2]
            self.cy = msg.k[5]
            self.camera_info_received = True
            self.get_logger().info(f"相机内参: fx={self.fx:.2f}, fy={self.fy:.2f}, cx={self.cx:.2f}, cy={self.cy:.2f}")
    
    def get_rgbd_frame(self):
        """获取当前RGB-D帧"""
        with self.lock:
            if self.color_image is None or self.depth_image is None:
                return None, None
            return self.color_image.copy(), self.depth_image.copy()
    
    def is_ready(self):
        """检查是否准备就绪"""
        return (self.color_image is not None and 
                self.depth_image is not None and 
                self.camera_info_received)
    
    def create_pointcloud(self, color_image, depth_image, apply_transform: bool = True,
                          depth_min: float = 0.1, depth_max: float = 3.0):
        """从RGB-D图像创建点云"""
        height, width = depth_image.shape
        
        u = np.arange(width)
        v = np.arange(height)
        u, v = np.meshgrid(u, v)
        
        # L515深度单位是毫米，需要转换为米
        z = depth_image.astype(np.float32) * self.depth_scale
        
        mask = (z > depth_min) & (z < depth_max)
        
        x = (u - self.cx) * z / self.fx
        y = (v - self.cy) * z / self.fy
        
        points = np.stack([x[mask], y[mask], z[mask]], axis=-1)
        colors = color_image[mask][:, ::-1] / 255.0
        
        pcd = o3d.geometry.PointCloud()
        pcd.points = o3d.utility.Vector3dVector(points)
        pcd.colors = o3d.utility.Vector3dVector(colors)
        
        if apply_transform:
            pcd.transform(self.calibration_transform)
        
        return pcd


def visualize_static(node, apply_transform: bool = True):
    """静态可视化单帧点云"""
    print("[INFO] 等待相机数据...")
    
    # 等待数据就绪
    timeout = 10.0
    start_time = time.time()
    while not node.is_ready():
        rclpy.spin_once(node, timeout_sec=0.1)
        if time.time() - start_time > timeout:
            print("[ERROR] 等待相机数据超时")
            return
    
    print("[INFO] 相机数据就绪，捕获点云...")
    
    # 多次spin以获取最新帧
    for _ in range(10):
        rclpy.spin_once(node, timeout_sec=0.1)
    
    color_image, depth_image = node.get_rgbd_frame()
    
    if color_image is None or depth_image is None:
        print("[ERROR] 无法获取RGB-D帧")
        return
    
    pcd = node.create_pointcloud(color_image, depth_image, apply_transform)
    
    print(f"[INFO] 点云点数: {len(pcd.points)}")
    
    coord_frame = o3d.geometry.TriangleMesh.create_coordinate_frame(size=0.1)
    
    print("[INFO] 按 Q 或 ESC 关闭窗口")
    o3d.visualization.draw_geometries(
        [pcd, coord_frame],
        window_name="RGB Point Cloud with Calibration (ROS2)",
        width=1280,
        height=720,
        left=50,
        top=50
    )


def visualize_realtime(node, apply_transform: bool = True):
    """实时可视化点云"""
    print("[INFO] 等待相机数据...")
    
    timeout = 10.0
    start_time = time.time()
    while not node.is_ready():
        rclpy.spin_once(node, timeout_sec=0.1)
        if time.time() - start_time > timeout:
            print("[ERROR] 等待相机数据超时")
            return
    
    print("[INFO] 启动实时点云可视化...")
    print("[INFO] 按 Q 或 ESC 关闭窗口")
    
    vis = o3d.visualization.Visualizer()
    vis.create_window("RGB Point Cloud - Real-time (ROS2)", width=1280, height=720)
    
    coord_frame = o3d.geometry.TriangleMesh.create_coordinate_frame(size=0.1)
    vis.add_geometry(coord_frame)
    
    pcd = o3d.geometry.PointCloud()
    vis.add_geometry(pcd)
    
    render_opt = vis.get_render_option()
    render_opt.point_size = 2.0
    render_opt.background_color = np.array([0.1, 0.1, 0.1])
    
    try:
        while True:
            rclpy.spin_once(node, timeout_sec=0.01)
            
            color_image, depth_image = node.get_rgbd_frame()
            
            if color_image is None or depth_image is None:
                continue
            
            new_pcd = node.create_pointcloud(color_image, depth_image, apply_transform)
            
            pcd.points = new_pcd.points
            pcd.colors = new_pcd.colors
            
            vis.update_geometry(pcd)
            
            if not vis.poll_events():
                break
                
            vis.update_renderer()
            
    except KeyboardInterrupt:
        print("\n[INFO] 用户中断")
    finally:
        vis.destroy_window()


def save_pointcloud(node, filename: str, apply_transform: bool = True):
    """保存点云到文件"""
    print("[INFO] 等待相机数据...")
    
    timeout = 10.0
    start_time = time.time()
    while not node.is_ready():
        rclpy.spin_once(node, timeout_sec=0.1)
        if time.time() - start_time > timeout:
            print("[ERROR] 等待相机数据超时")
            return
    
    for _ in range(10):
        rclpy.spin_once(node, timeout_sec=0.1)
    
    color_image, depth_image = node.get_rgbd_frame()
    
    if color_image is None or depth_image is None:
        print("[ERROR] 无法获取RGB-D帧")
        return
    
    pcd = node.create_pointcloud(color_image, depth_image, apply_transform)
    pcd = pcd.voxel_down_sample(voxel_size=0.002)
    
    o3d.io.write_point_cloud(filename, pcd)
    print(f"[INFO] 点云已保存: {filename} (点数: {len(pcd.points)})")


def main():
    parser = argparse.ArgumentParser(description='RGB点云可视化脚本 (ROS2版本) - 应用手眼标定结果')
    parser.add_argument('--calibration', '-c', type=str, 
                        default=None,
                        help='标定结果YAML文件路径')
    parser.add_argument('--mode', '-m', type=str, default='static',
                        choices=['static', 'realtime', 'save'],
                        help='可视化模式: static(静态单帧), realtime(实时), save(保存)')
    parser.add_argument('--output', '-o', type=str, default='pointcloud.ply',
                        help='保存模式下的输出文件名')
    parser.add_argument('--no-transform', action='store_true',
                        help='不应用标定变换（仅显示相机坐标系下的点云）')
    parser.add_argument('--depth-scale', type=float, default=0.001,
                        help='深度缩放因子 (默认0.001，即mm转m)')
    parser.add_argument('--depth-min', type=float, default=0.1,
                        help='最小深度 (m)')
    parser.add_argument('--depth-max', type=float, default=3.0,
                        help='最大深度 (m)')
    
    args = parser.parse_args()
    
    # 如果未指定标定文件，使用默认路径
    if args.calibration is None:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        default_calib = os.path.join(script_dir, '..', 'result-12-29.yaml')
        if os.path.exists(default_calib):
            args.calibration = default_calib
            print(f"[INFO] 使用默认标定文件: {args.calibration}")
    
    # 初始化ROS2
    rclpy.init()
    
    node = PointCloudVisualizerROS2(
        calibration_file=args.calibration,
        depth_scale=args.depth_scale
    )
    
    try:
        apply_transform = not args.no_transform
        
        if args.mode == 'static':
            visualize_static(node, apply_transform=apply_transform)
        elif args.mode == 'realtime':
            visualize_realtime(node, apply_transform=apply_transform)
        elif args.mode == 'save':
            save_pointcloud(node, filename=args.output, apply_transform=apply_transform)
    
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

