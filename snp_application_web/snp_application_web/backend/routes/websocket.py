"""WebSocket API routes"""

import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from .. import state
from ..ros_node import broadcast_robot_state

logger = logging.getLogger(__name__)

router = APIRouter(tags=["websocket"])


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    try:
        await websocket.accept()
        state.active_connections.add(websocket)
        logger.info(f"WebSocket client connected. Total connections: {len(state.active_connections)}")
        
        # Send initial state
        await broadcast_robot_state()
        
        while True:
            # Keep connection alive and handle incoming messages
            try:
                data = await websocket.receive_text()
                # Handle incoming messages if needed
                logger.debug(f"Received WebSocket message: {data}")
            except WebSocketDisconnect:
                logger.info("WebSocket client disconnected normally")
                break
            except Exception as e:
                logger.error(f"WebSocket error: {e}", exc_info=True)
                break
    
    except Exception as e:
        logger.error(f"Error in WebSocket endpoint: {e}", exc_info=True)
    finally:
        state.active_connections.discard(websocket)
        logger.info(f"WebSocket client disconnected. Remaining connections: {len(state.active_connections)}")

