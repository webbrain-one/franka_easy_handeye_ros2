"""
Hand-eye calibration launch file for Franka FR3 + Realsense L515 + ArUco
Supports both eye-on-base and eye-in-hand calibration modes.

Usage:
  Eye-on-base (camera fixed, marker on end-effector):
    ros2 launch franka_easy_handeye2 calibrate.launch.py calibration_type:=eye_on_base
  
  Eye-in-hand (camera on end-effector, marker fixed):
    ros2 launch franka_easy_handeye2 calibrate.launch.py calibration_type:=eye_in_hand
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node


def generate_launch_description():
    # Declare launch arguments
    calibration_type_arg = DeclareLaunchArgument(
        'calibration_type',
        default_value='eye_on_base',
        choices=['eye_on_base', 'eye_in_hand'],
        description='Type of hand-eye calibration'
    )
    
    name_arg = DeclareLaunchArgument(
        'name',
        default_value='fr3_l515_calib',
        description='Calibration name (used for saving results)'
    )
    
    # Robot frame arguments (Franka FR3)
    robot_base_frame_arg = DeclareLaunchArgument(
        'robot_base_frame',
        default_value='fr3_link0',
        description='Robot base frame'
    )
    
    robot_effector_frame_arg = DeclareLaunchArgument(
        'robot_effector_frame',
        default_value='fr3_link8',
        description='Robot end-effector frame (use fr3_hand if using gripper)'
    )
    
    # Tracking system frame arguments (Realsense L515 + ArUco)
    tracking_base_frame_arg = DeclareLaunchArgument(
        'tracking_base_frame',
        default_value='camera_color_optical_frame',
        description='Camera optical frame'
    )
    
    tracking_marker_frame_arg = DeclareLaunchArgument(
        'tracking_marker_frame',
        default_value='aruco_marker',
        description='ArUco marker frame'
    )
    
    # ArUco marker settings (5x5 dictionary, ID 0, 7cm size)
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
    
    # Camera settings
    camera_namespace_arg = DeclareLaunchArgument(
        'camera_namespace',
        default_value='camera',
        description='Realsense camera namespace'
    )
    
    launch_camera_arg = DeclareLaunchArgument(
        'launch_camera',
        default_value='true',
        description='Whether to launch the Realsense camera driver'
    )
    
    launch_aruco_arg = DeclareLaunchArgument(
        'launch_aruco',
        default_value='true',
        description='Whether to launch the ArUco detector node'
    )
    
    # Get launch configurations
    calibration_type = LaunchConfiguration('calibration_type')
    name = LaunchConfiguration('name')
    robot_base_frame = LaunchConfiguration('robot_base_frame')
    robot_effector_frame = LaunchConfiguration('robot_effector_frame')
    tracking_base_frame = LaunchConfiguration('tracking_base_frame')
    tracking_marker_frame = LaunchConfiguration('tracking_marker_frame')
    marker_size = LaunchConfiguration('marker_size')
    aruco_dictionary = LaunchConfiguration('aruco_dictionary')
    marker_id = LaunchConfiguration('marker_id')
    camera_namespace = LaunchConfiguration('camera_namespace')
    launch_camera = LaunchConfiguration('launch_camera')
    launch_aruco = LaunchConfiguration('launch_aruco')
    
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
        output='screen',
        condition=IfCondition(launch_camera)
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
            'camera_frame': tracking_base_frame,
        }],
        remappings=[
            ('aruco_poses', '/aruco/poses'),
            ('aruco_markers', '/aruco/markers'),
        ],
        output='screen',
        condition=IfCondition(launch_aruco)
    )
    
    # ArUco marker to TF publisher
    # This node takes the detected ArUco pose and publishes it to TF
    aruco_tf_node = Node(
        package='franka_easy_handeye2',
        executable='aruco_to_tf.py',
        name='aruco_to_tf_node',
        parameters=[{
            'marker_id': marker_id,
            'marker_frame': tracking_marker_frame,
            'camera_frame': tracking_base_frame,
        }],
        output='screen',
        condition=IfCondition(launch_aruco)
    )
    
    # Dummy calibration transform (eye-on-base)
    dummy_calib_eob = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='dummy_publisher',
        arguments=['--x', '1', '--y', '0', '--z', '0',
                   '--qx', '0', '--qy', '0', '--qz', '0', '--qw', '1',
                   '--frame-id', robot_base_frame,
                   '--child-frame-id', tracking_base_frame],
        condition=IfCondition(PythonExpression(["'", calibration_type, "' == 'eye_on_base'"]))
    )
    
    # Dummy calibration transform (eye-in-hand)
    dummy_calib_eih = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='dummy_publisher',
        arguments=['--x', '0', '--y', '0', '--z', '0.1',
                   '--qx', '0', '--qy', '0', '--qz', '0', '--qw', '1',
                   '--frame-id', robot_effector_frame,
                   '--child-frame-id', tracking_base_frame],
        condition=IfCondition(PythonExpression(["'", calibration_type, "' == 'eye_in_hand'"]))
    )
    
    # Easy handeye2 server node
    handeye_server = Node(
        package='easy_handeye2',
        executable='handeye_server',
        name='handeye_server',
        parameters=[{
            'name': name,
            'calibration_type': calibration_type,
            'tracking_base_frame': tracking_base_frame,
            'tracking_marker_frame': tracking_marker_frame,
            'robot_base_frame': robot_base_frame,
            'robot_effector_frame': robot_effector_frame,
        }],
        output='screen'
    )
    
    # Easy handeye2 RQt calibrator GUI
    handeye_rqt_calibrator = Node(
        package='easy_handeye2',
        executable='rqt_calibrator.py',
        name='handeye_rqt_calibrator',
        parameters=[{
            'name': name,
            'calibration_type': calibration_type,
            'tracking_base_frame': tracking_base_frame,
            'tracking_marker_frame': tracking_marker_frame,
            'robot_base_frame': robot_base_frame,
            'robot_effector_frame': robot_effector_frame,
        }],
        output='screen'
    )
    
    return LaunchDescription([
        # Declare arguments
        calibration_type_arg,
        name_arg,
        robot_base_frame_arg,
        robot_effector_frame_arg,
        tracking_base_frame_arg,
        tracking_marker_frame_arg,
        marker_size_arg,
        aruco_dictionary_arg,
        marker_id_arg,
        camera_namespace_arg,
        launch_camera_arg,
        launch_aruco_arg,
        
        # Launch nodes
        realsense_node,
        aruco_node,
        aruco_tf_node,
        dummy_calib_eob,
        dummy_calib_eih,
        handeye_server,
        handeye_rqt_calibrator,
    ])

