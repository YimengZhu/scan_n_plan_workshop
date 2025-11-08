"""Pydantic models for API requests and responses"""

from typing import Dict, Optional
from pydantic import BaseModel


class CommandRequest(BaseModel):
    command: str
    parameters: Optional[Dict] = None


class CommandResponse(BaseModel):
    success: bool
    message: str
    task_id: Optional[str] = None


class RobotStateResponse(BaseModel):
    joint_states: Optional[Dict] = None
    current_pose: Optional[Dict] = None
    status: str
    current_task: Optional[str] = None
    progress: int

