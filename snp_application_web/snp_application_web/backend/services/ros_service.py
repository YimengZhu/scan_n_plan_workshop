"""ROS service calling logic"""

import time
import logging
from typing import Optional, Dict
from std_srvs.srv import Trigger, Empty
from snp_msgs.srv import (
    GenerateScanMotionPlan,
    GenerateToolPaths,
    GenerateMotionPlan,
    ExecuteMotionPlan,
    AddScanLink,
)
from industrial_reconstruction_msgs.srv import StartReconstruction, StopReconstruction

from .. import state

logger = logging.getLogger(__name__)


def call_ros_service_sync(service_name: str, request_data: Optional[Dict] = None, timeout: float = 10.0):
    """Helper function to call ROS 2 services synchronously"""
    if state.ros_node is None:
        raise RuntimeError("ROS 2 node not initialized")
    
    client = None
    request = None
    
    if service_name == "generate_scan_motion_plan":
        client = state.ros_node.scan_motion_plan_client
        request = GenerateScanMotionPlan.Request()
    elif service_name == "generate_tool_paths":
        client = state.ros_node.tool_paths_client
        request = GenerateToolPaths.Request()
        if request_data:
            request.mesh_filename = request_data.get("mesh_filename", "")
            request.mesh_frame = request_data.get("mesh_frame", "base_link")
    elif service_name == "generate_motion_plan":
        client = state.ros_node.motion_plan_client
        request = GenerateMotionPlan.Request()
        if request_data:
            if "tool_paths" in request_data:
                request.tool_paths = request_data["tool_paths"]
            request.motion_group = request_data.get("motion_group", "")
            request.tcp_frame = request_data.get("tcp_frame", "")
    elif service_name == "execute_motion_plan":
        client = state.ros_node.execute_motion_client
        request = ExecuteMotionPlan.Request()
        if request_data:
            if "motion_plan" in request_data:
                # request_data["motion_plan"] should be a trajectory_msgs/JointTrajectory
                request.motion_plan = request_data["motion_plan"]
            request.use_tool = request_data.get("use_tool", False)
    elif service_name == "add_scan_link":
        client = state.ros_node.add_scan_link_client
        request = AddScanLink.Request()
        if request_data:
            request.mesh_filename = request_data.get("mesh_filename", "")
            request.mesh_frame = request_data.get("mesh_frame", "base_link")
    elif service_name == "robot_enable":
        client = state.ros_node.robot_enable_client
        request = Trigger.Request()
    elif service_name == "robot_disable":
        client = state.ros_node.robot_disable_client
        request = Trigger.Request()
    elif service_name == "start_reconstruction":
        client = state.ros_node.start_reconstruction_client
        request = StartReconstruction.Request()
        if request_data:
            request.tracking_frame = request_data.get("tracking_frame", "camera_link")
            request.relative_frame = request_data.get("relative_frame", "base_link")
    elif service_name == "stop_reconstruction":
        client = state.ros_node.stop_reconstruction_client
        request = StopReconstruction.Request()
        if request_data:
            request.archive_directory = request_data.get("archive_directory", "")
            request.mesh_filepath = request_data.get("mesh_filepath", "")
            request.min_num_faces = request_data.get("min_num_faces", 0)
    elif service_name == "remove_scan_link":
        client = state.ros_node.remove_scan_link_client
        request = Empty.Request()
    else:
        raise ValueError(f"Unknown service: {service_name}")
    
    if not client.wait_for_service(timeout_sec=timeout):
        raise RuntimeError(f"Service {service_name} not available")
    
    future = client.call_async(request)
    
    # Wait for response - the executor is already spinning in background thread
    # We just need to wait for the future to complete without spinning
    start_time = time.time()
    while not future.done() and (time.time() - start_time) < timeout:
        # The background executor thread will process the service response
        # We just need to wait a bit and check if the future is done
        time.sleep(0.01)  # Small sleep to avoid busy waiting
    
    if future.done():
        response = future.result()
        return response
    else:
        raise RuntimeError(f"Service call to {service_name} timed out")

