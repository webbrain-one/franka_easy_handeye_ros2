#!/usr/bin/env python3
"""
ArUco detection visualizer.
Subscribes to camera image and ArUco markers, draws detection results on image.
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image, CameraInfo
from ros2_aruco_interfaces.msg import ArucoMarkers
from cv_bridge import CvBridge
import cv2
import numpy as np


class ArucoVisualizerNode(Node):
    def __init__(self):
        super().__init__('aruco_visualizer_node')
        
        # Declare parameters
        self.declare_parameter('image_topic', '/camera/color/image_raw')
        self.declare_parameter('camera_info_topic', '/camera/color/camera_info')
        self.declare_parameter('markers_topic', '/aruco/markers')
        self.declare_parameter('output_topic', '/aruco/result')
        
        image_topic = self.get_parameter('image_topic').value
        camera_info_topic = self.get_parameter('camera_info_topic').value
        markers_topic = self.get_parameter('markers_topic').value
        output_topic = self.get_parameter('output_topic').value
        
        # CV Bridge
        self.bridge = CvBridge()
        
        # Store latest markers and camera info
        self.latest_markers = None
        self.camera_info = None
        self.fx = None
        self.fy = None
        self.cx = None
        self.cy = None
        
        # Subscribers
        self.image_sub = self.create_subscription(
            Image,
            image_topic,
            self.image_callback,
            qos_profile_sensor_data
        )
        
        self.camera_info_sub = self.create_subscription(
            CameraInfo,
            camera_info_topic,
            self.camera_info_callback,
            qos_profile_sensor_data
        )
        
        self.markers_sub = self.create_subscription(
            ArucoMarkers,
            markers_topic,
            self.markers_callback,
            10
        )
        
        # Publisher for visualized image
        self.image_pub = self.create_publisher(Image, output_topic, 10)
        
        self.get_logger().info(f'ArUco Visualizer started. Publishing to {output_topic}')
    
    def camera_info_callback(self, msg: CameraInfo):
        """Store camera intrinsic parameters."""
        if self.camera_info is None:
            # Extract intrinsic parameters from K matrix
            # K = [fx, 0, cx, 0, fy, cy, 0, 0, 1]
            self.fx = msg.k[0]
            self.fy = msg.k[4]
            self.cx = msg.k[2]
            self.cy = msg.k[5]
            self.camera_info = msg
            self.get_logger().info(f'Camera intrinsics: fx={self.fx:.1f}, fy={self.fy:.1f}, cx={self.cx:.1f}, cy={self.cy:.1f}')
    
    def markers_callback(self, msg: ArucoMarkers):
        """Store latest marker detections."""
        self.latest_markers = msg
    
    def image_callback(self, msg: Image):
        """Draw ArUco detections on image and publish."""
        try:
            # Convert ROS image to OpenCV
            # Handle both color and grayscale images
            if msg.encoding in ['mono8', 'mono16', '8UC1', '16UC1']:
                cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='mono8')
                # Convert grayscale to BGR for colored annotations
                cv_image = cv2.cvtColor(cv_image, cv2.COLOR_GRAY2BGR)
            else:
                cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            
            # Draw markers if we have detections
            if self.latest_markers is not None and len(self.latest_markers.marker_ids) > 0:
                # Use real camera intrinsics if available, otherwise use defaults
                if self.fx is not None:
                    fx, fy = self.fx, self.fy
                    cx, cy = self.cx, self.cy
                else:
                    # Fallback to approximate values
                    fx, fy = 600, 600
                    cx, cy = cv_image.shape[1] / 2.0, cv_image.shape[0] / 2.0
                
                for i, marker_id in enumerate(self.latest_markers.marker_ids):
                    pose = self.latest_markers.poses[i]
                    
                    # Project 3D position to 2D using camera intrinsics
                    if pose.position.z > 0:
                        u = int(fx * pose.position.x / pose.position.z + cx)
                        v = int(fy * pose.position.y / pose.position.z + cy)
                        
                        # Draw marker info
                        if 0 <= u < cv_image.shape[1] and 0 <= v < cv_image.shape[0]:
                            # Draw circle at marker center
                            cv2.circle(cv_image, (u, v), 20, (0, 255, 0), 3)
                            
                            # Draw crosshair at exact center
                            cv2.line(cv_image, (u - 15, v), (u + 15, v), (0, 255, 0), 2)
                            cv2.line(cv_image, (u, v - 15), (u, v + 15), (0, 255, 0), 2)
                            
                            # Draw marker ID
                            text = f"ID: {marker_id}"
                            cv2.putText(cv_image, text, (u - 30, v - 35),
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                            
                            # Draw distance
                            dist = np.sqrt(pose.position.x**2 + pose.position.y**2 + pose.position.z**2)
                            dist_text = f"Dist: {dist:.3f}m"
                            cv2.putText(cv_image, dist_text, (u - 50, v + 50),
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                
                # Draw detection status
                cv2.putText(cv_image, f"Detected: {len(self.latest_markers.marker_ids)} marker(s)",
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            else:
                # No detection
                cv2.putText(cv_image, "No ArUco marker detected",
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            
            # Convert back to ROS image and publish
            result_msg = self.bridge.cv2_to_imgmsg(cv_image, encoding='bgr8')
            result_msg.header = msg.header
            self.image_pub.publish(result_msg)
            
        except Exception as e:
            self.get_logger().error(f'Error processing image: {e}')


def main(args=None):
    rclpy.init(args=args)
    node = ArucoVisualizerNode()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

