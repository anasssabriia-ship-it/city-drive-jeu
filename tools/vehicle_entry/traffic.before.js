import * as THREE from 'three';
import { loadCarModel } from './carGltf.js';
import { nearDetail } from './lodSelection.js';
import { retainTrafficFinish, farTrafficMaterial } from './trafficFinish.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { trafficLightState } from './props.js';
import { PolygonIndex } from './polygonIndex.js';
import { getGroundWarp } from './groundWarp.js';

// Road traffic, after REDRIVER2's civilian AI (civ_ai.c, MIT, OpenDriver2):
// cars appear around the player on the road network (tools/build_roads.py),
// drive in the right-hand lane, choose a road at each junction, slow down
// for turns, keep their distance to the car ahead (Intelligent Driver
// Model), take turns at junctions, stop at red lights and brake for the
// player. They are kinematic: moved along the lanes, pushed by collisions.

// Debug: ?off=parked in the page address
const OFF = new URLSearchParams(globalThis.location?.search ?? '').get('off')?.split(',') ?? [];
const COUNT = 35;
const PARKED = 14;          // parked cars along the curbs around the player
const PARK_MIN = 30;
const PARK_MAX = 180;
const SPAWN_MIN = 120;
const SPAWN_MAX = 300;
const DESPAWN = 380;
const CELL = 100;
const SPEED_MAJOR = 50 / 3.6;
const SPEED_MINOR = 32 / 3.6;
const ACCEL = 2.2;          // m/s², IDM maximum acceleration
const COMFORT_BRAKE = 3.5;  // m/s²
const GAP = 3.5;            // m, minimum gap
const HEADWAY = 1.3;        // s
const CAR_LENGTH = 4.6;
const JUNCTION = 9;         // m: a junction is "occupied" by cars this close to its node
const LIGHT_RADIUS = 28;    // m: traffic lights this close to a node control it
const STOP_LINE = 11;       // m before the node at a red light
const HP = 60;              // traffic cars are frailer than the player's
const PAINT = ['#f2f2f2', '#141414', '#9aa3ab', '#7a1f24', '#1d3a6e', '#c9c2b4', '#2f4f3a', '#d8a31c', '#4a4f55', '#b9271f'];

export class Traffic {
  constructor(scene, city, envMap) {
    this.scene = scene;
    this.city = city;
    this.envMap = envMap;
    this.cars = [];
    this.random = mulberry32(99);
    this.junctions = new Map(); // node -> car holding it
    this.time = 0;
  }

  // closed: polygons [[x, z], ...] whose roads are not driven (grounds of a
  // landmark built over them, e.g. the hospital's driveways)
  async load(roadsUrl, modelUrls, closed = []) {
    const data = await (await fetch(roadsUrl)).json();
    const closedZones = new PolygonIndex(closed);
    this.nodes = data.nodes.map(([x, z]) => ({ x: x / 10, z: z / 10, edges: [], light: null }));
    this.edges = data.edges.map(([a, b, w, major, oneway, ...flat], id) => {
      const pts = new Float32Array(flat.length);
      for (let i = 0; i < flat.length; i++) pts[i] = flat[i] / 10;
      const cum = new Float32Array(pts.length / 2);
      for (let i = 1; i < cum.length; i++) cum[i] = cum[i - 1] + Math.hypot(pts[i * 2] - pts[i * 2 - 2], pts[i * 2 + 1] - pts[i * 2 - 1]);
      let width = w / 10;
      for (let i = 0; i < pts.length && width; i += 2) if (closedZones.contains(pts[i], pts[i + 1])) width = 0;
      const e = { id, a, b, width, major: !!major, oneway, pts, cum, length: cum[cum.length - 1] };
      this.nodes[a].edges.push(e);
      if (b !== a) this.nodes[b].edges.push(e);
      return e;
    }).filter((e) => e.length > 1);
    // Spatial index of edges
    this.grid = new Map();
    for (const e of this.edges) {
      const seen = new Set();
      for (let i = 0; i < e.pts.length; i += 2) {
        const key = cellKey(e.pts[i], e.pts[i + 1]);
        if (seen.has(key)) continue;
        seen.add(key);
        if (!this.grid.has(key)) this.grid.set(key, []);
        this.grid.get(key).push(e);
      }
    }
    // Car models (shared geometry), in families: a car takes a family at
    // random, then a model in it. A family is a model URL (recolored per
    // car) or { urls, keepColors } (a pack, cars keep their own paint).
    this.families = await Promise.all(modelUrls.map(async (f) => {
      const { urls, keepColors } = typeof f === 'string' ? { urls: [f], keepColors: false } : f;
      const models = await Promise.all(urls.map((url) => loadCarModel(url, this.envMap)));
      return models.map((m) => ({ ...simplifyModel(m), keepColors: !!keepColors }));
    }));
    return this;
  }

  // Un exemplaire de chaque matériau de chaque modèle (peinture comprise, comme makeVisual), pour compiler
  // leurs shaders et envoyer leurs textures pendant le chargement (2026-11-06 : la première voiture de
  // chaque modèle bloquait le jeu jusqu'à 0,95 s en arrivant)
  warmGroup() {
    const group = new THREE.Group();
    for (const family of this.families) for (const model of family) {
      const paint = model.paint.clone();
      if (paint.map && (paint.map.image?.width ?? 0) <= 32) paint.map = null;
      const add = (m) => { const o = new THREE.Mesh(m.geometry, m.paint && !model.keepColors ? paint : m.material); o.castShadow = true; group.add(o); };
      for (const m of model.bodyMeshes) add(m);
      for (const w of model.wheelMeshes) for (const m of w.meshes) add(m);
      for (const m of model.farMeshes) add(m);
    }
    return group;
  }

  // --- Spawning ---------------------------------------------------------------------------
  // look: optional { model, color, decorate(group, model) } (police patrols);
  // returns the new car, or null
  spawn(center, look = null) {
    for (let attempt = 0; attempt < 6; attempt++) {
      const angle = this.random() * Math.PI * 2;
      const dist = SPAWN_MIN + this.random() * (SPAWN_MAX - SPAWN_MIN);
      const list = this.grid.get(cellKey(center.x + Math.cos(angle) * dist, center.z + Math.sin(angle) * dist));
      if (!list?.length) continue;
      const e = list[Math.floor(this.random() * list.length)];
      if (e.length < 10 || e.width < 4) continue;
      const dirs = [1, -1].filter((d) => allowed(e, d));
      if (!dirs.length) continue;
      const dir = dirs[Math.floor(this.random() * dirs.length)];
      const s = 3 + this.random() * (e.length - 6);
      const car = { edge: e, dir, s, speed: e.major ? SPEED_MAJOR * 0.7 : SPEED_MINOR * 0.7, pos: new THREE.Vector3(), yaw: 0, hit: 0, next: null };
      this.place(car);
      const d = Math.hypot(car.pos.x - center.x, car.pos.z - center.z);
      if (d < SPAWN_MIN * 0.8 || this.cars.some((c) => c.pos.distanceTo(car.pos) < 18)) continue;
      car.next = this.chooseNext(car);
      car.cop = !!look;
      this.makeVisual(car, look);
      this.cars.push(car);
      return car;
    }
    return null;
  }

  makeVisual(car, look = null) {
    const family = this.families[Math.floor(this.random() * this.families.length)];
    const model = look?.model ?? family[Math.floor(this.random() * family.length)];
    const color = new THREE.Color(look?.color ?? PAINT[Math.floor(this.random() * PAINT.length)]);
    const group = new THREE.Group();
    const paint = model.paint.clone();
    // A tiny texture is a flat paint color (CLS): replaced by the new color.
    // A full atlas (Aventador: white body) is tinted.
    if (paint.map && (paint.map.image?.width ?? 0) <= 32) paint.map = null;
    paint.color = color;
    const mesh = (m) => {
      const o = new THREE.Mesh(m.geometry, m.paint && !model.keepColors ? paint : m.material);
      o.castShadow = true;
      return o;
    };
    for (const m of model.bodyMeshes) group.add(mesh(m));
    car.spinners = [];
    for (const w of model.wheelMeshes) {
      const pivot = new THREE.Group();
      pivot.position.copy(w.center);
      const spin = new THREE.Group();
      for (const m of w.meshes) spin.add(mesh(m));
      pivot.add(spin);
      group.add(pivot);
      car.spinners.push(spin);
    }
    // (near: the full model; far: three pieces, see farModel)
    const near = new THREE.Group();
    near.add(...group.children);
    const far = new THREE.Group();
    for (const m of model.farMeshes) far.add(mesh(m));
    far.visible = false;
    group.add(near, far);
    car.near = near;
    car.far = far;
    look?.decorate?.(group, model);
    car.visual = group;
    car.model = model;
    car.paintMaterial = model.keepColors ? null : paint;
    car.hp = HP;
    car.halfWidth = model.halfWidth;
    car.halfLength = model.halfLength;
    car.wheelRadius = model.wheelRadius;
    car.spin = 0;
    group.position.copy(car.pos);
    group.rotation.y = car.yaw;
    this.scene.add(group);
  }

  removeCar(car) {
    this.scene.remove(car.visual);
    for (const [node, holder] of this.junctions) if (holder.car === car) this.junctions.delete(node);
  }

  // --- Road geometry -----------------------------------------------------------------------
  // Position on the car's lane at its distance s along the edge, and heading
  place(car) {
    const { edge: e, dir } = car;
    const along = dir > 0 ? car.s : e.length - car.s;
    const [x, z, tx, tz] = pointAt(e, along);
    const fx = tx * dir;
    const fz = tz * dir;
    const lane = laneOffset(e);
    // Right of the direction of travel: (-fz, fx)
    const px = x - fz * lane;
    const pz = z + fx * lane;
    // Down in the underpass when driving along it
    const floor = this.underpass?.floorAt(px, pz, fx, fz);
    // (and down with the ground where it was let down: the corniche by Anfa Place)
    const warp = getGroundWarp()?.(px, pz) ?? 0;
    car.pos.set(px, (floor ?? 0) - warp + (e.major ? 0.048 : 0.042), pz);
    car.yaw = Math.atan2(fx, fz);
  }

  // A lane offset of its own for the edge whose ends are near these points
  // (cars kept clear of an underpass in the middle of the road)
  setLaneOffset([[ax, az], [bx, bz]], offset) {
    const near = (x, z, px, pz) => Math.hypot(x - px, z - pz) < 2;
    for (const e of this.edges) {
      const n = e.pts.length;
      const [x0, z0, x1, z1] = [e.pts[0], e.pts[1], e.pts[n - 2], e.pts[n - 1]];
      if ((near(x0, z0, ax, az) && near(x1, z1, bx, bz)) || (near(x0, z0, bx, bz) && near(x1, z1, ax, az))) e.lane = offset;
    }
  }

  endNode(car) {
    return car.dir > 0 ? car.edge.b : car.edge.a;
  }

  // Next edge at the end of the current one: straight on preferred, no U-turn
  // unless it's a dead end
  chooseNext(car) {
    const node = this.endNode(car);
    const inDir = travelDir(car.edge, car.dir, true);
    const options = [];
    for (const e of this.nodes[node].edges) {
      for (const d of [1, -1]) {
        if ((d > 0 ? e.a : e.b) !== node || !allowed(e, d)) continue;
        if (e === car.edge && d === -car.dir) continue;
        if (e.width < 3.5) continue;
        const outDir = travelDir(e, d, false);
        const turn = Math.acos(THREE.MathUtils.clamp(inDir[0] * outDir[0] + inDir[1] * outDir[1], -1, 1));
        const weight = (turn < 0.5 ? 4 : turn < 2 ? 1.5 : 0.2) * (e.major ? 1.5 : 1);
        options.push({ edge: e, dir: d, turn, weight });
      }
    }
    if (!options.length) {
      return allowed(car.edge, -car.dir) ? { edge: car.edge, dir: -car.dir, turn: Math.PI, weight: 1 } : null;
    }
    let r = this.random() * options.reduce((s, o) => s + o.weight, 0);
    for (const o of options) if ((r -= o.weight) <= 0) return o;
    return options[options.length - 1];
  }

  // Does a traffic light control this junction? (tiles around the traffic are
  // always loaded: they stream within 900 m of the player)
  nodeLight(nodeId) {
    const n = this.nodes[nodeId];
    n.light ??= (this.city.trafficLightsNear?.(n.x, n.z, LIGHT_RADIUS) ?? []).length > 0;
    return n.light;
  }

  // --- Simulation ----------------------------------------------------------------------------
  // others: extra obstacles [{ pos, yaw, speed }] (player, player's car)
  update(dt, center, others) {
    this.time += dt;
    this.focus = center;
    this.cars = this.cars.filter((c) => {
      const d = Math.hypot(c.pos.x - center.x, c.pos.z - center.z);
      // Stuck for long (blocked by a parked car...): removed when not too close
      const keep = c.keep || (d < DESPAWN && c.edge && !(c.waiting > 40 && d > 70));
      if (!keep) this.removeCar(c);
      return keep;
    });
    const moving = this.cars.filter((c) => !c.parked).length;
    for (let k = 0; k < 2 && moving + k < COUNT; k++) this.spawn(center);
    const parked = this.cars.length - moving;
    if (parked < PARKED && !OFF.includes('parked')) this.spawnParked(center);

    const obstacles = [...this.cars, ...others];
    for (const car of this.cars) {
      this.drive(car, dt, obstacles);
      this.showCar(car);
    }
  }

  // A car parked along the curb (right side of a wide enough road), between
  // PARK_MIN and PARK_MAX from center; it never moves unless stolen
  spawnParked(center) {
    for (let attempt = 0; attempt < 6; attempt++) {
      const angle = this.random() * Math.PI * 2;
      const dist = PARK_MIN + this.random() * (PARK_MAX - PARK_MIN);
      const list = this.grid.get(cellKey(center.x + Math.cos(angle) * dist, center.z + Math.sin(angle) * dist));
      if (!list?.length) continue;
      const e = list[Math.floor(this.random() * list.length)];
      // the curb lane must be clear of the driving lane
      const curb = e.width / 2 - 1.1;
      if (e.length < 25 || curb < laneOffset(e) + 2.6) continue;
      const dir = this.random() < 0.5 ? 1 : -1;
      const s = 10 + this.random() * (e.length - 20);
      const along = dir > 0 ? s : e.length - s;
      const [x, z, tx, tz] = pointAt(e, along);
      const fx = tx * dir, fz = tz * dir;
      const car = { edge: e, dir, s, speed: 0, pos: new THREE.Vector3(x - fz * curb, e.major ? 0.048 : 0.042, z + fx * curb), yaw: Math.atan2(fx, fz), hit: 0, next: null, parked: true };
      if (this.cars.some((c) => c.pos.distanceTo(car.pos) < 7)) continue;
      this.makeVisual(car);
      this.cars.push(car);
      return car;
    }
    return null;
  }

  drive(car, dt, obstacles) {
    if (car.parked) return;
    const e = car.edge;
    if (car.hit > 0) {
      // Knocked: stand still for a while
      car.hit -= dt;
      car.speed = Math.max(0, car.speed - 8 * dt);
    } else {
      const v0 = e.major ? SPEED_MAJOR : SPEED_MINOR;
      const remaining = e.length - car.s;
      // Speed limit before the junction for the coming turn
      let limit = v0;
      if (car.next) {
        const turnSpeed = Math.max(3.5, v0 * (1 - 0.65 * (car.next.turn / Math.PI)));
        limit = Math.min(limit, Math.sqrt(turnSpeed * turnSpeed + 2 * COMFORT_BRAKE * Math.max(0, remaining - 4)));
      }
      // Leader: closest obstacle ahead in this lane
      let gap = Infinity;
      let leaderSpeed = 0;
      const fx = Math.sin(car.yaw);
      const fz = Math.cos(car.yaw);
      for (const o of obstacles) {
        if (o === car) continue;
        const dx = o.pos.x - car.pos.x;
        const dz = o.pos.z - car.pos.z;
        const along = dx * fx + dz * fz;
        if (along <= 0 || along > 60) continue;
        const lat = Math.abs(-dx * fz + dz * fx);
        if (lat > 2.0 + (o.radius ?? 0)) continue;
        const g = along - CAR_LENGTH;
        if (g < gap) {
          gap = g;
          leaderSpeed = (o.speed ?? 0) * Math.max(0, Math.cos((o.yaw ?? car.yaw) - car.yaw));
        }
      }
      // Red light: stop line. Then the junction: wait until it's free, take it
      const node = this.endNode(car);
      const nodeDist = remaining;
      if (nodeDist < 30) {
        const holder = this.junctions.get(node);
        const mine = holder?.car === car;
        let red = false;
        if (!mine && this.nodeLight(node)) {
          const group = Math.abs(Math.cos(car.yaw)) > 0.707 ? 'A' : 'B';
          red = trafficLightState(group, this.time) !== 'green' && nodeDist > STOP_LINE - 2;
        }
        if (red) {
          gap = Math.min(gap, nodeDist - STOP_LINE);
          leaderSpeed = 0;
        } else if (holder && !mine && holder.until > this.time) {
          gap = Math.min(gap, nodeDist - JUNCTION);
          leaderSpeed = 0;
        } else if (!mine && nodeDist < JUNCTION + 5) {
          this.junctions.set(node, { car, until: Infinity });
        }
      }
      // Intelligent Driver Model
      const v = car.speed;
      const desired = GAP + v * HEADWAY + (v * (v - leaderSpeed)) / (2 * Math.sqrt(ACCEL * COMFORT_BRAKE));
      let acc = ACCEL * (1 - (v / Math.max(limit, 0.1)) ** 4);
      if (gap < Infinity) acc -= ACCEL * (Math.max(desired, 0) / Math.max(gap, 0.3)) ** 2;
      car.speed = THREE.MathUtils.clamp(v + Math.max(acc, -9) * dt, 0, v0 * 1.05);
      car.waiting = car.speed < 0.3 ? (car.waiting ?? 0) + dt : 0;
    }

    // Advance along the lane, onto the next edge at the node
    car.s += car.speed * dt;
    while (car.s >= car.edge.length) {
      const node = this.endNode(car);
      car.s -= car.edge.length;
      if (!car.next) {
        if (car.keep) { car.s = car.edge.length; car.speed = 0; break; }
        car.edge = null;
        return;
      }
      car.edge = car.next.edge;
      car.dir = car.next.dir;
      car.next = this.chooseNext(car);
      // Junction left free once the car is through it
      const held = this.junctions.get(node);
      if (held?.car === car) held.until = this.time + 1.2;
    }
    this.place(car);
    // Visual: smooth heading through junction corners, wheels spin
    car.visual.position.lerp(car.pos, Math.min(1, dt * 10));
    let dy = car.yaw - car.visual.rotation.y;
    dy = Math.atan2(Math.sin(dy), Math.cos(dy));
    car.visual.rotation.y += dy * Math.min(1, dt * 8);
    car.spin += (car.speed * dt) / car.wheelRadius;
    for (const s of car.spinners) s.rotation.x = car.spin;
  }

  // Shadows only near the camera (the shadow map covers +-70 m); the full
  // model (a draw call per material and wheel) only within FAR_CAR
  showCar(car) {
    const d2 = car.visual.position.distanceToSquared(this.focus ?? car.pos);
    const shadows = d2 < 70 * 70;
    if (car.shadows !== shadows) {
      car.shadows = shadows;
      car.visual.traverse((o) => { if (o.isMesh) o.castShadow = shadows; });
    }
    const close = nearDetail(Math.sqrt(d2), car.closeShown, FAR_CAR);
    if (car.closeShown !== close) {
      car.closeShown = close;
      car.near.visible = close;
      car.far.visible = !close;
    }
  }

  // --- Collisions with the player's car (and the player on foot) ---------------------
  // Pushes the player's car out of traffic cars; the hit car stops.
  // Returns the hit traffic cars with the closing speed: [{ car, impact }]
  collideCar(playerCar) {
    const hits = [];
    for (const c of this.cars) {
      const d = c.visual.position.distanceTo(playerCar.position);
      if (d > 8) continue;
      const push = obbOverlap(playerCar.position, playerCar.yaw, playerCar.halfWidth, playerCar.halfLength,
        c.visual.position, c.visual.rotation.y, c.halfWidth, c.halfLength);
      if (!push) continue;
      const impact = playerCar.hitObstacle(push.nx, push.nz, push.depth, c.speed * Math.sin(c.yaw), c.speed * Math.cos(c.yaw));
      c.hit = 3;
      c.speed = 0;
      hits.push({ car: c, impact });
    }
    return hits;
  }

  // --- Taking cars out of the traffic --------------------------------------------------
  // A model for the physics Car (car.js) built from a traffic car's visual
  // model: same geometry, fresh objects. paint: the car's own paint material.
  physicsModel(model, paint = null) {
    const mesh = (m) => {
      const o = new THREE.Mesh(m.geometry, m.paint && paint ? paint : m.material);
      o.castShadow = true;
      return o;
    };
    const body = new THREE.Group();
    for (const m of model.bodyMeshes) body.add(mesh(m));
    const wheels = new THREE.Group();
    const spinners = [];
    const frontPivots = [];
    for (const w of model.wheelMeshes) {
      const pivot = new THREE.Group();
      pivot.position.copy(w.center);
      const spin = new THREE.Group();
      for (const m of w.meshes) spin.add(mesh(m));
      pivot.add(spin);
      wheels.add(pivot);
      spinners.push(spin);
      if (w.center.z > 0) frontPivots.push(pivot);
    }
    const height = modelHeight(model);
    return {
      body, wheels, spinners, frontPivots, tailMaterial: null, lights: { brake: [], reverse: [] },
      wheelRadius: model.wheelRadius, wheelBase: model.wheelBase,
      halfWidth: model.halfWidth, halfLength: model.halfLength, height,
    };
  }

  // Removes a car from the traffic; returns what's needed to put a physics
  // car in its place: { model, position, yaw, speed }
  detach(c) {
    this.cars = this.cars.filter((x) => x !== c);
    this.removeCar(c);
    return {
      model: this.physicsModel(c.model, c.paintMaterial),
      position: c.visual.position.clone(),
      yaw: c.visual.rotation.y,
      speed: c.speed,
    };
  }

  // Removes the traffic cars around (x, z) (making room for a roadblock)
  clearAround(x, z, r) {
    for (const c of [...this.cars]) {
      if (!c.keep && Math.hypot(c.visual.position.x - x, c.visual.position.z - z) < r) {
        this.cars.splice(this.cars.indexOf(c), 1);
        this.removeCar(c);
      }
    }
  }

  // Random model (police cars use the first family, the CLS)
  randomModel(family = null) {
    const f = family ?? this.families[Math.floor(this.random() * this.families.length)];
    return f[Math.floor(this.random() * f.length)];
  }

  // Mission car: a traffic car at a road point that never despawns
  spawnAt(point) {
    const car = { edge: point.edge, dir: point.dir, s: point.s, speed: 0, pos: new THREE.Vector3(), yaw: 0, hit: 0, next: null, keep: true };
    this.place(car);
    car.next = this.chooseNext(car);
    this.makeVisual(car);
    this.cars.push(car);
    return car;
  }

  // --- Road queries -----------------------------------------------------------------------
  // Random point on a lane between min and max meters from `from`:
  // { x, z, yaw, edge, dir, s } or null
  randomRoadPoint(from, min, max, random = Math.random) {
    for (let attempt = 0; attempt < 60; attempt++) {
      const angle = random() * Math.PI * 2;
      const dist = min + random() * (max - min);
      const list = this.grid.get(cellKey(from.x + Math.cos(angle) * dist, from.z + Math.sin(angle) * dist));
      if (!list?.length) continue;
      const e = list[Math.floor(random() * list.length)];
      if (e.length < 12 || e.width < 4) continue;
      const dirs = [1, -1].filter((d) => allowed(e, d));
      const dir = dirs[Math.floor(random() * dirs.length)];
      const car = { edge: e, dir, s: 4 + random() * (e.length - 8), pos: new THREE.Vector3(), yaw: 0 };
      this.place(car);
      const d = Math.hypot(car.pos.x - from.x, car.pos.z - from.z);
      if (d < min || d > max) continue;
      return { x: car.pos.x, z: car.pos.z, yaw: car.yaw, edge: e, dir, s: car.s };
    }
    return null;
  }

  // Road under (x, z): { edge, along (m from edge.a), side (m, + = left of
  // a -> b), tx, tz (unit direction a -> b), dist (m from the center line) },
  // or null if no road is within its half width (+ margin)
  locate(x, z, margin = 0.5) {
    let best = null;
    for (const e of this.grid.get(cellKey(x, z)) ?? []) {
      const P = e.pts;
      for (let i = 0; i + 3 < P.length; i += 2) {
        const ax = P[i];
        const az = P[i + 1];
        const dx = P[i + 2] - ax;
        const dz = P[i + 3] - az;
        const len2 = dx * dx + dz * dz;
        if (len2 < 1e-6) continue;
        const t = THREE.MathUtils.clamp(((x - ax) * dx + (z - az) * dz) / len2, 0, 1);
        const px = ax + dx * t;
        const pz = az + dz * t;
        const d = Math.hypot(x - px, z - pz);
        if (d > e.width / 2 + margin || (best && d >= best.dist)) continue;
        const len = Math.sqrt(len2);
        best = {
          edge: e, along: e.cum[i / 2] + t * len, tx: dx / len, tz: dz / len, dist: d,
          side: ((x - px) * (dz / len) - (z - pz) * (dx / len)), // (dz, -dx) is the left of a -> b
        };
      }
    }
    return best;
  }

  // Closest node of a drivable road (within 150 m), or -1
  nearestNode(x, z) {
    let best = -1;
    let bestD = 150 * 150;
    for (let dx = -2; dx <= 2; dx++) {
      for (let dz = -2; dz <= 2; dz++) {
        for (const e of this.grid.get(cellKey(x + dx * CELL, z + dz * CELL)) ?? []) {
          if (e.width < 4) continue;
          for (const n of [e.a, e.b]) {
            const d = (this.nodes[n].x - x) ** 2 + (this.nodes[n].z - z) ** 2;
            if (d < bestD) { bestD = d; best = n; }
          }
        }
      }
    }
    return best;
  }

  // Neighbor nodes of a node through drivable roads: [{ node, edge }]
  neighbors(n) {
    return this.nodes[n].edges.filter((e) => e.width >= 4).map((e) => ({ node: e.a === n ? e.b : e.a, edge: e }));
  }

  // Shortest road route (A*, any direction: the police ignore one-way
  // streets) as a polyline [x0, z0, x1, z1, ...], or null. start: node to
  // start from (default: the nearest)
  findPath(from, to, maxNodes = 6000, start = -1) {
    if (start < 0) start = this.nearestNode(from.x, from.z);
    const goal = this.nearestNode(to.x, to.z);
    if (start < 0 || goal < 0) return null;
    const N = this.nodes;
    const h = (n) => Math.hypot(N[n].x - N[goal].x, N[n].z - N[goal].z);
    const g = new Map([[start, 0]]);
    const came = new Map();
    const open = new MinHeap();
    open.push(start, h(start));
    let visited = 0;
    while (open.size) {
      const n = open.pop();
      if (n === goal) break;
      if (++visited > maxNodes) return null;
      for (const { node, edge } of this.neighbors(n)) {
        const cost = g.get(n) + edge.length;
        if (cost < (g.get(node) ?? Infinity)) {
          g.set(node, cost);
          came.set(node, { from: n, edge });
          open.push(node, cost + h(node));
        }
      }
    }
    if (start !== goal && !came.has(goal)) return null;
    const pts = [];
    for (let n = goal; n !== start;) {
      const { from: prev, edge } = came.get(n);
      const seg = [];
      for (let i = 0; i < edge.pts.length; i += 2) seg.push([edge.pts[i], edge.pts[i + 1]]);
      if (edge.a !== prev) seg.reverse(); // drive from prev to n
      for (let i = seg.length - 1; i >= 0; i--) pts.push(seg[i]);
      n = prev;
    }
    pts.push([N[start].x, N[start].z]);
    pts.reverse();
    return pts.flat();
  }

  // Obstacles (oriented boxes) for the player on foot
  boxes() {
    return this.cars.map((c) => ({ position: c.visual.position, yaw: c.visual.rotation.y, halfWidth: c.halfWidth, halfLength: c.halfLength }));
  }
}

// The car models have many small parts (a draw call each): for the traffic,
// the body and each wheel are merged into one mesh per material. Lights
// (hidden or glowing parts) are left out. The paint material, recolored per
// car, is the body material with the most surface named like a paint.
function simplifyModel(model) {
  const byMaterial = (root, base) => {
    const groups = new Map();
    root.updateMatrixWorld(true);
    const inv = new THREE.Matrix4().copy(base.matrixWorld).invert();
    root.traverse((o) => {
      if (!o.isMesh || !o.visible || Array.isArray(o.material) || o.material.blending === THREE.AdditiveBlending) return;
      for (let p = o.parent; p && p !== root; p = p.parent) if (!p.visible) return;
      const g = o.geometry.clone().applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld));
      for (const name of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(name)) g.deleteAttribute(name);
      if (!g.attributes.normal) g.computeVertexNormals();
      if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
      const list = groups.get(o.material) ?? [];
      list.push(g.index ? g.toNonIndexed() : g);
      groups.set(o.material, list);
    });
    return [...groups].map(([material, geos]) => ({ material, geometry: mergeGeometries(geos) }));
  };
  const bodyMeshes = byMaterial(model.body, model.body);
  const paintLike = bodyMeshes.filter((m) => /^skin|carpaint|body/i.test(m.material.name ?? ''));
  const area = (m) => m.geometry.attributes.position.count;
  const paint = (paintLike.length ? paintLike : bodyMeshes.filter((m) => !m.material.transparent))
    .reduce((a, b) => (area(b) > area(a) ? b : a));
  paint.paint = true;
  const wheelMeshes = model.spinners.map((spin) => ({
    center: spin.parent.position.clone(),
    meshes: byMaterial(spin, spin),
  }));
  const farMeshes = farModel(bodyMeshes, wheelMeshes);
  return { ...model, bodyMeshes, wheelMeshes, farMeshes, paint: paint.material };
}

// Far away (beyond FAR_CAR), a car is drawn in three pieces: its paint, its
// glass, and all the rest in one mesh colored per vertex (each part's
// material color, times its texture's average color), wheels standing still
const FAR_CAR = 45;   // m
let farMaterial = null;
function farModel(bodyMeshes, wheelMeshes) {
  farMaterial ??= farTrafficMaterial();
  const parts = [...bodyMeshes, ...wheelMeshes.flatMap((w) => w.meshes.map((m) => ({
    ...m, geometry: m.geometry.clone().translate(w.center.x, w.center.y, w.center.z),
  })))];
  const sets = { paint: [], glass: [], rest: [] };
  for (const m of parts) {
    const mat = m.material;
    const set = m.paint ? 'paint' : mat.transparent || mat.opacity < 1 || mat.transmission > 0 ? 'glass' : 'rest';
    const g = m.geometry.clone();
    if (set === 'rest') {
      const c = mat.color ? mat.color.clone() : new THREE.Color(1, 1, 1);
      if (mat.map) c.multiply(averageColor(mat.map));
      const n = g.attributes.position.count;
      const colors = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) colors.set([c.r, c.g, c.b], i * 3);
      g.setAttribute('color', new THREE.BufferAttribute(colors, 3));
      retainTrafficFinish(g, mat, averageColor);
    }
    sets[set].push({ g, mat });
  }
  const out = [];
  for (const [set, list] of Object.entries(sets)) {
    if (!list.length) continue;
    const geometry = mergeGeometries(list.map((x) => x.g));
    if (!geometry) continue;
    out.push({ geometry, material: set === 'rest' ? farMaterial : list[0].mat, paint: set === 'paint' });
  }
  return out;
}

// A texture's average color (linear), from a 4 x 4 copy of its image
const averages = new WeakMap();
function averageColor(tex) {
  if (averages.has(tex)) return averages.get(tex);
  const c = new THREE.Color(1, 1, 1);
  try {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 4;
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(tex.image, 0, 0, 4, 4);
    const px = ctx.getImageData(0, 0, 4, 4).data;
    let r = 0, g = 0, b = 0;
    for (let i = 0; i < px.length; i += 4) { r += px[i]; g += px[i + 1]; b += px[i + 2]; }
    c.setRGB(r / 16 / 255, g / 16 / 255, b / 16 / 255, tex.colorSpace === THREE.SRGBColorSpace ? THREE.SRGBColorSpace : THREE.LinearSRGBColorSpace);
  } catch { /* no image: white */ }
  averages.set(tex, c);
  return c;
}

function laneOffset(e) {
  if (e.lane) return e.lane;
  if (e.oneway) return Math.min(e.width / 4, 2.2);
  return THREE.MathUtils.clamp(e.width / 4, 1.5, 3.4);
}

function allowed(e, dir) {
  return !e.oneway || e.oneway === dir;
}

// Direction of travel at the start (or end) of an edge driven in dir
function travelDir(e, dir, atEnd) {
  const p = e.pts;
  const n = p.length / 2;
  // atEnd: tangent where the car leaves the edge
  const fromStart = (atEnd && dir < 0) || (!atEnd && dir > 0);
  let ax, az, bx, bz;
  if (fromStart) { ax = p[0]; az = p[1]; [bx, bz] = pointAt(e, Math.min(8, e.length)); }
  else { [ax, az] = pointAt(e, Math.max(0, e.length - 8)); bx = p[(n - 1) * 2]; bz = p[(n - 1) * 2 + 1]; }
  let dx = (bx - ax) * (fromStart ? 1 : 1);
  let dz = bz - az;
  if (dir < 0) { dx = -dx; dz = -dz; }
  const l = Math.hypot(dx, dz) || 1;
  return [dx / l, dz / l];
}

// Point and unit tangent (from a to b) at distance d along an edge
function pointAt(e, d) {
  const { pts, cum } = e;
  d = THREE.MathUtils.clamp(d, 0, e.length);
  let lo = 0;
  let hi = cum.length - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (cum[mid] <= d) lo = mid; else hi = mid;
  }
  const seg = cum[hi] - cum[lo] || 1;
  const t = (d - cum[lo]) / seg;
  const ax = pts[lo * 2], az = pts[lo * 2 + 1], bx = pts[hi * 2], bz = pts[hi * 2 + 1];
  const tl = Math.hypot(bx - ax, bz - az) || 1;
  return [ax + (bx - ax) * t, az + (bz - az) * t, (bx - ax) / tl, (bz - az) / tl];
}

function cellKey(x, z) {
  return `${Math.floor(x / CELL)},${Math.floor(z / CELL)}`;
}

// Separating-axis test of two oriented rectangles (x/z plane). Returns the
// push for A out of B: { nx, nz, depth } or null.
export function obbOverlap(pa, yawA, hwA, hlA, pb, yawB, hwB, hlB) {
  const axes = [yawA, yawB].flatMap((y) => [[Math.sin(y), Math.cos(y)], [Math.cos(y), -Math.sin(y)]]);
  const corners = (p, y, hw, hl) => {
    const f = [Math.sin(y), Math.cos(y)];
    const l = [Math.cos(y), -Math.sin(y)];
    return [[1, 1], [1, -1], [-1, 1], [-1, -1]].map(([a, b]) => [p.x + f[0] * hl * a + l[0] * hw * b, p.z + f[1] * hl * a + l[1] * hw * b]);
  };
  const ca = corners(pa, yawA, hwA, hlA);
  const cb = corners(pb, yawB, hwB, hlB);
  let best = null;
  for (const [ax, az] of axes) {
    const pA = ca.map(([x, z]) => x * ax + z * az);
    const pB = cb.map(([x, z]) => x * ax + z * az);
    const overlap = Math.min(Math.max(...pA), Math.max(...pB)) - Math.max(Math.min(...pA), Math.min(...pB));
    if (overlap <= 0) return null;
    if (!best || overlap < best.depth) {
      const sign = (pa.x - pb.x) * ax + (pa.z - pb.z) * az >= 0 ? 1 : -1;
      best = { nx: ax * sign, nz: az * sign, depth: overlap };
    }
  }
  return best;
}

function mulberry32(seed) {
  return () => {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Height of a traffic model's roof (m)
export function modelHeight(model) {
  return model.bodyMeshes.reduce((h, m) => {
    m.geometry.computeBoundingBox();
    return Math.max(h, m.geometry.boundingBox.max.y);
  }, 0);
}

// Binary min-heap of (item, priority)
class MinHeap {
  constructor() {
    this.items = [];
    this.prio = [];
  }

  get size() {
    return this.items.length;
  }

  push(item, p) {
    const { items, prio } = this;
    let i = items.length;
    items.push(item);
    prio.push(p);
    while (i > 0) {
      const parent = (i - 1) >> 1;
      if (prio[parent] <= p) break;
      items[i] = items[parent];
      prio[i] = prio[parent];
      i = parent;
    }
    items[i] = item;
    prio[i] = p;
  }

  pop() {
    const { items, prio } = this;
    const top = items[0];
    const item = items.pop();
    const p = prio.pop();
    if (items.length) {
      let i = 0;
      for (;;) {
        let c = 2 * i + 1;
        if (c >= items.length) break;
        if (c + 1 < items.length && prio[c + 1] < prio[c]) c++;
        if (prio[c] >= p) break;
        items[i] = items[c];
        prio[i] = prio[c];
        i = c;
      }
      items[i] = item;
      prio[i] = p;
    }
    return top;
  }
}
