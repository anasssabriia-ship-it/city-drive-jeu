import * as THREE from 'three';
import { triangleIndices } from './meshUtils.js';
import { pedestrianMaterial } from './crowdAppearance.js';
import {vehicleThreat} from './pedestrianTraffic.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

// Pedestrians walking on the sidewalks around the player. Each body part is
// one InstancedMesh shared by everybody (12 body-part meshes for the crowd),
// with per-person colors and a procedural walk animation.
//
// They spawn on walkable surfaces (meshes named sidewalks / paths /
// pedestrian), follow them, turn back at their edges, walk around poles and
// trees, stop now and then, and step away from the car.
//
// Gameplay (after OVERDRIVE CITY's peds.js, MIT, Copyright (c) 2026
// appleweiping): everyone has health; cars and weapons knock people down
// (they tumble, a dust poof, then they vanish: no gore); civilians flee from
// gunshots and crashes. Police officers and gang members are armed: they
// chase their target, keep a shooting distance and fire (onShoot hook).
// Guards stand still until provoked; VIPs are unarmed mission characters.

const WALKABLE = /sidewalks|paths|pedestrian/;
const SPAWN_MIN = 25;   // m from the player
const SPAWN_MAX = 110;
const DESPAWN = 140;
const PROBE = 1.1;      // m ahead checked for an edge or an obstacle
const STEP = 0.005;     // m: people stay on their surface (roads are a few mm off paths)

const SKIN = ['#f1d3b8', '#e3b48f', '#c98e66', '#a86f4a', '#7b4f33', '#5a3825'];
const HAIR = ['#1b1512', '#2e2119', '#4a3324', '#6b4b2e', '#9a7a55', '#3b3b3b', '#b8b2a8'];
const TOPS = ['#e9e6df', '#1f2b44', '#7a1f2b', '#2f5d3a', '#c9a23a', '#6c7a89', '#262626', '#b85c38', '#3f6fb0', '#d9d0c1', '#8e5aa8'];
const BOTTOMS = ['#22252b', '#2f3c5a', '#4b4036', '#6e6a62', '#1c2433', '#8a7a62', '#3a3a3a'];
const ROBES = ['#e8e1d1', '#6b5b45', '#2d3e50', '#7d2f2f', '#c4b28f', '#3e4a3a', '#d9d4c8'];
const SHOES = ['#141414', '#2a1f18', '#e6e6e6', '#4a3a2a'];
const GANG_TOPS = ['#5a2222', '#2a2a2a', '#3a2a1a', '#20303a'];
const HP = { civilian: 40, vip: 80, gang: 50, cop: 70 };
const DOWN_TIME = 10;   // s a downed person stays before vanishing
const EXTRA = 40;       // room for police, gangs and mission characters

// Body parts, built so the joint is at the origin (limbs hang down -y), +z forward
function parts() {
  const cap = (r, len) => new THREE.CapsuleGeometry(r, len, 4, 8).translate(0, -len / 2 - r, 0);
  // A narrower jaw, cheek/nose relief and small ears replace the sphere
  // silhouette. These stay in the same instanced head mesh and UV layout.
  const head=new THREE.SphereGeometry(.118,20,16).scale(.76,1.12,1);
  const p=head.attributes.position;
  for(let i=0;i<p.count;i++) {
    let x=p.getX(i),y=p.getY(i),z=p.getZ(i);
    if(y<-.025)x*=.78+.22*Math.max(0,(y+.132)/.107);
    const front=Math.max(0,z/.118)**6;
    z+=front*.021*Math.exp(-((x/.022)**2+((y+.023)/.045)**2));
    z-=front*.009*Math.exp(-((x/.05)**2+((y+.105)/.03)**2));
    p.setXYZ(i,x,y+.14,z+.01);
  }
  head.computeVertexNormals();
  const ears=[-1,1].map(side=>{
    const g=new THREE.SphereGeometry(.016,8,6).scale(1,1.55,.65).translate(side*.088,.135,.005);
    const uv=g.attributes.uv;for(let i=0;i<uv.count;i++)uv.setXY(i,.055,.4);
    return g;
  });
  const combinedHead=mergeGeometries([head,...ears]);head.dispose();ears.forEach(g=>g.dispose());
  return {
    // Rounded shoulders, narrower waist
    torso: new THREE.CapsuleGeometry(0.17, 0.3, 4, 12).scale(1.18, 1, 0.66).translate(0, 0.3, 0),
    neck: new THREE.CylinderGeometry(0.048, 0.055, 0.12, 8),
    hand: new THREE.SphereGeometry(0.048, 8, 6).scale(0.85, 1.15, 0.6),
    hips: new THREE.CylinderGeometry(0.155, 0.16, 0.16, 10).scale(1, 1, 0.65),
    head: combinedHead,
    hair: new THREE.SphereGeometry(0.126, 16, 8, 0, Math.PI * 2, 0, Math.PI * 0.52).scale(0.79, 1.1, 1.04).translate(0, 0.165, -0.012),
    arm: cap(0.045, 0.5),
    leg: cap(0.065, 0.72),
    shoe: new THREE.BoxGeometry(0.1, 0.07, 0.25).translate(0, 0.035, 0.05),
    gun: new THREE.BoxGeometry(0.06, 0.1, 0.28).translate(0, 0, 0.08),
    cap: new THREE.CylinderGeometry(0.125, 0.13, 0.08, 12).translate(0, 0.27, 0.01),
    robe: new THREE.CylinderGeometry(0.2, 0.3, 1.05, 12, 1, true).scale(1, 1, 0.75).translate(0, -0.52, 0),
  };
}

const LEG_TOP = 0.95;   // hip joint height (for a 1.75 m person)
const SHOULDER = 1.46;
const NECK = 1.56;

export class Crowd {
  constructor(scene, world, { count = 70 } = {}) {
    this.scene = scene;
    this.world = world;
    this.count = count;
    this.capacity = count + EXTRA;
    this.people = [];
    this.copsShoot = false;      // set by the police (from 2 stars)
    this.onShoot = null;         // (person, distance) => void: armed person fires at the target
    this.onDown = null;          // (person, source) => void: someone was knocked down
    this.onCarScare = null;      // (person) => void: the player's car made someone run
    this.walkable = new Map(); // mesh -> { tris, centers }
    this.lastScan = -Infinity;
    this.random = mulberry32(12345);

    const g = parts();
    // name: [geometry, instances per person]
    const layout = {
      torso: [g.torso, 1], hips: [g.hips, 1], neck: [g.neck, 1], head: [g.head, 1], hair: [g.hair, 1],
      arm: [g.arm, 2], hand: [g.hand, 2], leg: [g.leg, 2], shoe: [g.shoe, 2], robe: [g.robe, 1],
      gun: [g.gun, 1], cap: [g.cap, 1],
    };
    this.meshes = {};
    for (const [name, [geo, per]] of Object.entries(layout)) {
      const m = new THREE.InstancedMesh(geo, pedestrianMaterial(name), this.capacity * per);
      m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      // (2026-11-09) the per-instance colour from the start (white: no change): created by the first setColorAt
      // instead, it changed the shader (instancingColor) after the precompile — a part first coloured while
      // driving (a policeman's gun) stalled the frame ~0.1 s
      m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(this.capacity * per * 3).fill(1), 3);
      m.instanceColor.setUsage(THREE.DynamicDrawUsage);
      m.geometry.setAttribute('pedestrianLook',new THREE.InstancedBufferAttribute(new Float32Array(this.capacity*per).fill(-1),1).setUsage(THREE.DynamicDrawUsage));
      m.castShadow = true;
      m.frustumCulled = false;
      m.count = 0;
      scene.add(m);
      this.meshes[name] = m;
    }
    this.hidden = new THREE.Matrix4().makeScale(0, 0, 0);
    this.drawNames = Object.keys(this.meshes);
    this.drawState = {
      body: new THREE.Matrix4(), tmp: new THREE.Matrix4(), rot: new THREE.Matrix4(),
      pool: Array.from({ length: 32 }, () => new THREE.Matrix4()),
      position: new THREE.Vector3(), scale: new THREE.Vector3(),
      yAxis: new THREE.Vector3(0, 1, 0), xAxis: new THREE.Vector3(1, 0, 0),
      q: new THREE.Quaternion(), qt: new THREE.Quaternion(),
      counts: {}, colorChanged: {}, colors: {},
    };
    for (const name of this.drawNames) {
      this.drawState.colors[name] = new Float64Array(this.meshes[name].instanceMatrix.count * 3).fill(NaN);
    }
  }

  // --- Walkable surfaces ----------------------------------------------------------
  scan(time) {
    if (time - this.lastScan < 2) return;
    this.lastScan = time;
    const seen = new Set();
    const a = new THREE.Vector3();
    const b = new THREE.Vector3();
    const c = new THREE.Vector3();
    const n = new THREE.Vector3();
    this.scene.traverse((o) => {
      if (!o.isMesh || o.isInstancedMesh || !WALKABLE.test(o.name)) return;
      seen.add(o);
      if (this.walkable.has(o)) return;
      const pos = o.geometry.attributes.position;
      const idx = triangleIndices(o.geometry);
      const tris = [];
      for (let t = 0; t < idx.length; t += 3) {
        a.fromBufferAttribute(pos, idx[t]).applyMatrix4(o.matrixWorld);
        b.fromBufferAttribute(pos, idx[t + 1]).applyMatrix4(o.matrixWorld);
        c.fromBufferAttribute(pos, idx[t + 2]).applyMatrix4(o.matrixWorld);
        n.crossVectors(b.clone().sub(a), c.clone().sub(a));
        if (n.length() < 1.5 || n.normalize().y < 0.9) continue; // tiny or not a floor
        // Walking direction: along the longest edge (sidewalks are long bands)
        const edges = [b.clone().sub(a), c.clone().sub(b), a.clone().sub(c)];
        const along = edges.reduce((p, q) => (q.lengthSq() > p.lengthSq() ? q : p));
        tris.push({ a: a.clone(), b: b.clone(), c: c.clone(), yaw: Math.atan2(along.x, along.z) });
      }
      this.walkable.set(o, tris);
    });
    for (const o of this.walkable.keys()) if (!seen.has(o)) this.walkable.delete(o); // unloaded tiles
  }

  spawnPoint(center, min = SPAWN_MIN, max = SPAWN_MAX, random = this.random) {
    const lists = [...this.walkable.values()].filter((l) => l.length);
    for (let attempt = 0; attempt < 60 && lists.length; attempt++) {
      const list = lists[Math.floor(this.random() * lists.length)];
      const t = list[Math.floor(this.random() * list.length)];
      let u = this.random();
      let v = this.random();
      if (u + v > 1) { u = 1 - u; v = 1 - v; }
      const p = t.a.clone().addScaledVector(t.b.clone().sub(t.a), u).addScaledVector(t.c.clone().sub(t.a), v);
      const d = Math.hypot(p.x - center.x, p.z - center.z);
      if (d < min || d > max) continue;
      if (this.blocked(p, 0.35)) continue;
      return { p, yaw: t.yaw + (this.random() < 0.5 ? 0 : Math.PI) };
    }
    return null;
  }

  // Random point on a sidewalk / path between min and max meters (loaded
  // tiles only): Vector3 or null
  randomWalkPoint(from, min, max, random = Math.random) {
    return this.spawnPoint(from, min, max, random)?.p ?? null;
  }

  newPerson(spot, kind = 'civilian') {
    const r = this.random;
    const pick = (list) => list[Math.floor(r() * list.length)];
    const civil = kind === 'civilian';
    const robe = civil && r() < 0.18;
    const female = (civil || kind === 'vip') && r() < 0.5;
    const top = kind === 'cop' ? '#1f2f4a' : kind === 'gang' ? pick(GANG_TOPS) : kind === 'vip' ? '#4a4f58' : robe ? pick(ROBES) : pick(TOPS);
    const bottom = kind === 'cop' ? '#1a2230' : kind === 'vip' ? '#2a2d33' : pick(BOTTOMS);
    return {
      kind,
      armed: kind === 'cop' || kind === 'gang',
      hp: HP[kind],
      state: 'walk',  // walk | hostile | guard | down
      keep: !civil,   // never despawned by distance
      fleeT: 0,
      shootT: 0.5 + r(),
      losT: 0,
      los: false,
      stuckT: 0,
      tilt: 0,        // falling over: 0 standing .. 1 lying
      fall: null,     // { vx, vy, vz } while thrown
      pos: spot.p,
      yaw: spot.yaw,
      targetYaw: spot.yaw,
      speed: 0,
      walkSpeed: 1.05 + r() * 0.5,
      phase: r() * 10,
      height: (female ? 0.92 : 0.98) + r() * 0.1,
      width: female ? 0.9 : 1,
      wait: 0,
      think: r() * 0.3,
      flee: null,
      // THREE.Color objects, converted once (not on every frame)
      colors: Object.fromEntries(Object.entries({
        skin: pick(SKIN),
        hair: robe && female && r() < 0.7 ? pick(ROBES) : pick(HAIR), // headscarf
        top,
        bottom,
        shoe: kind === 'cop' ? '#101010' : pick(SHOES),
        gun: '#16181c',
        cap: '#16202e',
        robe: pick(ROBES),
      }).map(([k, v]) => [k, new THREE.Color(v)])),
      robe,
      scarf: robe && female,
      // Keep police uniforms/robes; the other looks use the original painted
      // Vice City faces/clothes without multiplying them by random tints.
      appearance:kind==='cop'?-1:(female?6:0)+Math.abs(Math.round(spot.p.x*11+spot.p.z*17))%(female?2:6),
    };
  }

  // --- Spawning special characters ------------------------------------------------
  spawn(pos, kind, yaw = this.random() * Math.PI * 2) {
    if (this.people.length >= this.capacity) {
      // Make room: drop the farthest civilian
      const civ = this.people.filter((h) => h.kind === 'civilian');
      if (!civ.length) return null;
      const far = civ.reduce((a, b) => (b.pos.distanceToSquared(pos) > a.pos.distanceToSquared(pos) ? b : a));
      this.people.splice(this.people.indexOf(far), 1);
    }
    const h = this.newPerson({ p: pos.clone(), yaw }, kind);
    this.people.push(h);
    return h;
  }

  // Armed person going after the player
  spawnHostile(pos, kind) {
    const h = this.spawn(pos, kind);
    if (h) h.state = 'hostile';
    return h;
  }

  // Armed person standing still until provoked
  spawnGuard(pos, kind = 'gang') {
    const h = this.spawn(pos, kind);
    if (h) h.state = 'guard';
    return h;
  }

  spawnVIP(pos) {
    return this.spawn(pos, 'vip');
  }

  provoke(h) {
    if (h.armed && h.state !== 'down') h.state = 'hostile';
  }

  // --- Damage -------------------------------------------------------------------------
  // source: 'player' (weapons), 'player-car', 'car', 'explosion', 'npc'
  damage(h, amount, source, from = null) {
    if (h.state === 'down') return;
    h.hp -= amount;
    if (h.armed && (source.startsWith('player') || source === 'explosion')) h.state = 'hostile';
    else if (!h.armed && from) this.scare(h, from);
    if (h.hp <= 0) this.knockDown(h, source);
  }

  knockDown(h, source) {
    if (h.state === 'down') return;
    h.state = 'down';
    h.downT = DOWN_TIME;
    h.speed = 0;
    h.keep = false;
    this.onDown?.(h, source);
  }

  scare(h, from, time = 5 + this.random() * 3) {
    if (h.armed || h.state === 'down') return;
    h.fleeYaw = Math.atan2(h.pos.x - from.x, h.pos.z - from.z);
    h.fleeT = Math.max(h.fleeT, time);
    h.wait = 0;
  }

  // Gunshot, crash, explosion: civilians around run away
  panic(pos, radius = 26) {
    for (const h of this.people) {
      if (Math.hypot(h.pos.x - pos.x, h.pos.z - pos.z) < radius) this.scare(h, pos);
    }
  }

  // Explosion: damage falling off with distance, panic farther out
  blast(pos, radius, dmg, source) {
    for (const h of this.people) {
      const d = h.pos.distanceTo(pos);
      if (d < radius) {
        this.throwPerson(h, pos, 6 * (1 - d / radius) + 2);
        this.damage(h, (1 - d / radius) * dmg, source, pos);
      } else if (d < radius * 4) this.scare(h, pos);
    }
  }

  // Thrown away from `from` at `speed` (m/s): tumbles and lands
  throwPerson(h, from, speed) {
    const dx = h.pos.x - from.x;
    const dz = h.pos.z - from.z;
    const d = Math.hypot(dx, dz) || 1;
    h.fall = { vx: (dx / d) * speed, vy: 2 + speed * 0.3, vz: (dz / d) * speed };
  }

  // Cars driving into people. cars: [{ car, source }] (Car objects).
  // Returns [{ person, car, source }] for everyone knocked down.
  hitByCars(cars) {
    const hits = [];
    for (const { car, source } of cars) {
      const v = car.speed;
      if (Math.abs(v) < 1) continue;
      const fx = Math.sin(car.yaw);
      const fz = Math.cos(car.yaw);
      for (const h of this.people) {
        if (h.state === 'down' && !h.fall) continue;
        const dx = h.pos.x - car.position.x;
        const dz = h.pos.z - car.position.z;
        if (Math.abs(h.pos.y - car.position.y) > 2) continue;
        const along = dx * fx + dz * fz;
        const side = dx * fz - dz * fx;
        if (Math.abs(along) > car.halfLength + 0.3 || Math.abs(side) > car.halfWidth + 0.3) continue;
        const speed = Math.abs(v);
        if (speed < 4) {
          // Nudged out of the way
          const push = car.halfWidth + 0.35 - Math.abs(side);
          h.pos.x += fz * Math.sign(side || 1) * push;
          h.pos.z -= fx * Math.sign(side || 1) * push;
          this.scare(h, car.position, 3);
          continue;
        }
        if (h.state === 'down') continue;
        // Thrown ahead of the car and to the side
        const s = Math.sign(side || 1);
        h.fall = {
          vx: fx * Math.sign(v) * speed * 0.7 + fz * s * 2,
          vy: 2 + speed * 0.25,
          vz: fz * Math.sign(v) * speed * 0.7 - fx * s * 2,
        };
        h.pos.x += fz * s * 0.4;
        h.pos.z -= fx * s * 0.4;
        this.damage(h, speed * 6, source, car.position);
        if (h.state === 'down') hits.push({ person: h, car, source });
        this.panic(h.pos, 20);
      }
    }
    return hits;
  }

  // --- Simulation ------------------------------------------------------------------
  blocked(p, radius) {
    const s = new THREE.Vector3(p.x, p.y + 1.0, p.z);
    return this.world.pushSphere(s, radius);
  }

  // Can walk from p one probe ahead in direction yaw?
  canWalk(p, yaw) {
    const ax = p.x + Math.sin(yaw) * PROBE;
    const az = p.z + Math.cos(yaw) * PROBE;
    const g = this.world.groundHeight(ax, p.y + 0.4, az, 0.4);
    if (!Number.isFinite(g) || Math.abs(g - p.y) > STEP) return false;
    return !this.blocked({ x: ax, y: g, z: az }, 0.3);
  }

  // state: { player: Vector3, car: { position, speed }, driving }
  update(dt, time, state) {
    this.scan(time);
    const center = state.driving ? state.car.position : state.player;

    // Keep the crowd around the player
    this.people = this.people.filter((h) => !h.remove && (h.state === 'down' ? h.downT > 0
      : h.keep || Math.hypot(h.pos.x - center.x, h.pos.z - center.z) < DESPAWN));
    let civilians = this.people.reduce((n, h) => n + (h.kind === 'civilian'), 0);
    for (let k = 0; k < 3 && civilians < this.count && this.people.length < this.capacity; k++) {
      const spot = this.spawnPoint(center);
      if (spot) {
        this.people.push(this.newPerson(spot));
        civilians++;
      }
    }

    for (const h of this.people) {
      if (h.fall || h.state === 'down') this.stepDown(h, dt);
      else if (h.state === 'hostile') this.stepHostile(h, dt, state);
      else if (h.state === 'guard') this.stepGuard(h, dt, state);
      else this.step(h, dt, state);
    }
    this.draw();
  }

  step(h, dt, state) {
    const r = this.random;
    const threat=vehicleThreat(h,state.vehicles??[state.car]);
    h.evadeT=Math.max(0,(h.evadeT??0)-dt);
    if(threat){
      const safe=this.canWalk(h.pos,threat.yaw)?threat.yaw:this.canWalk(h.pos,threat.otherYaw)?threat.otherYaw:null;
      if(safe!==null){
        if(state.driving&&threat.car===state.car&&h.fleeT<=0)this.onCarScare?.(h);
        h.fleeYaw=safe;h.fleeT=Math.max(h.fleeT,1.2);h.targetYaw=safe;h.think=.15;h.wait=0;
        if(threat.urgent)h.evadeT=.6;
      }else{h.wait=Math.max(h.wait,.4);h.speed=0;}
    }
    if (h.fleeT > 0) h.fleeT -= dt;
    h.flee = h.fleeT > 0 ? h.fleeYaw : null;

    h.think -= dt;
    if (h.think <= 0) {
      h.think = 0.25 + r() * 0.2;
      if (h.flee !== null) {
        h.targetYaw = h.flee;
      } else if (h.wait <= 0) {
        if (r() < 0.01) h.wait = 2 + r() * 5; // stop for a moment
        else if (!this.canWalk(h.pos, h.targetYaw)) {
          // Edge of the sidewalk or obstacle: find another way
          const turns = [0.45, 1.0, 1.6, Math.PI].flatMap((a) => (r() < 0.5 ? [a, -a] : [-a, a]));
          const ok = turns.find((a) => this.canWalk(h.pos, h.targetYaw + a));
          h.targetYaw += ok ?? Math.PI;
        } else if (r() < 0.05) {
          const turn = (r() - 0.5) * 0.5;
          if (this.canWalk(h.pos, h.targetYaw + turn)) h.targetYaw += turn;
        }
      }
    }
    if (h.wait > 0) h.wait -= dt;

    const target = h.flee !== null ? 4.2 : h.wait > 0 ? 0 : h.walkSpeed;
    h.speed += (target - h.speed) * Math.min(1, dt * 4);
    let diff = Math.atan2(Math.sin(h.targetYaw - h.yaw), Math.cos(h.targetYaw - h.yaw));
    h.yaw += diff * Math.min(1, dt * 5);

    const nx = h.pos.x + Math.sin(h.yaw) * h.speed * dt;
    const nz = h.pos.z + Math.cos(h.yaw) * h.speed * dt;
    const g = this.world.groundHeight(nx, h.pos.y + 0.4, nz, 0.4);
    // Fleeing people may jump down the curb; others stay on their surface
    if (Number.isFinite(g) && (Math.abs(g - h.pos.y) <= STEP || h.flee !== null)) {
      h.pos.x = nx;
      h.pos.z = nz;
      h.pos.y = g;
    } else {
      h.targetYaw = h.yaw + Math.PI * (0.6 + r() * 0.8);
      if (h.flee !== null) h.fleeYaw = h.targetYaw;
    }
    // Don't walk through the player
    const p = state.player;
    if (!state.driving) {
      const dx = h.pos.x - p.x;
      const dz = h.pos.z - p.z;
      const d = Math.hypot(dx, dz);
      if (d < 0.75 && d > 1e-3) {
        h.pos.x = p.x + (dx / d) * 0.75;
        h.pos.z = p.z + (dz / d) * 0.75;
      }
    }
    h.phase += h.speed * dt * 4.2;
  }

  // Free movement (off the sidewalks): climbs curbs, drops down, slides
  // along walls. Returns the distance moved.
  moveFree(h, yaw, speed, dt) {
    const nx = h.pos.x + Math.sin(yaw) * speed * dt;
    const nz = h.pos.z + Math.cos(yaw) * speed * dt;
    const s = new THREE.Vector3(nx, h.pos.y + 1.0, nz);
    this.world.pushSphere(s, 0.3);
    const g = this.world.groundHeight(s.x, h.pos.y, s.z, 0.5);
    if (!Number.isFinite(g) || g < h.pos.y - 6) return 0;
    const moved = Math.hypot(s.x - h.pos.x, s.z - h.pos.z);
    h.pos.set(s.x, g, s.z);
    return moved;
  }

  // Can the person see the target (no wall in between)?
  sees(h, target) {
    const eye = new THREE.Vector3(h.pos.x, h.pos.y + 1.5, h.pos.z);
    const dir = new THREE.Vector3(target.x, target.y + 1.2, target.z).sub(eye);
    const d = dir.length();
    if (d < 1e-3) return true;
    const hit = this.world.raycast(eye, dir.divideScalar(d), d);
    return hit === null || hit > d - 0.8;
  }

  // state.target: position the armed people go after (the player or the
  // player's car); state.targetSpeed (m/s)
  stepHostile(h, dt, state) {
    const t = state.target;
    if (!t) return this.step(h, dt, state);
    const dx = t.x - h.pos.x;
    const dz = t.z - h.pos.z;
    const d = Math.hypot(dx, dz);
    h.losT -= dt;
    if (h.losT <= 0) {
      h.losT = 0.3;
      h.los = d < 80 && this.sees(h, t);
    }
    const toward = Math.atan2(dx, dz);
    // Police at 1 star come to arrest: no shooting, they walk up to you
    const shoots = h.kind !== 'cop' || this.copsShoot;
    let speed = 0;
    let yaw = toward;
    if (h.stuckT > 0) {
      h.stuckT -= dt;
      yaw = h.detour;
      speed = 3;
    } else if (!shoots) {
      speed = d > 2.2 ? (d > 8 ? 4.5 : 2.5) : 0;
    } else if (d > 16 || !h.los) {
      speed = 4.5;
    } else if (d < 6) {
      yaw = toward + Math.PI;
      speed = 2.4;
    }
    const moved = speed > 0 ? this.moveFree(h, yaw, speed, dt) : 0;
    // Blocked by a wall: walk around for a moment
    if (speed > 0 && moved < speed * dt * 0.3 && h.stuckT <= 0) {
      h.stuckT = 0.8 + this.random();
      h.detour = toward + (this.random() < 0.5 ? 1 : -1) * (Math.PI / 2 + this.random());
    }
    h.speed = speed > 0 ? moved / dt : 0;
    h.yaw = speed > 0 && yaw !== toward ? yaw : toward;
    h.aiming = shoots && h.los && d < 30;
    h.phase += h.speed * dt * 4.2;

    h.shootT -= dt;
    if (shoots && h.los && d < 30 && h.shootT <= 0) {
      h.shootT = 0.7 + this.random() * 0.8;
      this.onShoot?.(h, d);
    }
  }

  stepGuard(h, dt, state) {
    const t = state.target;
    h.speed = 0;
    h.aiming = false;
    if (t) h.yaw = Math.atan2(t.x - h.pos.x, t.z - h.pos.z) * 0.02 + h.yaw * 0.98;
  }

  // Thrown through the air, then lying on the ground
  stepDown(h, dt) {
    h.speed = 0;
    h.aiming = false;
    if (h.fall) {
      const f = h.fall;
      f.vy -= 20 * dt;
      const s = new THREE.Vector3(h.pos.x + f.vx * dt, h.pos.y + 1.0, h.pos.z + f.vz * dt);
      if (this.world.pushSphere(s, 0.3)) {
        f.vx *= -0.3;
        f.vz *= -0.3;
      }
      h.pos.x = s.x;
      h.pos.z = s.z;
      h.pos.y += f.vy * dt;
      const g = this.world.groundHeight(h.pos.x, h.pos.y + 0.5, h.pos.z, 0.5);
      h.tilt = Math.min(1, h.tilt + dt * 3);
      if (Number.isFinite(g) && h.pos.y <= g) {
        h.pos.y = g;
        if (Math.abs(f.vy) < 3) {
          // Landed: slides to a stop
          f.vx *= 0.8;
          f.vz *= 0.8;
          f.vy = 0;
          if (Math.hypot(f.vx, f.vz) < 0.3) h.fall = null;
        } else {
          f.vy *= -0.3;
        }
      }
      if (!h.fall && h.state !== 'down') h.tilt = 0; // pushed but still standing
      return;
    }
    h.tilt = Math.min(1, h.tilt + dt * 2.5);
    h.downT -= dt;
  }

  // Pushes a circle (the player) out of the pedestrians.
  collide(position, radius) {
    for (const h of this.people) {
      if (h.state === 'down') continue;
      const dx = position.x - h.pos.x;
      const dz = position.z - h.pos.z;
      const d = Math.hypot(dx, dz);
      const min = radius + 0.3;
      if (d < min && d > 1e-3 && Math.abs(position.y - h.pos.y) < 1.5) {
        position.x = h.pos.x + (dx / d) * min;
        position.z = h.pos.z + (dz / d) * min;
      }
    }
  }

  // --- Rendering -------------------------------------------------------------------
  draw() {
    const M = this.meshes;
    const state = this.drawState;
    const { counts, body, tmp, rot, q, qt, yAxis, xAxis } = state;
    for (const name of this.drawNames) { counts[name] = 0; state.colorChanged[name] = false; }
    let appearance=-1;
    const put = (name, local, col) => {
      const i = counts[name]++;
      M[name].setMatrixAt(i, tmp.multiplyMatrices(body, local));
      const look=M[name].geometry.attributes.pedestrianLook;
      if(look.getX(i)!==appearance){look.setX(i,appearance);look.needsUpdate=true;}
      // Appearance is normally constant. Compare components so changing a
      // colour object in place or reordering people still updates the right slot.
      const cache = state.colors[name], offset = i * 3;
      if (cache[offset] !== col.r || cache[offset + 1] !== col.g || cache[offset + 2] !== col.b) {
        M[name].setColorAt(i, col);
        cache[offset] = col.r; cache[offset + 1] = col.g; cache[offset + 2] = col.b;
        state.colorChanged[name] = true;
      }
    };
    let cursor = 0;
    const next = () => state.pool[cursor++];
    const at = (x, y, z) => next().makeTranslation(x, y, z);
    const copy = (matrix) => next().copy(matrix);
    for (const h of this.people) {
      // setMatrixAt copies each result immediately; the next person can reuse
      // the same scratch matrices without keeping any per-person allocations.
      cursor = 0;
      const s = h.height;
      const walk = Math.min(1, h.speed / 1.2);
      const swing = Math.sin(h.phase) * 0.55 * walk;
      const bob = Math.abs(Math.cos(h.phase)) * 0.035 * walk;
      // Falling over backward (tilt 1: lying on the back, sinking away at the end)
      q.setFromAxisAngle(yAxis, h.yaw);
      const evade=h.evadeT>0?Math.sin(Math.PI*Math.min(1,h.evadeT/.6)):0;
      if(evade>0)q.multiply(qt.setFromAxisAngle(xAxis,-evade*.2));
      if (h.tilt > 0) q.multiply(qt.setFromAxisAngle(xAxis, -h.tilt * Math.PI / 2));
      const sink = h.state === 'down' ? Math.max(0, 1 - h.downT) * 0.4 : 0;
      body.compose(
        state.position.set(h.pos.x, h.pos.y + bob * s + h.tilt * 0.12 - sink+evade*.10, h.pos.z),
        q,
        state.scale.set(s * h.width, s, s),
      );
      const c = h.colors;
      appearance=h.robe?-1:h.appearance??-1;
      // Legs (pivot at the hips) and shoes at their end
      for (let side = 1; side >= -1; side -= 2) {
        const a = side * swing;
        const hip = at(0.085 * side, LEG_TOP, 0).multiply(rot.makeRotationX(-a));
        put('leg', hip, h.robe ? c.robe : c.bottom);
        put('shoe', copy(hip).multiply(at(0, -0.92, 0)).multiply(rot.makeRotationX(a)), c.shoe);
      }
      put('hips', at(0, LEG_TOP + 0.04, 0), h.robe ? c.robe : c.bottom);
      put('torso', at(0, LEG_TOP + 0.08, 0), c.top);
      // Arms swing opposite to the legs; the right arm (-x) aims the gun
      for (let side = 1; side >= -1; side -= 2) {
        const a = -side * swing;
        const aim = h.aiming && side < 0;
        const shoulder = at(0.215 * side, SHOULDER, 0)
          .multiply(rot.makeRotationX(aim ? -Math.PI / 2 : -a * 0.8))
          .multiply(next().makeRotationZ(0.06 * side));
        put('arm', shoulder, c.top);
        const hand = copy(shoulder).multiply(at(0, -0.62, 0));
        put('hand', hand, c.skin);
        if (h.armed && side < 0) {
          // Gun in the hand, pointing forward
          put('gun', hand.multiply(rot.makeRotationX(aim ? Math.PI / 2 : 0.6)).multiply(at(0, 0, 0.02)), c.gun);
        }
      }
      if (h.kind === 'cop') put('cap', at(0, NECK, 0), c.cap);
      put('neck', at(0, NECK, 0), h.scarf ? c.hair : c.skin);
      put('head', at(0, NECK, 0), c.skin);
      // Hair, or a headscarf covering the head
      put('hair', h.scarf ? at(0, NECK - 0.02, -0.005).multiply(next().makeScale(1.12, 1.18, 1.1)) : at(0, NECK, 0), c.hair);
      if (h.robe) put('robe', at(0, LEG_TOP + 0.12, 0), c.robe);
    }
    for (const name of this.drawNames) {
      const m = M[name];
      m.count = counts[name];
      if (m.count) m.instanceMatrix.needsUpdate = true;
      if (state.colorChanged[name]) m.instanceColor.needsUpdate = true;
    }
  }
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
