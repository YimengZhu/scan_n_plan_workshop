import React, { useEffect, useRef, useState } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Grid } from '@react-three/drei';
import { useWebSocket } from '../hooks/useWebSocket';
import axios from 'axios';
import { SimpleURDFParser } from '../utils/urdfParser';
import * as THREE from 'three';
import './RobotVisualization.css';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

// Component to render a single link with visual geometry
function LinkVisual({ link, linkName }) {
  const [meshes, setMeshes] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    console.log(`[LinkVisual] Rendering link: ${linkName}`);
    if (!link) {
      console.log(`[LinkVisual] Link ${linkName} is null`);
      setLoading(false);
      return;
    }

    // Try to use visuals array first, then fall back to visual
    const visuals = link.visuals || (link.visual ? [link.visual] : []);
    
    console.log(`[LinkVisual] Link ${linkName} has ${visuals.length} visual(s)`);
    
    if (visuals.length === 0) {
      console.log(`[LinkVisual] Link ${linkName} has no visual geometry`);
      setLoading(false);
      return;
    }

    const parser = new SimpleURDFParser();
    const loadMeshes = async () => {
      try {
        const meshPromises = visuals
          .filter(v => v && v.geometry)
          .map(async (visual) => {
            try {
              if (visual.geometry.type === 'mesh') {
                // Load mesh file asynchronously
                const filename = visual.geometry.filename;
                const scale = visual.geometry.scale || [1, 1, 1];
                console.log(`[LinkVisual] Loading mesh file for link ${linkName}: ${filename}`);
                const loadedMesh = await parser.loadMeshFile(filename, scale);
                console.log(`[LinkVisual] Successfully loaded mesh for link ${linkName}: ${filename}`);
                
                // Apply material if available
                if (visual.material && visual.material.type === 'color') {
                  loadedMesh.traverse((child) => {
                    if (child.isMesh) {
                      child.material = new THREE.MeshStandardMaterial({
                        color: visual.material.color,
                        opacity: visual.material.opacity,
                        transparent: visual.material.opacity < 1,
                      });
                    }
                  });
                }
                
                return {
                  mesh: loadedMesh,
                  origin: visual.origin,
                };
              } else {
                // Create geometry synchronously for box, cylinder, sphere
                return {
                  mesh: parser.createMesh(visual.geometry, visual.material),
                  origin: visual.origin,
                };
              }
            } catch (error) {
              console.error(`Error creating/loading mesh for visual in link ${linkName}:`, error);
              // Return placeholder on error
              return {
                mesh: parser.createMesh(visual.geometry, visual.material),
                origin: visual.origin,
              };
            }
          });
        
        const loadedMeshes = await Promise.all(meshPromises);
        const validMeshes = loadedMeshes.filter(m => m !== null);
        
        console.log(`[LinkVisual] Created/loaded ${validMeshes.length} mesh(es) for link ${linkName}`, {
          meshCount: validMeshes.length,
          visualCount: visuals.length,
          geometryTypes: visuals.map(v => v?.geometry?.type).filter(Boolean),
        });
        
        setMeshes(validMeshes);
      } catch (error) {
        console.error(`Error creating meshes for link ${linkName}:`, error);
      } finally {
        setLoading(false);
      }
    };

    loadMeshes();
  }, [link, linkName]);

  if (loading) {
    // Don't show anything while loading - meshes will appear when ready
    return null;
  }

  if (meshes.length === 0) {
    // Don't show placeholder if no visual geometry - just return nothing
    return null;
  }

  return (
    <>
      {meshes.map((meshData, index) => {
        const [x, y, z] = meshData.origin.xyz;
        const [roll, pitch, yaw] = meshData.origin.rpy;
        return (
          <primitive
            key={index}
            object={meshData.mesh}
            position={[x, y, z]}
            rotation={[roll, pitch, yaw]}
          />
        );
      })}
    </>
  );
}

// Component to render a joint and its child link
function JointGroup({ joint, robotModel, jointStates, linkRefs }) {
  const jointRef = useRef();
  const childLink = robotModel.links.get(joint.child);
  
  // Calculate transform from joint origin
  const [x, y, z] = joint.origin.xyz;
  const [roll, pitch, yaw] = joint.origin.rpy;

  // Track previous angle to detect changes
  const prevAngleRef = useRef(null);
  
  // Apply joint rotation around axis - must be called unconditionally
  useFrame(() => {
    if (jointRef.current && joint.type !== 'fixed') {
      const [ax, ay, az] = joint.axis || [1, 0, 0];
      const axis = new THREE.Vector3(ax, ay, az).normalize();
      
      // Get current joint angle
      let currentAngle = 0;
      if (jointStates && jointStates.names && jointStates.positions) {
        const currentIndex = jointStates.names.indexOf(joint.name);
        if (currentIndex !== undefined && currentIndex >= 0 && currentIndex < jointStates.positions.length) {
          currentAngle = jointStates.positions[currentIndex];
          
          // Log when angle changes
          if (prevAngleRef.current !== null && Math.abs(prevAngleRef.current - currentAngle) > 0.001) {
            console.log(`[JointGroup] Joint ${joint.name} angle changed: ${prevAngleRef.current.toFixed(3)} -> ${currentAngle.toFixed(3)}`);
          }
          prevAngleRef.current = currentAngle;
        } else {
          // Log when joint name is not found in joint states
          if (joint.name && !joint.name.includes('world') && !joint.name.includes('table') && !joint.name.includes('floor')) {
            console.warn(`[JointGroup] Joint ${joint.name} not found in joint states. Available joints:`, jointStates.names);
          }
        }
      }
      
      // Create rotation quaternion around axis
      const quaternion = new THREE.Quaternion().setFromAxisAngle(axis, currentAngle);
      
      // Apply base rotation from origin
      const baseQuaternion = new THREE.Quaternion().setFromEuler(
        new THREE.Euler(roll, pitch, yaw, 'XYZ')
      );
      
      // Combine rotations: first apply base rotation, then joint rotation
      jointRef.current.quaternion.copy(baseQuaternion).multiply(quaternion);
    }
  });

  if (!childLink) {
    console.warn(`Joint ${joint.name}: Child link ${joint.child} not found in model`);
    return null;
  }

  // Find all joints where this link is a parent
  const childJoints = Array.from(robotModel.joints.values())
    .filter(j => j.parent === joint.child);
  
  console.log(`[JointGroup] ${joint.name}: Rendering child link ${joint.child}, found ${childJoints.length} child joint(s):`, childJoints.map(j => j.name));
  
  // Debug: If no child joints found, check if there are any joints at all
  if (childJoints.length === 0) {
    const allJointsWithThisChild = Array.from(robotModel.joints.values())
      .filter(j => j.child === joint.child);
    console.log(`[JointGroup] ${joint.name}: No child joints found for link ${joint.child}. Joints with this as child:`, allJointsWithThisChild.map(j => `${j.name} (parent: ${j.parent})`));
    
    // Also check if there are any joints that might be children (check all joints)
    const allJoints = Array.from(robotModel.joints.values());
    console.log(`[JointGroup] ${joint.name}: All joints in model (${allJoints.length} total):`, allJoints.map(j => `${j.name}: ${j.parent} -> ${j.child}`));
  }

  return (
    <group
      ref={jointRef}
      position={[x, y, z]}
    >
      {/* Render the child link visual */}
      <LinkVisual link={childLink} linkName={joint.child} />
      
      {/* Recursively render child joints */}
      {childJoints.map((childJoint) => (
        <JointGroup
          key={childJoint.name}
          joint={childJoint}
          robotModel={robotModel}
          jointStates={jointStates}
          linkRefs={linkRefs}
        />
      ))}
    </group>
  );
}

// Component to render URDF robot
function URDFRobot({ urdfString, jointStates, controlsRef }) {
  const [robotModel, setRobotModel] = useState(null);
  const rootRef = useRef();

  // Parse URDF string
  useEffect(() => {
    if (!urdfString) {
      console.log('URDF string is empty');
      return;
    }

    console.log('Parsing URDF, length:', urdfString.length);
    console.log('URDF preview (first 500 chars):', urdfString.substring(0, 500));

    try {
      const parser = new SimpleURDFParser();
      const model = parser.parse(urdfString);
      console.log('Parsed robot model:', model);
      console.log('[URDFParser] Total joints: ', model.joints.size);
      console.log('[URDFParser] Total links: ', model.links.size);
      
      // Log all joint names from URDF
      const urdfJointNames = Array.from(model.joints.keys());
      console.log('[URDFParser] Joint names from URDF:', urdfJointNames);
      
      // Log details about each link
      model.links.forEach((link, name) => {
        const visuals = link.visuals || (link.visual ? [link.visual] : []);
        console.log(`Link ${name}:`, {
          hasVisual: !!link.visual || visuals.length > 0,
          visualCount: visuals.length,
          visualGeometry: visuals.length > 0 ? visuals[0]?.geometry?.type : 'none',
          allVisualTypes: visuals.map(v => v?.geometry?.type).filter(Boolean),
        });
      });
      
      // Log all joints
      console.log(`[URDFParser] Total joints: ${model.joints.size}`);
      model.joints.forEach((joint, name) => {
        console.log(`[URDFParser] Joint ${name}:`, {
          parent: joint.parent,
          child: joint.child,
          type: joint.type,
          origin: joint.origin,
        });
      });
      
      // Log all links
      console.log(`[URDFParser] Total links: ${model.links.size}`);
      model.links.forEach((link, name) => {
        const visuals = link.visuals || (link.visual ? [link.visual] : []);
        console.log(`[URDFParser] Link ${name}:`, {
          hasVisual: visuals.length > 0,
          visualCount: visuals.length,
        });
      });
      
      setRobotModel(model);
    } catch (error) {
      console.error('Error parsing URDF:', error);
      console.error('Error stack:', error.stack);
    }
  }, [urdfString]);
  
  // Log joint states when they change
  useEffect(() => {
    if (jointStates && jointStates.names && robotModel) {
      console.log('[URDFRobot] Joint states received:', {
        names: jointStates.names,
        positions: jointStates.positions?.map(p => p?.toFixed(3)),
        count: jointStates.names.length,
      });
      
      // Check if URDF joint names match joint state names
      const urdfJointNames = Array.from(robotModel.joints.keys());
      const missingJoints = urdfJointNames.filter(name => !jointStates.names.includes(name));
      const extraJoints = jointStates.names.filter(name => !urdfJointNames.includes(name));
      
      if (missingJoints.length > 0) {
        console.warn('[URDFRobot] URDF joints not found in joint states:', missingJoints);
      }
      if (extraJoints.length > 0) {
        console.warn('[URDFRobot] Joint states not found in URDF:', extraJoints);
      }
    }
  }, [jointStates, robotModel]);

  // Auto-fit camera to robot after meshes are loaded
  useEffect(() => {
    if (!rootRef.current || !controlsRef || !robotModel) return;
    
    // Wait a bit for meshes to load
    const timer = setTimeout(() => {
      try {
        const box = new THREE.Box3();
        // Traverse all children to get bounding box
        rootRef.current.traverse((child) => {
          if (child.isMesh || child.isGroup || child.isObject3D) {
            const childBox = new THREE.Box3();
            childBox.setFromObject(child);
            if (!childBox.isEmpty()) {
              box.union(childBox);
            }
          }
        });
        
        if (box.isEmpty()) {
          console.log('Bounding box is empty, skipping auto-fit');
          return;
        }
        
        const center = box.getCenter(new THREE.Vector3());
        const size = box.getSize(new THREE.Vector3());
        const maxDim = Math.max(size.x, size.y, size.z);
        const distance = maxDim * 1.5; // Distance to view the entire robot with padding
        
        // Update camera position and target
        if (controlsRef.current) {
          controlsRef.current.target.copy(center);
          // Set camera position relative to center
          const camera = controlsRef.current.object;
          const direction = new THREE.Vector3(1, 1, 1).normalize();
          camera.position.copy(center).add(direction.multiplyScalar(distance));
          controlsRef.current.update();
        }
        
        console.log('Robot bounding box calculated:', {
          center: [center.x, center.y, center.z],
          size: [size.x, size.y, size.z],
          maxDim,
          distance
        });
      } catch (error) {
        console.error('Error calculating bounding box:', error);
      }
    }, 3000); // Wait 3 seconds for meshes to load
    
    return () => clearTimeout(timer);
  }, [robotModel, controlsRef]);

  if (!robotModel) {
    console.log('Robot model not loaded yet');
    return null;
  }

  if (!robotModel.rootLink) {
    console.error('No root link found in robot model');
    return null;
  }

  // Find all joints connected to root link
  const rootJoints = Array.from(robotModel.joints.values())
    .filter(j => j.parent === robotModel.rootLink);

  console.log('[URDFRobot] Root link:', robotModel.rootLink);
  console.log('[URDFRobot] Root joints:', rootJoints.map(j => j.name));
  console.log('[URDFRobot] Root joints details:', rootJoints.map(j => ({
    name: j.name,
    parent: j.parent,
    child: j.child,
    type: j.type,
    origin: j.origin,
  })));
  
  // Debug: Find all joints where base_link is parent
  const baseLinkJoints = Array.from(robotModel.joints.values())
    .filter(j => j.parent === 'base_link');
  console.log(`[URDFRobot] Joints with base_link as parent: ${baseLinkJoints.length}`, baseLinkJoints.map(j => j.name));
  
  // Debug: Find all joints (to see the full structure)
  console.log(`[URDFRobot] All joints in model:`, Array.from(robotModel.joints.keys()));

  // Render root link visual if it exists
  const rootLink = robotModel.links.get(robotModel.rootLink);
  console.log('[URDFRobot] Root link object:', rootLink);
  console.log(`[URDFRobot] Rendering robot with root link: ${robotModel.rootLink}, ${rootJoints.length} root joint(s)`);

  return (
    <group ref={rootRef} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]} scale={[1, 1, 1]}>
      {/* Render root link */}
      {rootLink && (
        <>
          {console.log(`[URDFRobot] Rendering root link: ${robotModel.rootLink}`) || null}
          <LinkVisual link={rootLink} linkName={robotModel.rootLink} />
        </>
      )}
      
      {/* Render all joints connected to root */}
      {rootJoints.length > 0 ? (
        rootJoints.map((joint) => {
          console.log(`[URDFRobot] Rendering root joint: ${joint.name} -> ${joint.child}`);
          return (
            <JointGroup
              key={joint.name}
              joint={joint}
              robotModel={robotModel}
              jointStates={jointStates}
              linkRefs={{}}
            />
          );
        })
      ) : (
        console.log(`[URDFRobot] No root joints found!`) || null
      )}
    </group>
  );
}

function RobotVisualization() {
  const [robotState, setRobotState] = useState(null);
  const [urdfString, setUrdfString] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const ws = useWebSocket('ws://localhost:8000/ws');
  const controlsRef = useRef();

  // Load URDF on mount
  useEffect(() => {
    const loadURDF = async () => {
      try {
        setLoading(true);
        const response = await axios.get(`${API_BASE_URL}/api/robot_description`);
        console.log('Robot description API response:', response);
        if (response.data && response.data.urdf) {
          console.log('URDF loaded successfully, length:', response.data.urdf.length);
          console.log('URDF starts with:', response.data.urdf.substring(0, 200));
          setUrdfString(response.data.urdf);
          setError(null);
        } else {
          console.error('Robot description is empty in response:', response.data);
          setError('Robot description is empty');
        }
      } catch (err) {
        console.error('Error loading URDF:', err);
        const errorMessage = err.response?.data?.detail || err.message || 'Unknown error';
        setError(`Failed to load robot description: ${errorMessage}. Using fallback visualization.`);
        console.warn('Make sure the robot_description parameter is set when launching the server.');
      } finally {
        setLoading(false);
      }
    };

    loadURDF();
  }, []);

  // Update robot state from WebSocket
  useEffect(() => {
    if (ws) {
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === 'robot_state') {
          setRobotState(data.data);
          // Log joint states for debugging
          if (data.data && data.data.joint_states) {
            console.log('Joint states received from WebSocket:', {
              names: data.data.joint_states.names,
              positions: data.data.joint_states.positions?.map(p => p?.toFixed(3)),
              count: data.data.joint_states.names?.length,
            });
          }
        }
      };
    }
  }, [ws]);

  // Fallback simple robot visualization if URDF fails to load
  const renderFallbackRobot = () => {
    if (!robotState || !robotState.joint_states) {
      return null;
    }

    const { joint_states } = robotState;
    const positions = joint_states.positions || [];

    return (
      <group>
        {/* Base */}
        <mesh position={[0, 0.05, 0]}>
          <cylinderGeometry args={[0.15, 0.15, 0.1]} />
          <meshStandardMaterial color="#4a4a4a" />
        </mesh>

        {/* Links - Franka FR3 has 7 joints */}
        {positions.slice(0, 7).map((pos, index) => {
          const linkLength = 0.3;
          const linkRadius = 0.05;
          const yOffset = 0.1 + index * linkLength;
          
          return (
            <group key={index} position={[0, yOffset, 0]} rotation={[0, 0, pos]}>
              <mesh position={[0, linkLength / 2, 0]}>
                <cylinderGeometry args={[linkRadius, linkRadius, linkLength]} />
                <meshStandardMaterial color={`hsl(${180 + index * 30}, 70%, 50%)`} />
              </mesh>
            </group>
          );
        })}

        {/* End effector */}
        <mesh position={[0, 0.1 + positions.length * 0.3, 0]}>
          <boxGeometry args={[0.05, 0.05, 0.05]} />
          <meshStandardMaterial color="#ff6b6b" />
        </mesh>
      </group>
    );
  };

  return (
    <div className="robot-visualization">
      <div className="canvas-container">
        {loading ? (
          <div className="loading-overlay">
            <p>Loading robot model...</p>
          </div>
        ) : error && !urdfString ? (
          <div className="error-overlay">
            <p>{error}</p>
          </div>
        ) : (
          <Canvas camera={{ position: [2, 2, 2], fov: 50, near: 0.01, far: 1000 }}>
            <ambientLight intensity={0.6} />
            <directionalLight position={[5, 5, 5]} intensity={1} />
            <directionalLight position={[-5, -5, -5]} intensity={0.5} />
            <pointLight position={[10, 10, 10]} intensity={0.5} />
            <Grid args={[20, 20]} cellColor="#3a3a3a" sectionColor="#2a2a2a" />
            <OrbitControls 
              ref={controlsRef}
              enableDamping 
              dampingFactor={0.05}
              minDistance={0.1}
              maxDistance={100}
              target={[0, 0, 0.5]}
              autoRotate={false}
            />
            {urdfString ? (
              <URDFRobot 
                urdfString={urdfString} 
                jointStates={robotState?.joint_states}
                controlsRef={controlsRef}
              />
            ) : (
              renderFallbackRobot()
            )}
            <axesHelper args={[1]} />
          </Canvas>
        )}
      </div>
    </div>
  );
}

export default RobotVisualization;
