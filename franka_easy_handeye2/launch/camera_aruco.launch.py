"""
Realsense L515 camera + ArUco marker detection launch file.
Used for testing camera and ArUco detection before calibration.

Usage:
    ros2 launch franka_easy_handeye2 camera_aruco.launch.py
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    # Declare launch arguments (5x5 dictionary, ID 0, 7cm size)
    marker_size_arg = DeclareLaunchArgument(
        'marker_size',
        default_value='0.07',
        description='ArUco marker size in meters (7cm = 0.07m)'
    )
    
    aruco_dictionary_arg = DeclareLaunchArgument(
        'aruco_dictionary',
        default_value='DICT_5X5_250',
        description='ArUco dictionary type (5x5)'
    )
    
    marker_id_arg = DeclareLaunchArgument(
        'marker_id',
        default_value='0',
        description='ArUco marker ID to detect'
    )
    
    camera_namespace_arg = DeclareLaunchArgument(
        'camera_namespace',
        default_value='camera',
        description='Realsense camera namespace'
    )
    
    # Get launch configurations
    marker_size = LaunchConfiguration('marker_size')
    aruco_dictionary = LaunchConfiguration('aruco_dictionary')
    marker_id = LaunchConfiguration('marker_id')
    camera_namespace = LaunchConfiguration('camera_namespace')
    
    # Realsense L515 camera node
    realsense_node = Node(
        package='realsense2_camera',
        executable='realsense2_camera_node',
        name='realsense2_camera_node',
        namespace=camera_namespace,
        parameters=[{
            'enable_color': True,
            'enable_depth': True,
            'enable_infra1': False,
            'enable_infra2': False,
            'color_width': 1280,
            'color_height': 720,
            'color_fps': 30,
            'depth_width': 1024,
            'depth_height': 768,
            'depth_fps': 30,
        }],
        output='screen'
    )
    
    # ArUco marker detection node - use color image
    aruco_node = Node(
        package='ros2_aruco',
        executable='aruco_node',
        name='aruco_node',
        parameters=[{
            'marker_size': marker_size,
            'aruco_dictionary_id': aruco_dictionary,
            'image_topic': '/camera/color/image_raw',
            'camera_info_topic': '/camera/color/camera_info',
            'camera_frame': 'camera_color_optical_frame',
        }],
        remappings=[
            ('aruco_poses', '/aruco/poses'),
            ('aruco_markers', '/aruco/markers'),
        ],
        output='screen'
    )
    
    # ArUco marker to TF publisher
    aruco_tf_node = Node(
        package='franka_easy_handeye2',
        executable='aruco_to_tf.py',
        name='aruco_to_tf_node',
        parameters=[{
            'marker_id': marker_id,
            'marker_frame': 'aruco_marker',
            'camera_frame': 'camera_color_optical_frame',
        }],
        output='screen'
    )
    
    # ArUco detection visualizer - draws detection results on color image
    aruco_visualizer_node = Node(
        package='franka_easy_handeye2',
        executable='aruco_visualizer.py',
        name='aruco_visualizer_node',
        parameters=[{
            'image_topic': '/camera/color/image_raw',
            'camera_info_topic': '/camera/color/camera_info',
            'markers_topic': '/aruco/markers',
            'output_topic': '/aruco/result',
        }],
        output='screen'
    )
    
    # Image view for debugging - subscribe to visualized result
    image_view_node = Node(
        package='rqt_image_view',
        executable='rqt_image_view',
        name='aruco_image_view',
        arguments=['/aruco/result'],
        output='screen'
    )
    
    return LaunchDescription([
        marker_size_arg,
        aruco_dictionary_arg,
        marker_id_arg,
        camera_namespace_arg,
        realsense_node,
        aruco_node,
        aruco_tf_node,
        aruco_visualizer_node,
        image_view_node,
    ])

