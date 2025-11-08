"""ROS 2 node for subscribing to robot state and calling services"""

import asyncio
import logging
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import JointState
from std_srvs.srv import Trigger, Empty
from snp_msgs.srv import (
    GenerateScanMotionPlan,
    GenerateToolPaths,
    GenerateMotionPlan,
    ExecuteMotionPlan,
    AddScanLink,
)
from industrial_reconstruction_msgs.srv import StartReconstruction, StopReconstruction

from .state import robot_state, asyncio_loop, active_connections

logger = logging.getLogger(__name__)


class ROS2Node(Node):
    """ROS 2 node for subscribing to robot state and calling services"""

    def __init__(self):
        super().__init__("snp_web_server_node")
        
        # Declare and get robot_description parameter
        self.declare_parameter('robot_description', '')
        try:
            self.robot_description = self.get_parameter('robot_description').get_parameter_value().string_value
        except Exception:
            self.robot_description = ''
        
        # Subscribers
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )
        
        self.joint_state_sub = self.create_subscription(
            JointState,
            "/joint_states",
            self.joint_state_callback,
            qos_profile
        )
        
        # Service clients
        self.scan_motion_plan_client = self.create_client(
            GenerateScanMotionPlan, "generate_scan_motion_plan"
        )
        self.tool_paths_client = self.create_client(
            GenerateToolPaths, "generate_tool_paths"
        )
        self.motion_plan_client = self.create_client(
            GenerateMotionPlan, "generate_motion_plan"
        )
        self.execute_motion_client = self.create_client(
            ExecuteMotionPlan, "execute_motion_plan"
        )
        self.add_scan_link_client = self.create_client(
            AddScanLink, "add_scan_link"
        )
        self.robot_enable_client = self.create_client(Trigger, "robot_enable")
        self.robot_disable_client = self.create_client(Trigger, "robot_disable")
        self.start_reconstruction_client = self.create_client(
            StartReconstruction, "start_reconstruction"
        )
        self.stop_reconstruction_client = self.create_client(
            StopReconstruction, "stop_reconstruction"
        )
        self.remove_scan_link_client = self.create_client(Empty, "remove_scan_link")
        
        self.get_logger().info("ROS 2 node initialized")

    def joint_state_callback(self, msg: JointState):
        """Callback for joint state updates"""
        robot_state["joint_states"] = {
            "names": list(msg.name),
            "positions": list(msg.position),
            "velocities": list(msg.velocity) if msg.velocity else None,
            "effort": list(msg.effort) if msg.effort else None,
        }
        # Log joint states for debugging
        self.get_logger().info(
            f"Joint states received from /joint_states: {len(msg.name)} joints, "
            f"names: {msg.name[:7]}, "
            f"positions: {[f'{p:.3f}' for p in msg.position[:7]]}"
        )
        # Broadcast to all WebSocket connections using thread-safe scheduling
        if asyncio_loop is not None:
            asyncio.run_coroutine_threadsafe(broadcast_robot_state(), asyncio_loop)


async def broadcast_robot_state():
    """Broadcast robot state to all connected WebSocket clients"""
    if not active_connections:
        return
    
    state_msg = {
        "type": "robot_state",
        "data": {
            "joint_states": robot_state["joint_states"],
            "current_pose": robot_state["current_pose"],
            "status": robot_state["status"],
            "current_task": robot_state["current_task"],
            "progress": robot_state["progress"],
        }
    }
    
    disconnected = set()
    for connection in active_connections:
        try:
            await connection.send_json(state_msg)
        except Exception as e:
            logger.error(f"Error sending to WebSocket: {e}")
            disconnected.add(connection)
    
    # Remove disconnected connections
    active_connections.difference_update(disconnected)

