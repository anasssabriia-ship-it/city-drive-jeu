// The ground let down along a line (the corniche by Anfa Place: a dip of a couple of metres,
// tools/touche_claude/anfa_place_enterre/route_pente.py): metres down at (x, z), 0 away from it.
// { line: [[x, z], ...], length, dip, ramp (m to full depth from both ends), full (m either side
// at full depth), fade (m on to none) }
export function makeGroundWarp(def) {
  const pts = def.line;
  const segs = [];
  let u0 = 0;
  for (let i = 0; i + 1 < pts.length; i++) {
    const [ax, az] = pts[i]; const [bx, bz] = pts[i + 1];
    const len = Math.hypot(bx - ax, bz - az);
    segs.push({ ax, az, dx: (bx - ax) / len, dz: (bz - az) / len, len, u0 });
    u0 += len;
  }
  const L = u0;
  const reach = def.full + def.fade;
  let x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity;
  for (const [x, z] of pts) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); }
  const box = [x0 - reach, x1 + reach, z0 - reach, z1 + reach];
  const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const at = (x, z) => {
    if (x < box[0] || x > box[1] || z < box[2] || z > box[3]) return 0;
    let best = Infinity, u = 0;
    for (const s of segs) {
      const t = Math.min(s.len, Math.max(0, (x - s.ax) * s.dx + (z - s.az) * s.dz));
      const d = Math.hypot(s.ax + s.dx * t - x, s.az + s.dz * t - z);
      if (d < best) { best = d; u = s.u0 + t; }
    }
    if (best >= reach) return 0;
    return def.dip * smooth(0, def.ramp, u) * smooth(0, def.ramp, L - u) * (1 - smooth(def.full, reach, best));
  };
  at.box = box;
  return at;
}

// The warp in force (main.js sets it before the city loads; city.js, traffic.js, railings.js read it)
let current = null;
export function setGroundWarp(fn) { current = fn; }
export function getGroundWarp() { return current; }
