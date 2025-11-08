"""Command execution API routes"""

import asyncio
import concurrent.futures
import logging
from fastapi import APIRouter

from ..models import CommandRequest, CommandResponse
from .. import state
from ..services.command_parser import parse_natural_language_command
from ..services.ros_service import call_ros_service_sync
from ..ros_node import broadcast_robot_state

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["command"])


@router.post("/command", response_model=CommandResponse)
async def execute_command(request: CommandRequest):
    """Execute a natural language command"""
    try:
        # Parse the command
        parsed = parse_natural_language_command(request.command)
        action = parsed["action"]
        parameters = parsed.get("parameters", {})
        
        if request.parameters:
            parameters.update(request.parameters)
        
        if action == "unknown":
            return CommandResponse(
                success=False,
                message=f"Unknown command: {request.command}. Try: scan, plan tool path, plan motion, execute motion"
            )
        
        # Update robot state
        state.robot_state["status"] = "executing"
        state.robot_state["current_task"] = action
        
        # Execute the action
        message = ""
        
        # Execute ROS service calls in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        executor = concurrent.futures.ThreadPoolExecutor()
        
        if action == "generate_scan_motion_plan":
            response = await loop.run_in_executor(
                executor, call_ros_service_sync, "generate_scan_motion_plan"
            )
            if response.success:
                message = "Scan motion plan generated successfully"
            else:
                message = f"Failed to generate scan motion plan: {response.message}"
        
        elif action == "generate_tool_paths":
            # Get mesh filename from parameters or use default
            mesh_filename = parameters.get("mesh_filename", "")
            mesh_frame = parameters.get("mesh_frame", "base_link")
            
            response = await loop.run_in_executor(
                executor, call_ros_service_sync, "generate_tool_paths",
                {"mesh_filename": mesh_filename, "mesh_frame": mesh_frame}
            )
            if response.success:
                message = f"Tool paths generated successfully: {len(response.tool_paths)} paths"
            else:
                message = f"Failed to generate tool paths: {response.message}"
        
        elif action == "generate_motion_plan":
            # This requires tool_paths from blackboard, which we'd need to get from BT
            # For now, we'll call the service directly
            response = await loop.run_in_executor(
                executor, call_ros_service_sync, "generate_motion_plan", parameters
            )
            if response.success:
                message = "Motion plan generated successfully"
            else:
                message = f"Failed to generate motion plan: {response.message}"
        
        elif action == "execute_motion":
            # This would execute the motion plan
            response = await loop.run_in_executor(
                executor, call_ros_service_sync, "execute_motion_plan", parameters
            )
            if response.success:
                message = "Motion execution started successfully"
            else:
                message = f"Failed to execute motion: {response.message}"
        
        elif action == "enable_robot":
            response = await loop.run_in_executor(
                executor, call_ros_service_sync, "robot_enable"
            )
            if response.success:
                message = "Robot enabled successfully"
            else:
                message = f"Failed to enable robot: {response.message}"
        
        elif action == "disable_robot":
            response = await loop.run_in_executor(
                executor, call_ros_service_sync, "robot_disable"
            )
            if response.success:
                message = "Robot disabled successfully"
            else:
                message = f"Failed to disable robot: {response.message}"
        
        elif action == "start_reconstruction":
            response = await loop.run_in_executor(
                executor, call_ros_service_sync, "start_reconstruction", parameters
            )
            if response.success:
                message = "Reconstruction started successfully"
            else:
                message = f"Failed to start reconstruction: {response.message}"
        
        elif action == "stop_reconstruction":
            response = await loop.run_in_executor(
                executor, call_ros_service_sync, "stop_reconstruction", parameters
            )
            if response.success:
                message = "Reconstruction stopped successfully"
            else:
                message = f"Failed to stop reconstruction: {response.message}"
        
        # Update robot state
        state.robot_state["status"] = "idle" if "success" in message.lower() else "error"
        state.robot_state["current_task"] = None
        
        # Broadcast update
        await broadcast_robot_state()
        
        return CommandResponse(
            success="success" in message.lower() or "enabled" in message.lower() or "disabled" in message.lower(),
            message=message,
        )
    
    except Exception as e:
        logger.error(f"Error executing command: {e}", exc_info=True)
        state.robot_state["status"] = "error"
        state.robot_state["current_task"] = None
        await broadcast_robot_state()
        return CommandResponse(
            success=False,
            message=f"Error executing command: {str(e)}"
        )

