import * as THREE from 'three';
import { KEYS } from './input.js';
import { damp } from './physics.js';
import { Blinkers } from './blinkers.js';

// Car physics: a rigid body on four wheels with their own suspension, tire
// model and drivetrain. The tire model follows KinetiForge's wheel solver
// (MIT, Copyright (c) 2025 Zhengyi Miao, github.com/myoozy/KinetiForge):
// slip velocities, transient slip with relaxation lengths, load-sensitive
// grip, "constraint" tire forces clamped by the tire curve and the friction
// ellipse, and wheel spin integrated so that brakes and friction never flip
// the wheel's rotation.
//
// Car frame: +z forward, +x left, y up. World yaw: forward = (sin yaw, cos yaw).

const G = 9.81;
const SUBSTEPS = 4;

// 2008 Mercedes-Benz CLS 55 AMG (rear-wheel drive, 5.4 l supercharged V8)
const SPEC = {
  mass: 1830,
  cgHeight: 0.52,
  // Suspension, per wheel: ~1.5 Hz ride, a bit firmer at the front
  springFront: 44000, springRear: 40000, damper: 3600,
  travel: 0.14,              // m of compression above the static position
  antiRoll: 90000,           // N m / rad, both anti-roll bars
  // Engine (N m at rpm), idle and redline
  torque: [[800, 380], [1500, 560], [2650, 700], [4000, 700], [5000, 640], [5800, 560], [6300, 480]],
  idle: 800, redline: 6200, engineBrake: 70,
  gears: [3.59, 2.19, 1.41, 1.0, 0.83], reverse: 3.16, finalDrive: 2.82, efficiency: 0.88,
  shiftUp: 5800, shiftDown: 2100, shiftTime: 0.28,
  // Brakes (N m per wheel) and handbrake (rear)
  brakeFront: 2600, brakeRear: 1500, handbrake: 1600,
  // Electronic limits: top speed, reverse speed (m/s), traction control slip
  // (2026-11-07, l'utilisateur : 150 km/h max ; à 240 km/h les quartiers arrivaient 5x plus vite que le jeu ne les prépare)
  vmax: 150 / 3.6, vmaxReverse: 35 / 3.6, tcSlip: 0.08,
  // Tires
  mu: 1.15, loadSaturation: 0.35, relaxLong: 0.1, relaxLat: 0.2, rearGrip: 1.08, // rear grip bias: stable, slight understeer
  wheelInertia: 1.4,
  // Steering
  maxSteer: 0.62, countersteer: 0.3,
  // Aerodynamics: 0.5 rho Cd A, rolling resistance coefficient
  drag: 0.42, rolling: 0.012,
};

// Pacejka "magic formula" (D = 1), slip in [0, ...)
const magic = (s, B, C, E) => Math.sin(C * Math.atan(B * s - E * (B * s - Math.atan(B * s))));
const curveLong = (k) => magic(k, 14, 1.65, 0);   // slip ratio: peak at 0.1
const curveLat = (a) => magic(a, 20, 1.3, 0);     // slip angle (rad): peak at ~7 degrees

// Damage: closing speed (m/s) above which a crash hurts, and how much
const CRASH_SPEED = 3;
const CRASH_DAMAGE = 2.2;
const HUSK = new THREE.MeshStandardMaterial({ color: '#1b1a19', roughness: 0.95 });
// Dents (after REDRIVER2's denting.c): body vertices this close to the
// impact are pushed in, at most this far from their original place
const DENT_RADIUS = 0.9;
const DENT_MAX = 0.3;

const PROBE_RADIUS = 0.55;
const PROBE_HEIGHT = 0.85; // above curbs, below the roof
const probe = new THREE.Vector3();

export class Car {
  // model: from buildCarModel() (procedural) or loadCarModel() (glTF)
  constructor(scene, model) {
    this.group = new THREE.Group();
    this.position = this.group.position;
    this.yaw = 0;
    this.steer = 0;
    this.halfWidth = model.halfWidth;
    this.halfLength = model.halfLength;
    this.wheelBase = model.wheelBase;
    this.wheelRadius = model.wheelRadius;

    this.body = model.body;
    this.frontPivots = model.frontPivots;
    this.tailMat = model.tailMaterial;
    this.lights = model.lights;
    this.group.add(model.body, model.wheels);
    this.blinkers = new Blinkers(model.body, model.halfWidth, model.halfLength);
    this.blinkClick = false;
    scene.add(this.group);

    // Rigid body state (planar velocity in world x/z, yaw rate; heave, pitch, roll)
    this.vel = new THREE.Vector2();
    this.yawRate = 0;
    this.velY = 0;
    this.pitch = 0; this.pitchRate = 0; // nose up > 0
    this.roll = 0; this.rollRate = 0;   // left side up > 0
    this.gear = 1;                      // 1..5, -1 reverse
    this.shiftTimer = 0;
    this.rpm = SPEC.idle;
    this.throttle = 0;
    this.brake = 0;
    this.handbrake = true;

    // Condition: crashes (closing speed > CRASH_SPEED) and bullets wear it
    // down; at 0 it explodes and stays a burnt husk
    this.maxHp = 100;
    this.hp = 100;
    this.wrecked = false;
    this.gripScale = 1; // less on wet roads
    this.impact = 0; // strongest crash this frame (m/s), read by the game
    this.wallImpact = 0; // same, against the city only
    this.impactDir = new THREE.Vector2(); // world direction toward what was hit

    // Wheels, from the model's wheel pivots
    const m = SPEC.mass;
    this.wheels = model.spinners.map((spin) => {
      const pivot = spin.parent;
      return {
        pivot, spin, front: pivot.position.z > 0,
        x: pivot.position.x, z: pivot.position.z, baseY: pivot.position.y,
        k: pivot.position.z > 0 ? SPEC.springFront : SPEC.springRear,
        staticLoad: 0,
        omega: 0, angle: 0, transient: new THREE.Vector2(),
        load: 0, ground: 0, onGround: false, compression: 0, slipRatio: 0,
      };
    });
    const zf = Math.max(...this.wheels.map((w) => w.z));
    const zr = Math.min(...this.wheels.map((w) => w.z));
    // Center of mass a little ahead of mid-wheelbase (53 % front); static load per wheel
    const cgZ = (zf + zr) / 2 + 0.03 * (zf - zr);
    for (const w of this.wheels) {
      const share = w.front ? (cgZ - zr) / (zf - zr) : (zf - cgZ) / (zf - zr);
      w.staticLoad = (m * G * share) / 2;
      w.z -= cgZ; // positions relative to the center of mass
    }
    this.cgZ = cgZ;
    const width = 2 * Math.max(...this.wheels.map((w) => Math.abs(w.x)));
    this.inertia = {
      yaw: (m * ((2 * this.halfLength) ** 2 + (2 * this.halfWidth) ** 2)) / 12,
      pitch: (m * ((2 * this.halfLength) ** 2 + 1.4 ** 2)) / 12,
      roll: (m * (width ** 2 + 1.4 ** 2)) / 12,
    };
  }

  get forward() {
    return new THREE.Vector3(Math.sin(this.yaw), 0, Math.cos(this.yaw));
  }

  // Local +x is the car's left side.
  get left() {
    return new THREE.Vector3(Math.cos(this.yaw), 0, -Math.sin(this.yaw));
  }

  // Forward speed (m/s); setting it keeps the car going straight at that speed
  get speed() {
    return this.vel.x * Math.sin(this.yaw) + this.vel.y * Math.cos(this.yaw);
  }

  set speed(v) {
    this.vel.set(Math.sin(this.yaw) * v, Math.cos(this.yaw) * v);
    this.yawRate = this.pitchRate = this.rollRate = 0;
    for (const w of this.wheels) {
      w.transient.set(0, 0);
      w.omega = v / this.wheelRadius;
    }
  }

  // Sideways speed (m/s, toward the left): drifting when large
  get lateral() {
    return this.vel.x * Math.cos(this.yaw) - this.vel.y * Math.sin(this.yaw);
  }

  // Wear from a crash at closing speed v (m/s); returns the damage dealt
  crash(v, factor = CRASH_DAMAGE) {
    if (v <= CRASH_SPEED) return 0;
    const dmg = (v - CRASH_SPEED) * factor;
    this.hp = Math.max(0, this.hp - dmg);
    return dmg;
  }

  // Burnt husk: dark materials, no engine
  wreck() {
    if (this.wrecked) return;
    this.wrecked = true;
    this.hp = 0;
    this.saved = [];
    this.group.traverse((o) => {
      if (!o.isMesh) return;
      this.saved.push([o, o.material]);
      o.material = HUSK;
    });
    if (this.lights) for (const l of [...this.lights.brake, ...this.lights.reverse]) l.visible = false;
  }

  // Dent the body where it hit something in world direction (dx, dz), by
  // up to `depth` meters
  dent(dx, dz, depth) {
    // Car frame (x left, z forward): the point of the body facing the hit
    const lx = dx * Math.cos(this.yaw) - dz * Math.sin(this.yaw);
    const lz = dx * Math.sin(this.yaw) + dz * Math.cos(this.yaw);
    const k = Math.min(this.halfWidth / Math.max(Math.abs(lx), 1e-3), this.halfLength / Math.max(Math.abs(lz), 1e-3));
    const px = lx * k;
    const pz = lz * k;
    const py = 0.65;
    for (const m of this.body.children) {
      if (!m.isMesh) continue;
      if (!m.userData.rest) {
        m.geometry = m.geometry.clone(); // shared with the other cars of this model
        m.userData.rest = m.geometry.attributes.position.array.slice();
      }
      const pos = m.geometry.attributes.position;
      const a = pos.array;
      const rest = m.userData.rest;
      let moved = false;
      for (let i = 0; i < a.length; i += 3) {
        const ex = a[i] - px;
        const ey = a[i + 1] - py;
        const ez = a[i + 2] - pz;
        const d2 = ex * ex + ey * ey + ez * ez;
        if (d2 > DENT_RADIUS * DENT_RADIUS) continue;
        const f = (1 - Math.sqrt(d2) / DENT_RADIUS) ** 2 * depth;
        // Pushed away from the obstacle (and a little down)
        let ox = a[i] - f * lx - rest[i];
        let oy = a[i + 1] - f * 0.3 - rest[i + 1];
        let oz = a[i + 2] - f * lz - rest[i + 2];
        const len = Math.hypot(ox, oy, oz);
        if (len > DENT_MAX) {
          ox *= DENT_MAX / len;
          oy *= DENT_MAX / len;
          oz *= DENT_MAX / len;
        }
        a[i] = rest[i] + ox;
        a[i + 1] = rest[i + 1] + oy;
        a[i + 2] = rest[i + 2] + oz;
        moved = true;
      }
      if (moved) {
        pos.needsUpdate = true;
        m.geometry.computeVertexNormals();
      }
    }
  }

  // Back to new (the player's own car after a respawn)
  repair() {
    for (const m of this.body.children) {
      if (!m.userData.rest) continue;
      m.geometry.attributes.position.array.set(m.userData.rest);
      m.geometry.attributes.position.needsUpdate = true;
      m.geometry.computeVertexNormals();
    }
    for (const [o, m] of this.saved ?? []) o.material = m;
    this.saved = null;
    this.wrecked = false;
    this.hp = this.maxHp;
  }

  update(dt, input, driving, world) {
    this.impact = 0;
    this.wallImpact = 0;
    if (this.wrecked) driving = false;
    this.readInputs(dt, input, driving);
    this.findGround(world);
    const h = dt / SUBSTEPS;
    for (let i = 0; i < SUBSTEPS; i++) this.substep(h);
    this.collide(world);
    this.updateVisuals(dt);
  }

  // --- Driver ------------------------------------------------------------------------
  readInputs(dt, input, driving) {
    const ahead = driving ? input.axis(KEYS.back, KEYS.forward) : 0;
    const steerInput = driving ? input.axis(KEYS.right, KEYS.left) : 0;
    this.handbrake = !driving || input.down('Space'); // parked cars hold still
    // Indicators (bottom row of the keyboard, by position: W/Z left, X hazard,
    // C right); the game's drivers have no keys
    if (driving && input.justPressed) {
      if (input.justPressed('KeyZ')) this.blinkers.toggle(1);
      if (input.justPressed('KeyC')) this.blinkers.toggle(-1);
      if (input.justPressed('KeyX')) this.blinkers.toggleHazard();
    }
    const v = this.speed;

    // W accelerates, S brakes; once (nearly) stopped, S engages reverse and
    // W brakes until stopped again
    let throttle = 0;
    let brake = 0;
    if (this.gear > 0 && ahead > 0) throttle = 1;
    if (this.gear > 0 && ahead < 0) {
      if (v > 1) brake = 1;
      else this.gear = -1;
    }
    if (this.gear < 0 && ahead < 0) throttle = 1;
    if (this.gear < 0 && ahead > 0) {
      if (v < -1) brake = 1;
      else this.gear = 1;
    }
    this.throttle = damp(this.throttle, throttle, 10, dt);
    this.brake = damp(this.brake, brake, 14, dt);

    // Less steering at speed (the tires would only understeer anyway)
    const maxSteer = SPEC.maxSteer / (1 + (v / 13) ** 2); // ~7 degrees at 90 km/h
    // Countersteer assist: when the rear slides out, the front wheels turn a
    // bit toward the direction of travel (like a driver catching a drift)
    let assist = 0;
    if (driving && v > 5) {
      const slip = Math.atan2(
        this.vel.x * Math.cos(this.yaw) - this.vel.y * Math.sin(this.yaw), // toward the left
        v,
      );
      assist = THREE.MathUtils.clamp(slip * SPEC.countersteer, -SPEC.maxSteer, SPEC.maxSteer);
    }
    const target = THREE.MathUtils.clamp(steerInput * maxSteer + assist, -SPEC.maxSteer, SPEC.maxSteer);
    this.steer = damp(this.steer, target, 6, dt);
  }

  // Ground height under each wheel, once per frame
  findGround(world) {
    const fx = Math.sin(this.yaw);
    const fz = Math.cos(this.yaw);
    for (const w of this.wheels) {
      const lz = w.z + this.cgZ;
      const wx = this.position.x + fz * w.x + fx * lz;
      const wz = this.position.z - fx * w.x + fz * lz;
      w.ground = world.groundHeight(wx, this.position.y + 0.6, wz, 0.6);
      if (!Number.isFinite(w.ground)) w.ground = -1e3;
    }
  }

  // --- Physics substep ---------------------------------------------------------------
  substep(h) {
    const m = SPEC.mass;
    const sin = Math.sin(this.yaw);
    const cos = Math.cos(this.yaw);

    // Suspension: spring + damper per wheel, from the body's heave/pitch/roll
    let heaveF = -m * G;
    let pitchT = 0;
    let rollT = 0;
    for (const w of this.wheels) {
      const staticX = w.staticLoad / w.k;
      const hard = this.position.y + w.z * this.pitch + w.x * this.roll; // attachment height
      w.compression = staticX - (hard - w.ground);
      w.onGround = w.compression > 0;
      const rate = this.velY + w.z * this.pitchRate + w.x * this.rollRate;
      let f = w.onGround ? w.k * w.compression - SPEC.damper * rate : 0;
      // Bump stop: suspension fully compressed (curbs, landings)
      const over = w.compression - staticX - SPEC.travel;
      if (over > 0) f += over * w.k * 8 - SPEC.damper * 2 * Math.min(0, rate);
      w.load = Math.max(0, f);
      heaveF += w.load;
      pitchT += w.load * w.z;
      rollT += w.load * w.x;
    }

    // Drivetrain: torque converter + automatic gearbox, rear-wheel drive
    const driveTorque = this.drivetrain(h);

    // Tires
    let fxW = 0;
    let fzW = 0;
    let yawT = 0;
    let longSum = 0;
    let latSum = 0;
    for (const w of this.wheels) {
      const delta = w.front ? this.steer : 0;
      const ws = Math.sin(this.yaw + delta);
      const wc = Math.cos(this.yaw + delta);
      // World offset of the contact point from the center of mass, its velocity
      const ox = cos * w.x + sin * w.z;
      const oz = -sin * w.x + cos * w.z;
      const vx = this.vel.x + this.yawRate * oz;
      const vz = this.vel.y - this.yawRate * ox;
      const Vx = vx * ws + vz * wc; // along the wheel
      const Vy = vx * wc - vz * ws; // toward the wheel's left

      let brakeT = (w.front ? SPEC.brakeFront : SPEC.brakeRear) * this.brake;
      // ABS: release a locking wheel (not the handbrake)
      if (brakeT > 0 && w.slipRatio < -0.18 && Math.abs(Vx) > 3) brakeT *= 0.25;
      if (!w.front && this.handbrake) brakeT += SPEC.handbrake;
      const drive = w.front ? 0 : driveTorque / 2;

      const [Fx, Fy] = this.tireForce(w, Vx, Vy, h, drive, brakeT);
      // To world, applied at the contact point
      const Fwx = Fx * ws + Fy * wc;
      const Fwz = Fx * wc - Fy * ws;
      fxW += Fwx;
      fzW += Fwz;
      yawT += Fwx * oz - Fwz * ox;
      longSum += Fwx * sin + Fwz * cos; // along the car body
      latSum += Fwx * cos - Fwz * sin;  // toward its left
    }

    // Aerodynamic drag and rolling resistance
    const speed = this.vel.length();
    if (speed > 1e-3) {
      const drag = SPEC.drag * speed * speed + SPEC.rolling * m * G * Math.min(1, speed);
      fxW -= (this.vel.x / speed) * drag;
      fzW -= (this.vel.y / speed) * drag;
    }

    // Integrate the body
    this.vel.x += (fxW / m) * h;
    this.vel.y += (fzW / m) * h;
    this.yawRate += (yawT / this.inertia.yaw) * h;
    this.yaw += this.yawRate * h;
    this.position.x += this.vel.x * h;
    this.position.z += this.vel.y * h;

    // Load transfer: tire forces at the ground act below the center of mass
    pitchT += longSum * SPEC.cgHeight;
    rollT += latSum * SPEC.cgHeight - SPEC.antiRoll * this.roll;
    this.velY += (heaveF / m) * h;
    this.pitchRate += (pitchT / this.inertia.pitch) * h;
    this.rollRate += (rollT / this.inertia.roll) * h;
    this.position.y += this.velY * h;
    this.pitch = THREE.MathUtils.clamp(this.pitch + this.pitchRate * h, -0.12, 0.12);
    this.roll = THREE.MathUtils.clamp(this.roll + this.rollRate * h, -0.12, 0.12);
    // Never sink far below the wheels' ground (big steps)
    const highest = Math.max(...this.wheels.map((w) => w.ground));
    if (this.position.y < highest - 0.3) {
      this.position.y = highest - 0.3;
      this.velY = Math.max(0, this.velY);
    }
  }

  // Engine torque at the rear axle (N m), with gear changes
  drivetrain(h) {
    const rear = this.wheels.filter((w) => !w.front);
    const wheelOmega = rear.reduce((s, w) => s + w.omega, 0) / rear.length;
    const ratio = (this.gear > 0 ? SPEC.gears[this.gear - 1] : -SPEC.reverse) * SPEC.finalDrive;
    const wheelRpm = Math.abs((wheelOmega * ratio * 60) / (2 * Math.PI));

    // Torque converter: the engine revs toward stall speed with the throttle
    // and multiplies torque while it slips
    const stall = 2400;
    const target = Math.max(SPEC.idle, wheelRpm, SPEC.idle + (stall - SPEC.idle) * this.throttle);
    this.rpm += (target - this.rpm) * Math.min(1, h * 12);
    const coupling = THREE.MathUtils.clamp(wheelRpm / Math.max(this.rpm, 1), 0, 1);
    const multiply = THREE.MathUtils.lerp(1.9, 1, Math.min(1, coupling / 0.85));

    // Automatic gearbox, from the road speed (wheelspin doesn't make it shift)
    const v = this.speed;
    const roadRpm = (gear) => (Math.abs(v) / this.wheelRadius) * SPEC.gears[gear - 1] * SPEC.finalDrive * (60 / (2 * Math.PI));
    this.shiftTimer = Math.max(0, this.shiftTimer - h);
    if (this.gear > 0 && this.shiftTimer === 0) {
      if (roadRpm(this.gear) > SPEC.shiftUp && this.gear < SPEC.gears.length) {
        this.gear++;
        this.shiftTimer = SPEC.shiftTime;
      } else if (this.gear > 1 && roadRpm(this.gear) < SPEC.shiftDown && roadRpm(this.gear - 1) < SPEC.shiftUp - 600) {
        this.gear--;
        this.shiftTimer = SPEC.shiftTime;
      }
    }

    let engine = this.throttle * torqueAt(this.rpm);
    if (this.rpm > SPEC.redline) engine = 0;  // rev limiter
    if (this.shiftTimer > 0) engine *= 0.3;   // torque cut while shifting
    // Speed limiters
    if (v > SPEC.vmax || v < -SPEC.vmaxReverse) engine = 0;
    // Traction control: less torque while the driven wheels spin
    const spin = Math.max(...rear.map((w) => (this.gear > 0 ? 1 : -1) * w.slipRatio));
    this.tc = THREE.MathUtils.clamp(1 - (spin - SPEC.tcSlip) * 8, 0.15, 1);
    engine *= this.tc;
    if (this.throttle < 0.05) engine = -SPEC.engineBrake * coupling * Math.min(1, this.rpm / 3000);
    return engine * multiply * ratio * SPEC.efficiency;
  }

  // KinetiForge-style tire: returns [Fx, Fy] in the wheel frame and updates
  // the wheel spin
  tireForce(w, Vx, Vy, h, drive, brakeT) {
    const R = this.wheelRadius;
    const I = SPEC.wheelInertia + (w.front ? 0 : 0.6); // rear: + driveline
    if (!w.onGround) {
      w.transient.set(0, 0);
      w.slipRatio = 0;
      wheelSpin(w, I, drive, brakeT, 0, w.omega, h);
      return [0, 0];
    }
    // Slip velocities and transient slip (relaxation lengths)
    const longSlipV = w.omega * R - Vx;
    const latSlipV = -Vy;
    const absVx = Math.max(Math.abs(Vx), Math.abs(w.omega * R), 0.1);
    w.transient.x = (w.transient.x + (longSlipV * h) / SPEC.relaxLong) / (1 + (absVx * h) / SPEC.relaxLong);
    w.transient.y = (w.transient.y + (latSlipV * h) / SPEC.relaxLat) / (1 + (Math.max(Math.abs(Vx), 0.1) * h) / SPEC.relaxLat);
    const kappa = w.transient.x;            // slip ratio
    const alpha = Math.atan(w.transient.y); // slip angle (rad)
    w.slipRatio = longSlipV / Math.max(Math.abs(Vx), Math.abs(w.omega * R), 1);

    // Load-sensitive grip (CalculateAvailableGrip), normalized so that the
    // grip at the static load is mu times that load
    const loadRatio = w.load / w.staticLoad;
    const b = (1 - SPEC.loadSaturation) / (2 + 2 * SPEC.loadSaturation);
    const grip = SPEC.mu * this.gripScale * (w.front ? 1 : SPEC.rearGrip) * ((loadRatio * (1 + b)) / (1 + b * loadRatio)) * w.staticLoad;

    // Constraint forces: what would cancel the slip within this substep,
    // limited by the tire curves and the friction ellipse (combined slip)
    const mEff = w.staticLoad / G;
    const conX = (longSlipV * mEff) / h;
    const conY = (latSlipV * mEff) / h;
    const maxX = grip * curveLong(Math.abs(kappa));
    const maxY = grip * curveLat(Math.abs(alpha));
    let Fx = kappa * conX > 0 ? THREE.MathUtils.clamp(conX, -maxX, maxX) : 0;
    let Fy = alpha * conY > 0 ? THREE.MathUtils.clamp(conY, -maxY, maxY) : 0;
    const e = (Fx / grip) ** 2 + (Fy / grip) ** 2;
    if (e > 1) {
      const s = 1 / Math.sqrt(e);
      Fx *= s;
      Fy *= s;
    }
    wheelSpin(w, I, drive, brakeT, Fx * R, Vx / R, h);
    return [Fx, Fy];
  }

  // --- World collisions ---------------------------------------------------------------
  // Spheres along both sides of the car; on contact, the velocity into the
  // obstacle is removed (with a small bounce) and the rest slowed down.
  collide(world) {
    const fx = Math.sin(this.yaw);
    const fz = Math.cos(this.yaw);
    const r = PROBE_RADIUS;
    const sideOffset = this.halfWidth - r;
    const reach = this.halfLength - r;
    for (const side of [-sideOffset, sideOffset]) {
      for (const along of [-reach, 0, reach]) {
        const cx = fz * side + fx * along;
        const cz = -fx * side + fz * along;
        probe.set(this.position.x + cx, this.position.y + PROBE_HEIGHT, this.position.z + cz);
        const ox = probe.x;
        const oz = probe.z;
        if (!world.pushSphere(probe, r)) continue;
        const px = probe.x - ox;
        const pz = probe.z - oz;
        this.position.x += px;
        this.position.z += pz;
        const len = Math.hypot(px, pz);
        if (len < 1e-6) continue;
        const nx = px / len;
        const nz = pz / len;
        // Velocity of the contact point
        const vx = this.vel.x + this.yawRate * cz;
        const vz = this.vel.y - this.yawRate * cx;
        const vn = vx * nx + vz * nz;
        if (vn < 0) {
          if (-vn > this.impact) this.impactDir.set(-nx, -nz);
          this.impact = Math.max(this.impact, -vn);
          this.wallImpact = Math.max(this.wallImpact, -vn);
          this.vel.x -= 1.25 * vn * nx;
          this.vel.y -= 1.25 * vn * nz;
          this.vel.multiplyScalar(0.92);
          this.yawRate *= 0.6;
        }
      }
    }
  }

  // Contact with another car (traffic): pushed out along (nx, nz) by depth,
  // the velocity into the other car (moving at ovx, ovz) removed, with a bounce
  hitObstacle(nx, nz, depth, ovx = 0, ovz = 0) {
    this.position.x += nx * depth;
    this.position.z += nz * depth;
    const vn = (this.vel.x - ovx) * nx + (this.vel.y - ovz) * nz;
    if (vn < 0) {
      if (-vn > this.impact) this.impactDir.set(-nx, -nz);
      this.impact = Math.max(this.impact, -vn);
      this.vel.x -= 1.3 * vn * nx;
      this.vel.y -= 1.3 * vn * nz;
      this.vel.multiplyScalar(0.85);
      this.yawRate *= 0.5;
    }
    return -vn;
  }

  // --- Visuals -------------------------------------------------------------------------
  updateVisuals(dt) {
    this.group.rotation.y = this.yaw;
    this.body.rotation.set(-this.pitch, 0, this.roll);
    for (const w of this.wheels) {
      w.angle += w.omega * dt;
      w.spin.rotation.x = w.angle;
      // The wheel follows the ground under it, within the suspension travel
      const hard = this.position.y + w.z * this.pitch + w.x * this.roll;
      w.pivot.position.y = w.baseY + THREE.MathUtils.clamp(w.ground - hard, -0.25, 0.12);
    }
    for (const p of this.frontPivots) p.rotation.y = this.steer;
    this.blinkClick = this.blinkers.update(dt, this.steer, this.yawRate);
    const braking = this.brake > 0.1 || (this.handbrake && Math.abs(this.speed) > 0.5);
    if (this.tailMat) this.tailMat.emissiveIntensity = braking ? 2.5 : 0.6;
    if (this.lights) {
      for (const l of this.lights.brake) l.visible = braking;
      for (const l of this.lights.reverse) l.visible = this.gear < 0;
    }
  }
}

function torqueAt(rpm) {
  const c = SPEC.torque;
  if (rpm <= c[0][0]) return c[0][1];
  for (let i = 1; i < c.length; i++) {
    if (rpm <= c[i][0]) {
      const t = (rpm - c[i - 1][0]) / (c[i][0] - c[i - 1][0]);
      return c[i - 1][1] + (c[i][1] - c[i - 1][1]) * t;
    }
  }
  return c[c.length - 1][1];
}

// Wheel spin, after KinetiForge's WheelAcceleration: the friction torque may
// not flip the wheel's rotation relative to the ground, and the brake torque
// stops the wheel at zero instead of spinning it backward.
function wheelSpin(w, I, drive, brake, frictionTorque, groundOmega, h) {
  const slip = w.omega - groundOmega;
  const maxFriction = Math.abs((slip * I) / h + drive);
  const friction = THREE.MathUtils.clamp(frictionTorque, -maxFriction, maxFriction);
  const excess = THREE.MathUtils.clamp(frictionTorque - friction, -brake, brake);
  w.omega += (h / I) * (drive - friction);
  const sign = Math.sign(w.omega);
  w.omega += (h / I) * (brake * -sign - excess);
  if (sign * w.omega <= 0 && brake > 1e-3) w.omega = 0; // locked
}

// Controls for a car driven by the game (police, missions): looks like the
// keyboard to Car.readInputs. ahead: -1..1 (W/S), steer: -1..1 (left > 0)
export class AIDriver {
  constructor() {
    this.ahead = 0;
    this.steer = 0;
    this.handbrake = false;
  }

  axis(negative, positive) {
    if (positive === KEYS.forward) return this.ahead;
    if (positive === KEYS.left) return this.steer;
    return 0;
  }

  down(code) {
    return code === 'Space' && this.handbrake;
  }
}
