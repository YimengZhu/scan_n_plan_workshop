from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, Command, EnvironmentVariable
from launch_ros.substitutions import FindPackageShare
import subprocess
import os


def generate_launch_description():
    def launch_setup(context, *args, **kwargs):
        # Get robot description file path
        robot_description_file_arg = LaunchConfiguration('robot_description_file')
        robot_description_file = robot_description_file_arg.perform(context)
        
        # If empty, use default
        if not robot_description_file:
            default_path = PathJoinSubstitution([
                FindPackageShare('snp_automate_2023'),
                'urdf',
                'workcell_fr3.xacro'
            ])
            robot_description_file = default_path.perform(context)
        
        # Get ROS_DISTRO
        ros_distro = os.environ.get('ROS_DISTRO', 'humble')
        
        # Execute xacro command to get robot description
        try:
            xacro_cmd = ['xacro', robot_description_file, f'ros_distro:={ros_distro}']
            result = subprocess.run(
                xacro_cmd,
                capture_output=True,
                text=True,
                check=True
            )
            robot_description = result.stdout
        except subprocess.CalledProcessError as e:
            raise RuntimeError(
                f"Failed to process xacro file '{robot_description_file}': {e.stderr}"
            )
        except FileNotFoundError:
            raise RuntimeError(
                f"xacro command not found. Make sure xacro is installed: apt install ros-{ros_distro}-xacro"
            )
        
        # Get robot_description_semantic (SRDF)
        robot_description_semantic_file = PathJoinSubstitution([
            FindPackageShare('snp_automate_2023'),
            'config',
            'workcell_fr3.srdf'
        ])
        robot_description_semantic_path = robot_description_semantic_file.perform(context)
        
        try:
            with open(robot_description_semantic_path, 'r') as f:
                robot_description_semantic = f.read()
        except FileNotFoundError:
            print(f"Warning: SRDF file not found at {robot_description_semantic_path}")
            robot_description_semantic = ""
        
        # Get rviz config file path
        rviz_config_file = PathJoinSubstitution([
            FindPackageShare('snp_automate_2023'),
            'config',
            'app.rviz'
        ])
        rviz_config_path = rviz_config_file.perform(context)
        
        # Create rviz2 node with same configuration as start_fr3.launch.xml
        rviz_node = Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            arguments=['-d', rviz_config_path],
            output='screen',
            parameters=[{
                'bt_files': [PathJoinSubstitution([
                    FindPackageShare('snp_automate_2023'),
                    'config',
                    'snp_automate.xml'
                ]).perform(context)],
                'bt_plugin_libs': [PathJoinSubstitution([
                    FindPackageShare('snp_application'),
                    'lib',
                    'libsnp_application_bt_plugins.so'
                ]).perform(context)],
                'bt_ros_plugin_libs': [PathJoinSubstitution([
                    FindPackageShare('snp_application'),
                    'lib',
                    'libsnp_application_bt_plugins.so'
                ]).perform(context)],
                'tree': 'main',
                # Application parameters
                'config_file': PathJoinSubstitution([
                    FindPackageShare('snp_automate_2023'),
                    'config',
                    'tpp.yaml'
                ]).perform(context),
                'mesh_file': '/tmp/results_mesh.ply',
                'motion_group': 'manipulator',
                'freespace_motion_group': 'manipulator',
                'reference_frame': LaunchConfiguration('reference_frame').perform(context),
                'tcp_frame': 'buffy_tcp',
                'camera_frame': 'camera_color_optical_frame',
                'robot_description': robot_description,
                'robot_description_semantic': robot_description_semantic,
                'follow_joint_trajectory_action': LaunchConfiguration('follow_joint_trajectory_action').perform(context),
                # Home position for FR3 (ready position)
                'home_state_joint_values': [0.0, 0.0, 0.0, -1.5708, 0.0, 1.5708, 0.0],
                'home_state_joint_names': ['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6', 'joint7'],
                'controller_joint_names': ['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6', 'joint7'],
                'freespace_tree': 'go_home_main',
                # Industrial Reconstruction parameters
                'ir.tsdf.min.x': 0.21,
                'ir.tsdf.min.y': -0.45,
                'ir.tsdf.min.z': 0.0889,
                'ir.tsdf.max.x': 1.5,
                'ir.tsdf.max.y': 0.45,
                'ir.tsdf.max.z': 0.527,
                'ir.tsdf.voxel_length': 0.003,
                'ir.tsdf.sdf_trunc': 0.015,
                'ir.rgbd.depth_scale': 1000.0,
                'ir.rgbd.depth_trunc': 0.9,
                'ir.live': True,
                'ir.min_faces': 3000,
                'ir.normal_angle_tol': 85.0,
                'ir.normal_x': 0.0,
                'ir.normal_y': 0.0,
                'ir.normal_z': 1.0,
                'ir.archive_dir': '',
            }]
        )
        
        return [rviz_node]
    
    # Default robot description file path
    default_robot_description_file = PathJoinSubstitution([
        FindPackageShare('snp_automate_2023'),
        'urdf',
        'workcell_fr3.xacro'
    ])
    
    return LaunchDescription([
        DeclareLaunchArgument(
            'robot_description_file',
            default_value=default_robot_description_file,
            description='Path to the URDF/xacro file'
        ),
        DeclareLaunchArgument(
            'reference_frame',
            default_value='base_link',
            description='Reference frame for the robot'
        ),
        DeclareLaunchArgument(
            'follow_joint_trajectory_action',
            default_value='joint_trajectory_position_controller/follow_joint_trajectory',
            description='Follow joint trajectory action name'
        ),
        OpaqueFunction(function=launch_setup),
    ])

