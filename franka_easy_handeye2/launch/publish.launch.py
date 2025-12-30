"""
Publish hand-eye calibration result to TF.
Run this after calibration is complete to use the calibration result.

Usage:
    ros2 launch franka_easy_handeye2 publish.launch.py name:=fr3_l515_calib
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    # Declare launch arguments
    name_arg = DeclareLaunchArgument(
        'name',
        default_value='fr3_l515_calib',
        description='Calibration name (must match the name used during calibration)'
    )
    
    # Get launch configuration
    name = LaunchConfiguration('name')
    
    # Easy handeye2 publisher node
    handeye_publisher = Node(
        package='easy_handeye2',
        executable='handeye_publisher',
        name='handeye_publisher',
        parameters=[{
            'name': name,
        }],
        output='screen'
    )
    
    return LaunchDescription([
        name_arg,
        handeye_publisher,
    ])

