// Underpass of boulevard Zerktouni (tools/build_underpass.py): its path and
// floor height, so the traffic driving along it goes down and up the ramps.
// The model itself is a landmark; its open parts are cut out of the city
// ground (cutZones, see city.js).

// Several underpasses: the floor of the one the car is in
export class Underpasses {
  constructor(list) {
    this.list = list;
  }

  floorAt(x, z, dx, dz) {
    for (const u of this.list) {
      const f = u.floorAt(x, z, dx, dz);
      if (f !== null) return f;
    }
    return null;
  }
}

export class Underpass {
  // data: the JSON written by tools/build_underpass.py
  constructor(data) {
    this.path = data.path;
    this.floor = data.floor;
    this.half = data.half;
    this.bounds = data.bounds;
    this.traffic = data.traffic !== false;   // false: the traffic stays on the streets above
  }

  // Floor height under (x, z) for a car heading (dx, dz), if it is in the
  // underpass and drives along it (not across, on the street above); else null
  floorAt(x, z, dx, dz) {
    if (!this.traffic) return null;
    const [x0, x1, z0, z1] = this.bounds;
    if (x < x0 || x > x1 || z < z0 || z > z1) return null;
    const P = this.path;
    let best = null;
    for (let i = 0; i + 1 < P.length; i++) {
      const [ax, az] = P[i];
      const [bx, bz] = P[i + 1];
      const ex = bx - ax, ez = bz - az;
      const len2 = ex * ex + ez * ez;
      const t = Math.max(0, Math.min(1, ((x - ax) * ex + (z - az) * ez) / len2));
      const d = Math.hypot(ax + ex * t - x, az + ez * t - z);
      if (!best || d < best.d) best = { d, i, t, ex, ez, len: Math.sqrt(len2) };
    }
    if (best.d > this.half) return null;
    if (Math.abs((dx * best.ex + dz * best.ez) / best.len) < 0.85) return null;
    return this.floor[best.i] + (this.floor[best.i + 1] - this.floor[best.i]) * best.t;
  }
}
