#!/usr/bin/env python3

"""Main FastAPI application server"""

import asyncio
import logging
import threading
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import rclpy
from rclpy.node import Node
from rclpy.executors import MultiThreadedExecutor
import uvicorn

from . import state
from .ros_node import ROS2Node
from .routes import robot, command, mesh, websocket

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="SNP Web Application API")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(robot.router)
app.include_router(command.router)
app.include_router(mesh.router)
app.include_router(websocket.router)


@app.get("/")
async def root():
    return {"message": "SNP Web Application API", "status": "running"}


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "ros_node": state.ros_node is not None,
        "websocket_connections": len(state.active_connections),
    }


@app.on_event("startup")
async def startup_event():
    """Initialize ROS 2 on startup"""
    # Store the event loop for thread-safe coroutine scheduling
    state.asyncio_loop = asyncio.get_event_loop()
    
    if not rclpy.ok():
        rclpy.init()
    
    # Create a temporary node to get parameters first
    temp_node = Node("snp_web_server_temp")
    temp_node.declare_parameter('robot_description', '')
    temp_node.declare_parameter('host', '0.0.0.0')
    temp_node.declare_parameter('port', 8000)
    
    # Get robot_description parameter - try both node-specific and global namespace
    robot_desc = temp_node.get_parameter('robot_description').get_parameter_value().string_value
    
    # If empty, try to get from global namespace (common ROS 2 pattern)
    if not robot_desc:
        try:
            # Try to get from parent namespace or global
            global_temp = Node("snp_web_server_global", namespace='')
            global_temp.declare_parameter('robot_description', '')
            robot_desc = global_temp.get_parameter('robot_description').get_parameter_value().string_value
            global_temp.destroy_node()
        except Exception as e:
            logger.debug(f"Could not get robot_description from global namespace: {e}")
    
    state.ros_node = ROS2Node()
    
    # Set robot_description if it was provided
    if robot_desc:
        state.ros_node.robot_description = robot_desc
        logger.info(f"Robot description loaded from parameter ({len(robot_desc)} chars)")
    else:
        logger.warning("Robot description parameter not set. Set it when launching: ros2 run snp_application_web snp_web_server --ros-args -p robot_description:='$(xacro /path/to/robot.urdf.xacro)'")
    
    # Declare parameters
    state.ros_node.declare_parameter('host', '0.0.0.0')
    state.ros_node.declare_parameter('port', 8000)
    
    temp_node.destroy_node()
    
    state.ros_executor = MultiThreadedExecutor()
    state.ros_executor.add_node(state.ros_node)
    
    def spin_ros():
        while rclpy.ok():
            state.ros_executor.spin_once(timeout_sec=0.1)
    
    state.ros_thread = threading.Thread(target=spin_ros, daemon=True)
    state.ros_thread.start()
    
    logger.info("ROS 2 node started")
    if state.ros_node.robot_description:
        logger.info(f"Robot description loaded ({len(state.ros_node.robot_description)} chars)")
    else:
        logger.warning("Robot description not provided. Visualization may not work properly.")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    if state.ros_node is not None:
        state.ros_node.destroy_node()
    
    if rclpy.ok():
        rclpy.shutdown()
    
    logger.info("ROS 2 node shutdown")


def main():
    """Main entry point"""
    # Initialize ROS 2 first to get parameters
    if not rclpy.ok():
        rclpy.init()
    
    # Create a temporary node to get parameters
    temp_node = Node("snp_web_server_temp")
    temp_node.declare_parameter('host', '0.0.0.0')
    temp_node.declare_parameter('port', 8000)
    
    host = temp_node.get_parameter('host').get_parameter_value().string_value
    port = temp_node.get_parameter('port').get_parameter_value().integer_value
    
    temp_node.destroy_node()
    
    # Run the FastAPI app
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
