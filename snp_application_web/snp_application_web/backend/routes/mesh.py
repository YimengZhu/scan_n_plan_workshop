"""Mesh file serving API routes"""

import os
import logging
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from ament_index_python.packages import get_package_share_directory

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["mesh"])


@router.get("/mesh/{package_path:path}")
async def get_mesh_file(package_path: str):
    """Serve mesh files from ROS packages
    
    Converts package:// URIs to actual file paths.
    Example: /api/mesh/snp_blending/urdf/fr3/visual/link0.dae
    """
    logger.info(f"Mesh file request: {package_path}")
    try:
        # Parse package:// URI format
        # package://package_name/path/to/file.dae -> package_name/path/to/file.dae
        parts = package_path.split('/', 1)
        if len(parts) != 2:
            raise HTTPException(status_code=400, detail="Invalid mesh path format")
        
        pkg_name, file_path = parts
        logger.info(f"Parsed: package={pkg_name}, file_path={file_path}")
        
        # Get package share directory
        # Try the requested package first, then try common alternatives
        pkg_share_dir = None
        pkg_names_to_try = [pkg_name]
        
        # Common package name variations
        if pkg_name == 'snp_blending':
            pkg_names_to_try.extend(['snp_automate_2023', 'snp_automate'])
        elif pkg_name == 'snp_automate_2023':
            pkg_names_to_try.extend(['snp_blending', 'snp_automate'])
        
        for try_pkg_name in pkg_names_to_try:
            try:
                pkg_share_dir = get_package_share_directory(try_pkg_name)
                logger.info(f"Found package '{try_pkg_name}' for requested '{pkg_name}'")
                break
            except Exception as e:
                logger.debug(f"Package '{try_pkg_name}' not found via ament_index: {e}")
                continue
        
        if pkg_share_dir is None:
            # Try to find the file in common locations as a fallback
            logger.warning(f"Package {pkg_name} not found via ament_index (tried: {pkg_names_to_try}), trying fallback paths")
            logger.debug(f"Looking for file: {file_path}")
            
            # Check if AMENT_PREFIX_PATH is set and search there
            ament_prefix = os.environ.get('AMENT_PREFIX_PATH', '')
            logger.debug(f"AMENT_PREFIX_PATH: {ament_prefix}")
            if ament_prefix:
                for prefix_path in ament_prefix.split(os.pathsep):
                    logger.debug(f"Trying prefix path: {prefix_path}")
                    for try_pkg_name in pkg_names_to_try:
                        fallback_path = os.path.join(prefix_path, 'share', try_pkg_name, file_path)
                        logger.debug(f"Checking fallback path: {fallback_path}")
                        if os.path.exists(fallback_path):
                            pkg_share_dir = os.path.join(prefix_path, 'share', try_pkg_name)
                            logger.info(f"Found file using fallback path: {fallback_path}")
                            break
                    if pkg_share_dir:
                        break
            
            # Also try source directory as last resort
            if pkg_share_dir is None:
                logger.debug("Trying source directory fallback")
                # Try multiple workspace locations
                workspace_locations = []
                
                # From COLCON_PREFIX_PATH
                colcon_prefix = os.environ.get('COLCON_PREFIX_PATH', '')
                logger.debug(f"COLCON_PREFIX_PATH: {colcon_prefix}")
                if colcon_prefix:
                    for prefix in colcon_prefix.split(os.pathsep):
                        if '/install' in prefix:
                            workspace_src = prefix.replace('/install', '/src')
                            if os.path.exists(workspace_src):
                                workspace_locations.append(workspace_src)
                                logger.debug(f"Added workspace from COLCON_PREFIX_PATH: {workspace_src}")
                
                # Common workspace locations
                workspace_locations.extend([
                    '/home/a/ws/src/scan_n_plan_workshop',
                    '/home/a/ws/src',
                    os.path.expanduser('~/ws/src'),
                ])
                logger.debug(f"Workspace locations to try: {workspace_locations}")
                
                for workspace_src in workspace_locations:
                    if not os.path.exists(workspace_src):
                        logger.debug(f"Workspace location does not exist: {workspace_src}")
                        continue
                    logger.debug(f"Checking workspace: {workspace_src}")
                    for try_pkg_name in pkg_names_to_try:
                        source_path = os.path.join(workspace_src, try_pkg_name, file_path)
                        logger.debug(f"Checking source path: {source_path} (exists: {os.path.exists(source_path)})")
                        if os.path.exists(source_path):
                            pkg_share_dir = os.path.join(workspace_src, try_pkg_name)
                            logger.info(f"Found file in source directory: {source_path}")
                            break
                    if pkg_share_dir:
                        break
            
            if pkg_share_dir is None:
                logger.error(f"Package {pkg_name} not found (tried: {pkg_names_to_try})")
                raise HTTPException(status_code=404, detail=f"Package '{pkg_name}' not found. Make sure the package is built and the workspace is sourced.")
        
        # Construct full file path
        full_path = os.path.join(pkg_share_dir, file_path)
        
        # Security check: ensure the file is within the package directory
        full_path = os.path.normpath(full_path)
        pkg_share_dir = os.path.normpath(pkg_share_dir)
        if not full_path.startswith(pkg_share_dir):
            raise HTTPException(status_code=403, detail="Access denied: path outside package directory")
        
        # Check if file exists
        if not os.path.exists(full_path):
            logger.warning(f"Mesh file not found: {full_path}")
            raise HTTPException(status_code=404, detail=f"Mesh file not found: {package_path}")
        
        # Determine media type based on file extension
        ext = os.path.splitext(full_path)[1].lower()
        media_types = {
            '.dae': 'model/vnd.collada+xml',
            '.stl': 'model/stl',
            '.obj': 'model/obj',
            '.gltf': 'model/gltf+json',
            '.glb': 'model/gltf-binary',
        }
        media_type = media_types.get(ext, 'application/octet-stream')
        
        return FileResponse(full_path, media_type=media_type)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error serving mesh file: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error serving mesh file: {str(e)}")

