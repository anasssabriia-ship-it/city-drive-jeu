import * as THREE from 'three';
import { MeshBVH } from 'three-mesh-bvh';

const ray = new THREE.Ray();
const push = new THREE.Vector3();
const closest = {};

// Collision against arbitrary world geometry (triangle soup in world space),
// accelerated with a BVH.
export class WorldCollider {
  constructor(geometry, bvh = null) {
    this.bvh = bvh ?? new MeshBVH(geometry);
    // Include the actual geometry, including props overhanging a tile's edge.
    this.bounds = this.bvh.getBoundingBox(new THREE.Box3());
  }

  static fromSerialized(geometry, serialized) {
    return new WorldCollider(geometry, MeshBVH.deserialize(serialized, geometry));
  }

  // Height of the highest floor under (x, z) that is at most `stepUp` above y.
  groundHeight(x, y, z, stepUp) {
    ray.origin.set(x, y + stepUp, z);
    ray.direction.set(0, -1, 0);
    const hit = this.bvh.raycastFirst(ray, THREE.DoubleSide);
    return hit ? hit.point.y : -Infinity;
  }

  // Distance to the first surface along a ray, or null if none within `far`.
  raycast(origin, direction, far = Infinity) {
    ray.origin.copy(origin);
    ray.direction.copy(direction).normalize();
    const hit = this.bvh.raycastFirst(ray, THREE.DoubleSide, 0, far);
    return hit && hit.distance <= far ? hit.distance : null;
  }

  // Pushes a sphere horizontally out of the geometry. Mutates `center`.
  // Returns true if it touched something.
  pushSphere(center, radius) {
    let touched = false;
    for (let i = 0; i < 3; i++) {
      const res = this.bvh.closestPointToPoint(center, closest, 0, radius);
      if (!res || res.distance >= radius) break;
      push.subVectors(center, res.point);
      const vertical = Math.abs(push.y);
      push.setY(0);
      const len = push.length();
      // Surface mostly above or below (floor, slope, ceiling): not a wall
      if (len < 1e-4 || vertical > 1.5 * len) break;
      center.addScaledVector(push.divideScalar(len), radius - res.distance + 1e-3);
      touched = true;
    }
    return touched;
  }
}

// Several colliders (city tiles, landmarks) queried as one. Each part has
// { collider, minX, maxX, minZ, maxZ } bounds in world space.
export class CompositeCollider {
  constructor() {
    this.parts = new Set();
  }

  add(part) {
    this.parts.add(part);
  }

  remove(part) {
    this.parts.delete(part);
  }

  *near(x, z, margin) {
    for (const p of this.parts) {
      if (x >= p.minX - margin && x <= p.maxX + margin && z >= p.minZ - margin && z <= p.maxZ + margin) yield p;
    }
  }

  // Whether some loaded part (other than a landmark) covers (x, z).
  covers(x, z) {
    for (const p of this.near(x, z, 0)) if (!p.landmark) return true;
    return false;
  }

  // isPending(x, z): optional, true where ground exists but isn't loaded yet;
  // the ground is then held at the current height instead of falling.
  groundHeight(x, y, z, stepUp) {
    let best = -Infinity;
    for (const p of this.near(x, z, 0)) best = Math.max(best, p.collider.groundHeight(x, y, z, stepUp));
    if (best === -Infinity && this.isPending?.(x, z)) return y;
    return best;
  }

  raycast(origin, direction, far) {
    let best = null;
    // Ray parameters and world distances coincide for the unit directions used
    // by the game. Keep the broad phase correct for other direction lengths too.
    const length = direction.length();
    let limit = far ?? Infinity;
    for (const p of this.parts) {
      const b = p.collider.bounds;
      if (b && !intersectsXZ(origin, direction, limit / length, b)) continue;
      const d = p.collider.raycast(origin, direction, limit);
      if (d !== null && (best === null || d < best)) {
        best = d;
        limit = d;
      }
    }
    return best;
  }

  pushSphere(center, radius) {
    let touched = false;
    for (const p of this.near(center.x, center.z, radius)) {
      if (p.collider.pushSphere(center, radius)) touched = true;
    }
    return touched;
  }
}

// Slab test without temporary vectors or divisions for parallel rays. Bounds
// come from the BVH, not the streaming rectangle (some buildings cross it).
function intersectsXZ(origin, direction, far, b) {
  let near = 0;
  if (direction.x === 0) {
    if (origin.x < b.min.x || origin.x > b.max.x) return false;
  } else {
    let a = (b.min.x - origin.x) / direction.x;
    let c = (b.max.x - origin.x) / direction.x;
    if (a > c) { const tmp = a; a = c; c = tmp; }
    near = Math.max(near, a);
    far = Math.min(far, c);
    if (near > far) return false;
  }
  if (direction.z === 0) return origin.z >= b.min.z && origin.z <= b.max.z;
  let a = (b.min.z - origin.z) / direction.z;
  let c = (b.max.z - origin.z) / direction.z;
  if (a > c) { const tmp = a; a = c; c = tmp; }
  return Math.max(near, a) <= Math.min(far, c);
}
