# SNP Web Application

Web-based application for Scan-N-Plan with FastAPI backend and React frontend.

## Overview

This package provides a web-based interface for controlling the Scan 'N Plan robot system. It includes:

- **FastAPI Backend**: REST API and WebSocket server for robot control
- **React Frontend**: Interactive UI with robot visualization and chatbot interface

## Features

- Natural language command interface
- Real-time robot state visualization
- WebSocket-based real-time updates
- REST API for robot control
- Behavior tree integration

## Installation

### Backend

The backend is installed as part of the ROS 2 package:

```bash
cd /path/to/workspace
colcon build --packages-select snp_application_web
source install/setup.bash
```

### Frontend

```bash
cd frontend
npm install --legacy-peer-deps
```

## Running

### Backend

**Important**: The `robot_description` parameter must be set when launching the server.

#### Option 1: Using launch file with robot description file

```bash
ros2 launch snp_application_web snp_web_server_with_robot.launch.py \
  robot_description_file:=$(find-pkg-share snp_automate_2023)/urdf/workcell_fr3.xacro
```

#### Option 2: Using launch file with robot description parameter

```bash
ros2 launch snp_application_web snp_web_server.launch.py \
  robot_description:="$(xacro $(find-pkg-share snp_automate_2023)/urdf/workcell_fr3.xacro)"
```

#### Option 3: Direct launch with parameter

```bash
ros2 run snp_application_web snp_web_server \
  --ros-args \
  -p robot_description:="$(xacro $(find-pkg-share snp_automate_2023)/urdf/workcell_fr3.xacro)"
```

#### Option 4: Include in your main launch file

```xml
<include file="$(find-pkg-share snp_application_web)/launch/snp_web_server.launch.py">
  <arg name="robot_description" value="$(var robot_description)"/>
</include>
```

The server will start on `http://localhost:8000` (or the port you specify).

### Frontend

```bash
cd frontend
npm start
```

The frontend will start on `http://localhost:3000`.

## API Endpoints

### REST API

- `GET /` - API status
- `GET /api/robot_state` - Get current robot state
- `GET /api/robot_description` - Get robot URDF description
- `POST /api/command` - Execute a natural language command

### WebSocket

- `WS /ws` - WebSocket endpoint for real-time robot state updates

## Natural Language Commands

The chatbot accepts natural language commands that map to behavior tree actions:

- "scan" → Generate scan motion plan
- "plan tool path" → Generate tool paths
- "plan motion" → Generate motion plan
- "execute motion" → Execute the motion plan
- "enable robot" → Enable the robot
- "disable robot" → Disable the robot
- "start reconstruction" → Start reconstruction
- "stop reconstruction" → Stop reconstruction

## Architecture

The application consists of:

1. **FastAPI Backend** (`snp_application_web/backend/server.py`):
   - ROS 2 node integration
   - Service client for behavior tree actions
   - WebSocket server for real-time updates
   - Natural language command parsing

2. **React Frontend** (`frontend/`):
   - Robot visualization component (Three.js)
   - Chatbot component for commands
   - WebSocket client for real-time updates

## Dependencies

### Backend
- FastAPI
- Uvicorn
- rclpy (ROS 2 Python client)
- WebSockets

### Frontend
- React
- Three.js / @react-three/fiber
- Axios
- Socket.io-client

## Configuration

The backend can be configured via ROS 2 parameters. The frontend API URL can be configured via environment variable:

```bash
export REACT_APP_API_URL=http://localhost:8000
```

## Troubleshooting

### Robot description not loading

If you see "Failed to load robot description", make sure:

1. The `robot_description` parameter is set when launching the server
2. The parameter contains valid URDF XML
3. Check the server logs for error messages

Example:
```bash
ros2 run snp_application_web snp_web_server \
  --ros-args \
  -p robot_description:="$(xacro $(find-pkg-share snp_automate_2023)/urdf/workcell_fr3.xacro)"
```

### WebSocket connection issues

- Make sure the backend is running on the correct port
- Check browser console for connection errors
- Verify CORS settings if accessing from a different origin
