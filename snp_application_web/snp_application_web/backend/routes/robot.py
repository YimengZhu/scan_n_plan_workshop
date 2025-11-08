"""Robot-related API routes"""

import logging
from fastapi import APIRouter, HTTPException
from rclpy.node import Node

from ..models import RobotStateResponse
from .. import state

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["robot"])


@router.get("/robot_state", response_model=RobotStateResponse)
async def get_robot_state():
    """Get current robot state"""
    return RobotStateResponse(
        joint_states=state.robot_state["joint_states"],
        current_pose=state.robot_state["current_pose"],
        status=state.robot_state["status"],
        current_task=state.robot_state["current_task"],
        progress=state.robot_state["progress"],
    )


@router.get("/robot_description")
async def get_robot_description():
    """Get robot URDF description"""
    if state.ros_node is None:
        raise HTTPException(status_code=503, detail="ROS 2 node not initialized")
    
    # Try to get robot_description from the node
    robot_desc = getattr(state.ros_node, 'robot_description', '')
    
    # If not set, try to get it from global parameters
    if not robot_desc:
        try:
            temp_node = Node("snp_web_server_temp_param")
            temp_node.declare_parameter('robot_description', '')
            robot_desc = temp_node.get_parameter('robot_description').get_parameter_value().string_value
            temp_node.destroy_node()
        except Exception as e:
            logger.warning(f"Could not get robot_description parameter: {e}")
    
    if not robot_desc:
        raise HTTPException(
            status_code=404, 
            detail="Robot description not available. Please set the 'robot_description' parameter when launching the node."
        )
    
    return {"urdf": robot_desc}

