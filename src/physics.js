// Simple 2D (XZ plane) collision helpers.
// Rotation convention (same as three.js rotation.y): a local point (x, z)
// maps to world (x*cos + z*sin, -x*sin + z*cos). Local +z is "forward".

// Pushes circle (p, r) out of box b = {minX, maxX, minZ, maxZ}. Mutates p.
export function resolveCircleAABB(p, r, b) {
  const cx = Math.max(b.minX, Math.min(p.x, b.maxX));
  const cz = Math.max(b.minZ, Math.min(p.z, b.maxZ));
  const dx = p.x - cx;
  const dz = p.z - cz;
  const d2 = dx * dx + dz * dz;
  if (d2 >= r * r) return false;

  if (d2 > 1e-10) {
    const d = Math.sqrt(d2);
    const k = (r - d) / d;
    p.x += dx * k;
    p.z += dz * k;
    return true;
  }

  // Center inside the box: exit through the closest side.
  const exits = [
    [p.x - b.minX + r, -1, 0],
    [b.maxX - p.x + r, 1, 0],
    [p.z - b.minZ + r, 0, -1],
    [b.maxZ - p.z + r, 0, 1],
  ].sort((a, c) => a[0] - c[0]);
  const [depth, nx, nz] = exits[0];
  p.x += nx * depth;
  p.z += nz * depth;
  return true;
}

// Pushes circle out of an oriented box centered at c, rotated by yaw,
// with half extents hw (local x) and hl (local z). Mutates p.
export function resolveCircleOBB(p, r, c, yaw, hw, hl) {
  const cos = Math.cos(yaw);
  const sin = Math.sin(yaw);
  const wx = p.x - c.x;
  const wz = p.z - c.z;
  const local = { x: wx * cos - wz * sin, z: wx * sin + wz * cos };
  if (!resolveCircleAABB(local, r, { minX: -hw, maxX: hw, minZ: -hl, maxZ: hl })) return false;
  p.x = c.x + local.x * cos + local.z * sin;
  p.z = c.z - local.x * sin + local.z * cos;
  return true;
}

export function dampAngle(current, target, lambda, dt) {
  let diff = target - current;
  diff = Math.atan2(Math.sin(diff), Math.cos(diff));
  return current + diff * (1 - Math.exp(-lambda * dt));
}

export function damp(current, target, lambda, dt) {
  return current + (target - current) * (1 - Math.exp(-lambda * dt));
}
