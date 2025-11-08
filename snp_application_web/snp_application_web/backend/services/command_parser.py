"""Natural language command parsing"""

from typing import Dict


def parse_natural_language_command(command: str) -> Dict:
    """
    Parse natural language command and map to behavior tree actions.
    Returns a dictionary with action type and parameters.
    """
    command_lower = command.lower().strip()
    
    # Scan commands
    if any(word in command_lower for word in ["scan", "scanning", "scan path"]):
        return {
            "action": "generate_scan_motion_plan",
            "parameters": {}
        }
    
    # Tool path planning commands
    if any(word in command_lower for word in ["tool path", "toolpath", "plan tool", "generate tool"]):
        return {
            "action": "generate_tool_paths",
            "parameters": {}
        }
    
    # Motion planning commands
    if any(word in command_lower for word in ["plan motion", "motion plan", "plan trajectory", "generate motion"]):
        return {
            "action": "generate_motion_plan",
            "parameters": {}
        }
    
    # Execute commands
    if any(word in command_lower for word in ["execute", "run", "start execution", "execute motion"]):
        return {
            "action": "execute_motion",
            "parameters": {}
        }
    
    # Enable robot
    if any(word in command_lower for word in ["enable robot", "enable", "power on"]):
        return {
            "action": "enable_robot",
            "parameters": {}
        }
    
    # Disable robot
    if any(word in command_lower for word in ["disable robot", "disable", "power off"]):
        return {
            "action": "disable_robot",
            "parameters": {}
        }
    
    # Start reconstruction
    if any(word in command_lower for word in ["start reconstruction", "start scan", "begin scan"]):
        return {
            "action": "start_reconstruction",
            "parameters": {}
        }
    
    # Stop reconstruction
    if any(word in command_lower for word in ["stop reconstruction", "stop scan", "end scan"]):
        return {
            "action": "stop_reconstruction",
            "parameters": {}
        }
    
    # Unknown command
    return {
        "action": "unknown",
        "parameters": {}
    }

