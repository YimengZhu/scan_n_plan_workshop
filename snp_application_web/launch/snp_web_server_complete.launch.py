from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument, OpaqueFunction, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
from launch.launch_description_sources import PythonLaunchDescriptionSource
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
        
        # Create the web server node
        web_server_node = Node(
            package='snp_application_web',
            executable='snp_web_server',
            name='snp_web_server',
            output='screen',
            parameters=[{
                'host': LaunchConfiguration('host'),
                'port': LaunchConfiguration('port'),
                'robot_description': robot_description,
            }]
        )
        
        # Include the motion planning server launch file
        # Note: XML launch files need to be included differently in ROS 2
        # We'll create the planning server node directly instead
        planning_server_node = Node(
            package='snp_motion_planning',
            executable='snp_motion_planning_node',
            name='snp_motion_planning_node',
            output='screen',
            parameters=[{
                'robot_description': robot_description,
                'robot_description_semantic': robot_description_semantic,
                'verbose': LaunchConfiguration('verbose').perform(context),
                'scan_disabled_contact_links': LaunchConfiguration('scan_disabled_contact_links').perform(context),
                'scan_reduced_contact_links': LaunchConfiguration('scan_reduced_contact_links').perform(context),
                # Default parameters from planning_server.launch.xml
                'collision_object_type': 'convex_mesh',
                'octree_resolution': 0.010,
                'max_convex_hulls': 64,
                'task_composer_config_file': PathJoinSubstitution([
                    FindPackageShare('snp_motion_planning'),
                    'config',
                    'task_composer_plugins.yaml'
                ]).perform(context),
                'raster_task_name': 'SNPPipeline',
                'freespace_task_name': 'SNPFreespacePipeline',
                'velocity_scaling_factor': 1.0,
                'acceleration_scaling_factor': 1.0,
                'max_translational_vel': 0.050,
                'max_rotational_vel': 1.571,
                'max_translational_acc': 0.100,
                'max_rotational_acc': 3.14,
                'check_joint_accelerations': False,
                'min_contact_distance': 0.0,
                'contact_check_lvs_distance': 0.05,
                'ompl_max_planning_time': 5.0,
                'tcp_max_speed': 0.25,
                'cartesian_tolerance': [0.01, 0.01, 0.01, 0.05, 0.05, 6.28],
                'cartesian_coefficient': [2.5, 2.5, 2.5, 2.5, 2.5, 0.0],
            }]
        )
        
        # Scan motion plan from file node
        scan_trajectory_file_path = LaunchConfiguration('scan_trajectory_file').perform(context)
        scan_motion_plan_node = Node(
            package='snp_scanning',
            executable='scan_motion_plan_from_file_node',
            name='scan_motion_plan_from_file_node',
            output='screen',
            parameters=[{
                'scan_trajectory_file': scan_trajectory_file_path,
            }]
        )
        
        # Execution simulator (if sim_robot is True)
        execution_simulator_node = None
        if LaunchConfiguration('sim_robot').perform(context) == 'True':
            if LaunchConfiguration('bypass_execution').perform(context) == 'True':
                execution_simulator_node = Node(
                    package='snp_motion_execution',
                    executable='execution_simulator',
                    name='execution_simulator',
                    output='screen',
                    parameters=[{
                        'follow_joint_trajectory_action': LaunchConfiguration('follow_joint_trajectory_action'),
                    }]
                )
        
        nodes = [web_server_node, planning_server_node, scan_motion_plan_node]
        if execution_simulator_node:
            nodes.append(execution_simulator_node)
        
        return nodes
    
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
            'sim_robot',
            default_value='True',
            description='Whether to use simulated robot'
        ),
        DeclareLaunchArgument(
            'bypass_execution',
            default_value='True',
            description='Whether to bypass execution (use simulator)'
        ),
        DeclareLaunchArgument(
            'follow_joint_trajectory_action',
            default_value='joint_trajectory_position_controller/follow_joint_trajectory',
            description='Follow joint trajectory action name'
        ),
        DeclareLaunchArgument(
            'verbose',
            default_value='True',
            description='Verbose logging'
        ),
        DeclareLaunchArgument(
            'scan_disabled_contact_links',
            default_value='[table, base_link, floor]',
            description='Disabled contact links for scanning'
        ),
        DeclareLaunchArgument(
            'scan_reduced_contact_links',
            default_value='[buffy_tcp]',
            description='Reduced contact links for scanning'
        ),
        DeclareLaunchArgument(
            'scan_trajectory_file',
            default_value=PathJoinSubstitution([
                FindPackageShare('snp_automate_2023'),
                'config',
                'scan_traj_fr3.yaml'
            ]),
            description='Scan trajectory file path'
        ),
        OpaqueFunction(function=launch_setup),
    ])

