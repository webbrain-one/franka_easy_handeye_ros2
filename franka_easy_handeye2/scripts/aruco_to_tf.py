#!/usr/bin/env python3
"""
ArUco pose to TF broadcaster.
Subscribes to ArUco detection results and publishes them to TF.
This is needed because ros2_aruco publishes PoseArray, not TF directly.
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import TransformStamped
from ros2_aruco_interfaces.msg import ArucoMarkers
from tf2_ros import TransformBroadcaster


class ArucoToTfNode(Node):
    def __init__(self):
        super().__init__('aruco_to_tf_node')
        
        # Declare parameters
        self.declare_parameter('marker_id', 0)
        self.declare_parameter('marker_frame', 'aruco_marker')
        self.declare_parameter('camera_frame', 'camera_color_optical_frame')
        
        # Get parameters and ensure correct types
        marker_id_param = self.get_parameter('marker_id').value
        # Handle string to int conversion (launch arguments are strings)
        if isinstance(marker_id_param, str):
            self.marker_id = int(marker_id_param)
        else:
            self.marker_id = marker_id_param
        self.marker_frame = self.get_parameter('marker_frame').value
        self.camera_frame = self.get_parameter('camera_frame').value
        
        # Create TF broadcaster
        self.tf_broadcaster = TransformBroadcaster(self)
        
        # Subscribe to ArUco markers
        self.subscription = self.create_subscription(
            ArucoMarkers,
            '/aruco/markers',
            self.aruco_callback,
            10
        )
        
        self.get_logger().info(f'ArUco to TF node started. Waiting for marker ID {self.marker_id}...')
    
    def aruco_callback(self, msg: ArucoMarkers):
        """Process ArUco marker detection and publish to TF."""
        for i, marker_id in enumerate(msg.marker_ids):
            if marker_id == self.marker_id:
                # Found our marker, publish TF
                pose = msg.poses[i]
                
                t = TransformStamped()
                t.header.stamp = msg.header.stamp
                t.header.frame_id = self.camera_frame
                t.child_frame_id = self.marker_frame
                
                t.transform.translation.x = pose.position.x
                t.transform.translation.y = pose.position.y
                t.transform.translation.z = pose.position.z
                t.transform.rotation.x = pose.orientation.x
                t.transform.rotation.y = pose.orientation.y
                t.transform.rotation.z = pose.orientation.z
                t.transform.rotation.w = pose.orientation.w
                
                self.tf_broadcaster.sendTransform(t)
                return


def main(args=None):
    rclpy.init(args=args)
    node = ArucoToTfNode()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

