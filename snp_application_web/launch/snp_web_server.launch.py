from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            'host',
            default_value='0.0.0.0',
            description='Host address for the web server'
        ),
        DeclareLaunchArgument(
            'port',
            default_value='8000',
            description='Port for the web server'
        ),
        DeclareLaunchArgument(
            'robot_description',
            default_value='',
            description='Robot description (URDF XML string). Should be passed from parent launch file.'
        ),
        Node(
            package='snp_application_web',
            executable='snp_web_server',
            name='snp_web_server',
            output='screen',
            parameters=[{
                'host': LaunchConfiguration('host'),
                'port': LaunchConfiguration('port'),
                'robot_description': LaunchConfiguration('robot_description'),
            }]
        ),
    ])

