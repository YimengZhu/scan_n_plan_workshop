"""Global state management for the application"""

from typing import Set, Optional
from fastapi import WebSocket
import asyncio

# Global ROS 2 node
ros_node: Optional[object] = None
ros_executor: Optional[object] = None
ros_thread: Optional[object] = None

# Global asyncio event loop for thread-safe coroutine scheduling
asyncio_loop: Optional[asyncio.AbstractEventLoop] = None

# WebSocket connections
active_connections: Set[WebSocket] = set()

# Robot state
robot_state = {
    "joint_states": None,
    "current_pose": None,
    "status": "idle",
    "current_task": None,
    "progress": 0,
}

