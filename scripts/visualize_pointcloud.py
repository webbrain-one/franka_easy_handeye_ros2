#!/usr/bin/env python3
"""
RGB点云可视化脚本
使用Open3D和pyrealsense2从RealSense相机获取RGB-D图像并可视化点云
应用手眼标定结果将点云从相机坐标系转换到机器人基座坐标系

作者: Auto-generated
日期: 2024-12-30
"""

import numpy as np
import open3d as o3d
import pyrealsense2 as rs
import yaml
import argparse
import os
from scipy.spatial.transform import Rotation as R


class PointCloudVisualizer:
    """RGB点云可视化器，支持手眼标定变换"""
    
    def __init__(self, calibration_file: str = None, depth_scale: float = 0.001):
        """
        初始化点云可视化器
        
        Args:
            calibration_file: 标定结果YAML文件路径
            depth_scale: 深度缩放因子 (默认0.001，即mm转m)
        """
        self.depth_scale = depth_scale
        self.calibration_transform = np.eye(4)  # 默认为单位矩阵
        
        # 加载标定结果
        if calibration_file and os.path.exists(calibration_file):
            self.load_calibration(calibration_file)
        else:
            print("[INFO] 未提供标定文件，使用单位变换矩阵")
        
        # 初始化RealSense相机
        self.pipeline = None
        self.config = None
        self.align = None
        self.camera_started = False  # 追踪相机是否已启动
        
    def load_calibration(self, calibration_file: str):
        """
        加载手眼标定结果
        
        Args:
            calibration_file: 标定结果文件路径
        """
        print(f"[INFO] 加载标定文件: {calibration_file}")
        
        try:
            # 解析自定义格式的标定文件
            with open(calibration_file, 'r') as f:
                content = f.read()
            
            # 解析Translation和Rotation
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
                    # 解析 "x: 1.010910" 格式
                    if ':' in line:
                        # 移除末尾的括号（如果有）
                        line = line.rstrip(')')
                        key, value = line.split(':')
                        key = key.strip()
                        value = float(value.strip())
                        if current_section == 'translation':
                            translation[key] = value
                        else:
                            rotation[key] = value
            
            # 构建4x4变换矩阵
            # 平移向量
            tx = translation.get('x', 0)
            ty = translation.get('y', 0)
            tz = translation.get('z', 0)
            
            # 四元数 (x, y, z, w)
            qx = rotation.get('x', 0)
            qy = rotation.get('y', 0)
            qz = rotation.get('z', 0)
            qw = rotation.get('w', 1)
            
            # 使用scipy将四元数转换为旋转矩阵
            r = R.from_quat([qx, qy, qz, qw])
            rotation_matrix = r.as_matrix()
            
            # 构建4x4变换矩阵
            self.calibration_transform = np.eye(4)
            self.calibration_transform[:3, :3] = rotation_matrix
            self.calibration_transform[:3, 3] = [tx, ty, tz]
            
            print("[INFO] 标定变换矩阵:")
            print(self.calibration_transform)
            print(f"[INFO] 平移: ({tx:.4f}, {ty:.4f}, {tz:.4f})")
            print(f"[INFO] 四元数: ({qx:.4f}, {qy:.4f}, {qz:.4f}, {qw:.4f})")
            
        except Exception as e:
            print(f"[ERROR] 加载标定文件失败: {e}")
            print("[INFO] 使用单位变换矩阵")
            self.calibration_transform = np.eye(4)
    
    def init_camera(self, width: int = 640, height: int = 480, fps: int = 30):
        """
        初始化RealSense相机
        
        Args:
            width: 图像宽度
            height: 图像高度
            fps: 帧率
        """
        print(f"[INFO] 初始化RealSense相机 ({width}x{height}@{fps}fps)")
        
        self.pipeline = rs.pipeline()
        self.config = rs.config()
        
        # 配置深度和彩色流
        self.config.enable_stream(rs.stream.depth, width, height, rs.format.z16, fps)
        self.config.enable_stream(rs.stream.color, width, height, rs.format.bgr8, fps)
        
        # 启动相机
        profile = self.pipeline.start(self.config)
        
        # 获取深度传感器的深度缩放因子
        depth_sensor = profile.get_device().first_depth_sensor()
        self.depth_scale = depth_sensor.get_depth_scale()
        print(f"[INFO] 深度缩放因子: {self.depth_scale}")
        
        # 创建对齐对象，将深度对齐到彩色
        self.align = rs.align(rs.stream.color)
        
        # 获取相机内参
        color_profile = profile.get_stream(rs.stream.color)
        intrinsics = color_profile.as_video_stream_profile().get_intrinsics()
        self.fx = intrinsics.fx
        self.fy = intrinsics.fy
        self.cx = intrinsics.ppx
        self.cy = intrinsics.ppy
        
        print(f"[INFO] 相机内参: fx={self.fx:.2f}, fy={self.fy:.2f}, cx={self.cx:.2f}, cy={self.cy:.2f}")
        
        # 预热相机
        print("[INFO] 相机预热中...")
        for _ in range(30):
            self.pipeline.wait_for_frames()
        
        self.camera_started = True
        print("[INFO] 相机初始化完成")
    
    def get_rgbd_frame(self):
        """
        获取对齐的RGB-D帧
        
        Returns:
            color_image: RGB图像 (H, W, 3)
            depth_image: 深度图像 (H, W)
        """
        frames = self.pipeline.wait_for_frames()
        aligned_frames = self.align.process(frames)
        
        depth_frame = aligned_frames.get_depth_frame()
        color_frame = aligned_frames.get_color_frame()
        
        if not depth_frame or not color_frame:
            return None, None
        
        depth_image = np.asanyarray(depth_frame.get_data())
        color_image = np.asanyarray(color_frame.get_data())
        
        return color_image, depth_image
    
    def create_pointcloud(self, color_image, depth_image, apply_transform: bool = True, 
                          depth_min: float = 0.1, depth_max: float = 3.0):
        """
        从RGB-D图像创建点云
        
        Args:
            color_image: RGB图像
            depth_image: 深度图像
            apply_transform: 是否应用标定变换
            depth_min: 最小深度 (m)
            depth_max: 最大深度 (m)
        
        Returns:
            pcd: Open3D点云对象
        """
        height, width = depth_image.shape
        
        # 创建像素网格
        u = np.arange(width)
        v = np.arange(height)
        u, v = np.meshgrid(u, v)
        
        # 将深度转换为米
        z = depth_image.astype(np.float32) * self.depth_scale
        
        # 创建深度掩码
        mask = (z > depth_min) & (z < depth_max)
        
        # 反投影到3D点
        x = (u - self.cx) * z / self.fx
        y = (v - self.cy) * z / self.fy
        
        # 获取有效点
        points = np.stack([x[mask], y[mask], z[mask]], axis=-1)
        
        # 获取对应的颜色 (BGR -> RGB, 归一化到[0,1])
        colors = color_image[mask][:, ::-1] / 255.0
        
        # 创建Open3D点云
        pcd = o3d.geometry.PointCloud()
        pcd.points = o3d.utility.Vector3dVector(points)
        pcd.colors = o3d.utility.Vector3dVector(colors)
        
        # 应用标定变换
        if apply_transform:
            pcd.transform(self.calibration_transform)
        
        return pcd
    
    def visualize_static(self, apply_transform: bool = True):
        """
        静态可视化单帧点云
        
        Args:
            apply_transform: 是否应用标定变换
        """
        print("[INFO] 捕获单帧点云...")
        color_image, depth_image = self.get_rgbd_frame()
        
        if color_image is None or depth_image is None:
            print("[ERROR] 无法获取RGB-D帧")
            return
        
        pcd = self.create_pointcloud(color_image, depth_image, apply_transform)
        
        print(f"[INFO] 点云点数: {len(pcd.points)}")
        
        # 创建坐标系
        coord_frame = o3d.geometry.TriangleMesh.create_coordinate_frame(size=0.1)
        
        # 可视化
        print("[INFO] 按 Q 或 ESC 关闭窗口")
        o3d.visualization.draw_geometries(
            [pcd, coord_frame],
            window_name="RGB Point Cloud with Calibration",
            width=1280,
            height=720,
            left=50,
            top=50
        )
    
    def visualize_realtime(self, apply_transform: bool = True):
        """
        实时可视化点云
        
        Args:
            apply_transform: 是否应用标定变换
        """
        print("[INFO] 启动实时点云可视化...")
        print("[INFO] 按 Q 或 ESC 关闭窗口")
        
        # 创建可视化窗口
        vis = o3d.visualization.Visualizer()
        vis.create_window("RGB Point Cloud - Real-time", width=1280, height=720)
        
        # 创建坐标系
        coord_frame = o3d.geometry.TriangleMesh.create_coordinate_frame(size=0.1)
        vis.add_geometry(coord_frame)
        
        # 创建初始点云
        pcd = o3d.geometry.PointCloud()
        vis.add_geometry(pcd)
        
        # 设置渲染选项
        render_opt = vis.get_render_option()
        render_opt.point_size = 2.0
        render_opt.background_color = np.array([0.1, 0.1, 0.1])
        
        try:
            while True:
                color_image, depth_image = self.get_rgbd_frame()
                
                if color_image is None or depth_image is None:
                    continue
                
                new_pcd = self.create_pointcloud(color_image, depth_image, apply_transform)
                
                # 更新点云数据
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
    
    def save_pointcloud(self, filename: str = "pointcloud.ply", apply_transform: bool = True):
        """
        保存点云到文件
        
        Args:
            filename: 输出文件名
            apply_transform: 是否应用标定变换
        """
        print(f"[INFO] 捕获并保存点云到: {filename}")
        
        color_image, depth_image = self.get_rgbd_frame()
        
        if color_image is None or depth_image is None:
            print("[ERROR] 无法获取RGB-D帧")
            return
        
        pcd = self.create_pointcloud(color_image, depth_image, apply_transform)
        
        # 下采样点云（可选）
        pcd = pcd.voxel_down_sample(voxel_size=0.002)
        
        o3d.io.write_point_cloud(filename, pcd)
        print(f"[INFO] 点云已保存: {filename} (点数: {len(pcd.points)})")
    
    def stop(self):
        """停止相机"""
        if self.pipeline and self.camera_started:
            self.pipeline.stop()
            self.camera_started = False
            print("[INFO] 相机已停止")


def main():
    parser = argparse.ArgumentParser(description='RGB点云可视化脚本 - 应用手眼标定结果')
    parser.add_argument('--calibration', '-c', type=str, 
                        default=None,
                        help='标定结果YAML文件路径')
    parser.add_argument('--width', '-W', type=int, default=640, help='图像宽度')
    parser.add_argument('--height', '-H', type=int, default=480, help='图像高度')
    parser.add_argument('--fps', type=int, default=30, help='帧率')
    parser.add_argument('--mode', '-m', type=str, default='static',
                        choices=['static', 'realtime', 'save'],
                        help='可视化模式: static(静态单帧), realtime(实时), save(保存)')
    parser.add_argument('--output', '-o', type=str, default='pointcloud.ply',
                        help='保存模式下的输出文件名')
    parser.add_argument('--no-transform', action='store_true',
                        help='不应用标定变换（仅显示相机坐标系下的点云）')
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
    
    # 创建可视化器
    visualizer = PointCloudVisualizer(calibration_file=args.calibration)
    
    try:
        # 初始化相机
        visualizer.init_camera(width=args.width, height=args.height, fps=args.fps)
        
        apply_transform = not args.no_transform
        
        if args.mode == 'static':
            visualizer.visualize_static(apply_transform=apply_transform)
        elif args.mode == 'realtime':
            visualizer.visualize_realtime(apply_transform=apply_transform)
        elif args.mode == 'save':
            visualizer.save_pointcloud(filename=args.output, apply_transform=apply_transform)
    
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
    finally:
        visualizer.stop()


if __name__ == '__main__':
    main()

