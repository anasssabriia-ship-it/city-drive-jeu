import * as THREE from 'three';

// Following a road route (traffic.findPath): police cars and mission cars.
// r: the follower's state { path, pathI, pathT }; car: a Car; to: where to go.
// The route is recomputed every `every` seconds (the destination may move).
// Returns the point to drive at { x, z }, the turn coming up (bend, rad) and
// the distance left (m), or null without a route.
export function routeAim(r, car, traffic, to, dt, every = 2) {
  r.pathT = (r.pathT ?? 0) - dt;
  if (!r.path || r.pathT <= 0) {
    r.pathT = every;
    // Start at the junction ahead on the car's road (the nearest one may be
    // behind it, or on another street behind a building)
    let start = -1;
    const road = traffic.locate(car.position.x, car.position.z, 2);
    if (road) {
      const f = car.forward;
      let best = -Infinity;
      for (const n of [road.edge.a, road.edge.b]) {
        const N = traffic.nodes[n];
        const ahead = (N.x - car.position.x) * f.x + (N.z - car.position.z) * f.z;
        if (ahead > best) { best = ahead; start = n; }
      }
    }
    r.path = traffic.findPath(car.position, to, 6000, start);
    r.pathI = 0;
    if (r.path) {
      // Start from the route point closest to the car (the nearest junction
      // may be behind it)
      let bestD = Infinity;
      for (let i = 0; i < r.path.length / 2; i++) {
        const d = Math.hypot(r.path[i * 2] - car.position.x, r.path[i * 2 + 1] - car.position.z);
        if (d < bestD) { bestD = d; r.pathI = i; }
      }
    }
  }
  if (!r.path) return null;
  const P = r.path;
  const n = P.length / 2;
  const distTo = (i) => Math.hypot(P[i * 2] - car.position.x, P[i * 2 + 1] - car.position.z);
  while (r.pathI < n - 1 && distTo(r.pathI + 1) < distTo(r.pathI)) r.pathI++;
  // Point a bit ahead along the route (farther when fast)
  const ahead = (L) => {
    let i = r.pathI;
    while (i < n - 1 && distTo(i) < L) i++;
    return i;
  };
  const a = ahead(THREE.MathUtils.clamp(6 + Math.abs(car.speed) * 0.6, 8, 20));
  const far = ahead(25 + Math.abs(car.speed));
  const farYaw = Math.atan2(P[far * 2] - car.position.x, P[far * 2 + 1] - car.position.z);
  let left = distTo(r.pathI);
  for (let i = r.pathI; i < n - 1; i++) left += Math.hypot(P[i * 2 + 2] - P[i * 2], P[i * 2 + 3] - P[i * 2 + 1]);
  return {
    x: P[a * 2],
    z: P[a * 2 + 1],
    bend: Math.abs(Math.atan2(Math.sin(farYaw - car.yaw), Math.cos(farYaw - car.yaw))),
    left,
  };
}
