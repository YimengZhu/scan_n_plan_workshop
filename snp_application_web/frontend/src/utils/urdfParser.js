/**
 * Simple URDF parser for React Three Fiber
 * Parses basic URDF structure and creates Three.js meshes
 */

import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader.js';
import { OBJLoader } from 'three/examples/jsm/loaders/OBJLoader.js';
import { ColladaLoader } from 'three/examples/jsm/loaders/ColladaLoader.js';
import { PLYLoader } from 'three/examples/jsm/loaders/PLYLoader.js';

export class SimpleURDFParser {
  constructor() {
    this.links = new Map();
    this.joints = new Map();
    this.rootLink = null;
    this.loaders = {
      gltf: new GLTFLoader(),
      stl: new STLLoader(),
      obj: new OBJLoader(),
    };
  }

  parse(urdfString) {
    const parser = new DOMParser();
    const xmlDoc = parser.parseFromString(urdfString, 'text/xml');
    const robot = xmlDoc.querySelector('robot');
    
    if (!robot) {
      throw new Error('Invalid URDF: no robot element found');
    }

    // Parse links
    const linkElements = robot.querySelectorAll('link');
    console.log(`[URDFParser] Found ${linkElements.length} link elements in URDF`);
    linkElements.forEach((linkEl) => {
      const name = linkEl.getAttribute('name');
      // Get all visual elements (URDF can have multiple visuals per link)
      const visuals = linkEl.querySelectorAll('visual');
      const visual = visuals.length > 0 ? this.parseVisual(visuals[0]) : null;
      const link = {
        name,
        visual: visual,
        visuals: Array.from(visuals).map(v => this.parseVisual(v)),
        collision: null,
      };
      console.log(`[URDFParser] Parsed link: ${name} (${visuals.length} visual(s))`);
      this.links.set(name, link);
    });
    
    console.log(`[URDFParser] Total links parsed: ${this.links.size}`);

    // Parse joints
    const jointElements = robot.querySelectorAll('joint');
    console.log(`[URDFParser] Found ${jointElements.length} joint elements in URDF`);
    jointElements.forEach((jointEl) => {
      const name = jointEl.getAttribute('name');
      const type = jointEl.getAttribute('type');
      
      // Get parent and child - try different methods
      // Try without namespace first, then with namespace
      let parentEl = jointEl.querySelector('parent');
      let childEl = jointEl.querySelector('child');
      
      // If not found, try with namespace
      if (!parentEl) {
        parentEl = jointEl.querySelector('*|parent') || jointEl.getElementsByTagName('parent')[0];
      }
      if (!childEl) {
        childEl = jointEl.querySelector('*|child') || jointEl.getElementsByTagName('child')[0];
      }
      
      // Skip ROS 2 control interface joints (they don't have parent/child, only command_interface/state_interface)
      // These are not actual URDF joints
      if (!parentEl && !childEl) {
        const hasControlInterface = jointEl.querySelector('command_interface') || jointEl.querySelector('state_interface');
        if (hasControlInterface) {
          console.log(`[URDFParser] Skipping ROS 2 control interface joint: ${name} (not a URDF joint)`);
          return; // Skip this joint
        }
      }
      
      let parent = null;
      let child = null;
      
      if (parentEl) {
        // Try link attribute first (standard URDF)
        parent = parentEl.getAttribute('link');
        // If no link attribute, try textContent
        if (!parent) {
          parent = parentEl.textContent?.trim();
        }
        // Also try innerHTML if textContent doesn't work
        if (!parent) {
          parent = parentEl.innerHTML?.trim();
        }
      }
      
      if (childEl) {
        // Try link attribute first (standard URDF)
        child = childEl.getAttribute('link');
        // If no link attribute, try textContent
        if (!child) {
          child = childEl.textContent?.trim();
        }
        // Also try innerHTML if textContent doesn't work
        if (!child) {
          child = childEl.innerHTML?.trim();
        }
      }
      
      const origin = jointEl.querySelector('origin');
      
      const joint = {
        name,
        type,
        parent,
        child,
        origin: origin ? this.parseOrigin(origin) : { xyz: [0, 0, 0], rpy: [0, 0, 0] },
        axis: this.parseAxis(jointEl.querySelector('axis')),
        limit: this.parseLimit(jointEl.querySelector('limit')),
      };
      
      console.log(`[URDFParser] Parsed joint: ${name} (${type}) ${parent} -> ${child}`);
      
      // Always log details for joints with null parent/child (especially joint1-joint7)
      if (!parent || !child) {
        console.warn(`[URDFParser] Joint ${name} has missing parent or child: parent=${parent}, child=${child}`);
        console.warn(`[URDFParser] Parent element found: ${!!parentEl}, Child element found: ${!!childEl}`);
        if (parentEl) {
          console.warn(`[URDFParser] Parent element details:`, {
            tagName: parentEl.tagName,
            attributes: Array.from(parentEl.attributes).map(a => `${a.name}="${a.value}"`),
            textContent: parentEl.textContent,
            innerHTML: parentEl.innerHTML,
            outerHTML: parentEl.outerHTML?.substring(0, 200),
          });
        } else {
          console.warn(`[URDFParser] Parent element NOT FOUND for joint ${name}`);
        }
        if (childEl) {
          console.warn(`[URDFParser] Child element details:`, {
            tagName: childEl.tagName,
            attributes: Array.from(childEl.attributes).map(a => `${a.name}="${a.value}"`),
            textContent: childEl.textContent,
            innerHTML: childEl.innerHTML,
            outerHTML: childEl.outerHTML?.substring(0, 200),
          });
        } else {
          console.warn(`[URDFParser] Child element NOT FOUND for joint ${name}`);
        }
        // Log the full joint element for debugging
        console.warn(`[URDFParser] Full joint element (first 1000 chars):`, jointEl.outerHTML?.substring(0, 1000));
      }
      
      this.joints.set(name, joint);
      
      // Find root link (link with no parent)
      if (!this.rootLink) {
        this.rootLink = parent;
      }
    });
    
    console.log(`[URDFParser] Total joints parsed: ${this.joints.size}`);

    // Find actual root (link that is never a child)
    const allChildren = Array.from(this.joints.values()).map(j => j.child);
    const possibleRoots = Array.from(this.links.keys()).filter(link => !allChildren.includes(link));
    
    // Prefer 'world' or 'base_link' as root, otherwise use first available
    if (possibleRoots.includes('world')) {
      this.rootLink = 'world';
    } else if (possibleRoots.includes('base_link')) {
      this.rootLink = 'base_link';
    } else {
      this.rootLink = possibleRoots[0] || this.rootLink;
    }

    return {
      links: this.links,
      joints: this.joints,
      rootLink: this.rootLink,
    };
  }

  parseOrigin(originEl) {
    const xyz = originEl.getAttribute('xyz')?.split(' ').map(parseFloat) || [0, 0, 0];
    const rpy = originEl.getAttribute('rpy')?.split(' ').map(parseFloat) || [0, 0, 0];
    return { xyz, rpy };
  }

  parseAxis(axisEl) {
    if (!axisEl) return [1, 0, 0];
    return axisEl.getAttribute('xyz')?.split(' ').map(parseFloat) || [1, 0, 0];
  }

  parseLimit(limitEl) {
    if (!limitEl) return null;
    return {
      lower: parseFloat(limitEl.getAttribute('lower') || '-3.14159'),
      upper: parseFloat(limitEl.getAttribute('upper') || '3.14159'),
      effort: parseFloat(limitEl.getAttribute('effort') || '100'),
      velocity: parseFloat(limitEl.getAttribute('velocity') || '1'),
    };
  }

  parseVisual(visualEl) {
    const geometry = visualEl.querySelector('geometry');
    const material = visualEl.querySelector('material');
    const origin = visualEl.querySelector('origin');
    
    if (!geometry) return null;

    const visual = {
      geometry: this.parseGeometry(geometry),
      material: material ? this.parseMaterial(material) : null,
      origin: origin ? this.parseOrigin(origin) : { xyz: [0, 0, 0], rpy: [0, 0, 0] },
    };

    return visual;
  }

  parseGeometry(geometryEl) {
    // Box
    const box = geometryEl.querySelector('box');
    if (box) {
      const size = box.getAttribute('size')?.split(' ').map(parseFloat) || [1, 1, 1];
      return { type: 'box', size };
    }

    // Cylinder
    const cylinder = geometryEl.querySelector('cylinder');
    if (cylinder) {
      return {
        type: 'cylinder',
        radius: parseFloat(cylinder.getAttribute('radius') || '0.5'),
        length: parseFloat(cylinder.getAttribute('length') || '1'),
      };
    }

    // Sphere
    const sphere = geometryEl.querySelector('sphere');
    if (sphere) {
      return {
        type: 'sphere',
        radius: parseFloat(sphere.getAttribute('radius') || '0.5'),
      };
    }

    // Mesh
    const mesh = geometryEl.querySelector('mesh');
    if (mesh) {
      const filename = mesh.getAttribute('filename') || mesh.getAttribute('uri');
      const scale = mesh.getAttribute('scale')?.split(' ').map(parseFloat) || [1, 1, 1];
      return {
        type: 'mesh',
        filename,
        scale,
      };
    }

    return null;
  }

  parseMaterial(materialEl) {
    // Material name is available but not currently used
    // const name = materialEl.getAttribute('name');
    const color = materialEl.querySelector('color');
    
    if (color) {
      const rgba = color.getAttribute('rgba')?.split(' ').map(parseFloat) || [0.8, 0.8, 0.8, 1];
      return {
        type: 'color',
        color: new THREE.Color(rgba[0], rgba[1], rgba[2]),
        opacity: rgba[3],
      };
    }

    const texture = materialEl.querySelector('texture');
    if (texture) {
      return {
        type: 'texture',
        filename: texture.getAttribute('filename'),
      };
    }

    return {
      type: 'color',
      color: new THREE.Color(0.8, 0.8, 0.8),
      opacity: 1,
    };
  }

  createMesh(geometry, material) {
    let threeGeometry;
    let threeMaterial;

    // Create geometry
    switch (geometry.type) {
      case 'box':
        threeGeometry = new THREE.BoxGeometry(...geometry.size);
        break;
      case 'cylinder':
        threeGeometry = new THREE.CylinderGeometry(
          geometry.radius,
          geometry.radius,
          geometry.length,
          32
        );
        break;
      case 'sphere':
        threeGeometry = new THREE.SphereGeometry(geometry.radius, 32, 32);
        break;
          case 'mesh':
        // For mesh files, we'll load them asynchronously in LinkVisual
        // Don't create a placeholder - return null and let LinkVisual handle it
        // This will be handled by the async mesh loading in LinkVisual
        threeGeometry = null;
        break;
      default:
        threeGeometry = new THREE.BoxGeometry(0.1, 0.1, 0.1);
    }

    // If geometry is null (for mesh files), return null
    if (!threeGeometry) {
      return null;
    }

    // Create material
    if (material && material.type === 'color') {
      threeMaterial = new THREE.MeshStandardMaterial({
        color: material.color,
        opacity: material.opacity,
        transparent: material.opacity < 1,
      });
    } else {
      threeMaterial = new THREE.MeshStandardMaterial({ color: 0x888888 });
    }
        
    return new THREE.Mesh(threeGeometry, threeMaterial);
  }

  /**
   * Load a mesh file asynchronously
   * @param {string} filename - ROS package:// URI or relative path
   * @param {Array<number>} scale - Scale factors [x, y, z]
   * @returns {Promise<THREE.Object3D>} - Loaded mesh object
   */
  async loadMeshFile(filename, scale = [1, 1, 1]) {
    // Convert package:// URI to API endpoint
    let url = filename;
    if (filename.startsWith('package://')) {
      // package://package_name/path/to/file.dae -> /api/mesh/package_name/path/to/file.dae
      url = filename.replace('package://', '/api/mesh/');
    } else if (!filename.startsWith('http') && !filename.startsWith('/')) {
      // Relative path
      url = `/api/mesh/${filename}`;
    }

    // Add base URL if needed
    const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';
    if (!url.startsWith('http')) {
      url = `${API_BASE_URL}${url}`;
    }

    // Determine loader based on file extension
    const ext = filename.split('.').pop().toLowerCase();
    let loader;
    
    switch (ext) {
      case 'dae':
        loader = new ColladaLoader();
        break;
      case 'stl':
        loader = new STLLoader();
        break;
      case 'obj':
        loader = new OBJLoader();
        break;
      case 'gltf':
      case 'glb':
        loader = new GLTFLoader();
        break;
          case 'ply':
        loader = new PLYLoader();
        break;
      default:
        console.warn(`Unsupported mesh file format: ${ext}, using placeholder for ${filename}`);
        // Return a placeholder instead of throwing an error
        const defaultGeometry = new THREE.BoxGeometry(0.1, 0.1, 0.1);
        const defaultMaterial = new THREE.MeshStandardMaterial({ color: 0xff0000, wireframe: true });
        return Promise.resolve(new THREE.Mesh(defaultGeometry, defaultMaterial));
    }

    return new Promise((resolve, reject) => {
      loader.load(
        url,
        (result) => {
          let mesh;
          
          if (ext === 'dae') {
            // ColladaLoader returns a scene
            mesh = result.scene;
            // Apply scale
            mesh.scale.set(...scale);
          } else if (ext === 'stl') {
            // STLLoader returns geometry
            const geometry = result;
            const material = new THREE.MeshStandardMaterial({ color: 0x888888 });
            mesh = new THREE.Mesh(geometry, material);
            mesh.scale.set(...scale);
          } else if (ext === 'obj') {
            // OBJLoader returns a group
            mesh = result;
            mesh.scale.set(...scale);
          } else if (ext === 'gltf' || ext === 'glb') {
            // GLTFLoader returns an object with scene
            mesh = result.scene;
            mesh.scale.set(...scale);
          } else if (ext === 'ply') {
            // PLYLoader returns geometry
            const geometry = result;
            const material = new THREE.MeshStandardMaterial({ 
              color: 0x888888,
              vertexColors: geometry.hasAttribute('color')
            });
            mesh = new THREE.Mesh(geometry, material);
            mesh.scale.set(...scale);
          }
          
          resolve(mesh);
        },
        (progress) => {
          // Loading progress
          if (progress.total > 0) {
            console.log(`Loading mesh ${filename}: ${(progress.loaded / progress.total * 100).toFixed(1)}%`);
          }
        },
        (error) => {
          console.error(`Error loading mesh ${filename}:`, error);
          reject(error);
        }
      );
    });
  }
}

