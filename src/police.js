import * as THREE from 'three';
import { routeAim } from './route.js';

// Wanted level, after OVERDRIVE CITY's police.js (MIT, Copyright (c) 2026
// appleweiping): crimes add "heat" (capped per second); every 20 heat is one
// more star (5 max). Heat only goes down once no officer has seen the player
// for a few seconds (rays against the city), so escaping means hiding, not
// waiting. Escalation by stars: officers on foot, then police cars that
// drive to the player along the road network and, from 3 stars, ram.
//
// After REDRIVER2's cop_ai.c / civ_ai.c (MIT, Copyright (c) 2020 SoapyMan,
// OpenDriver2): police cars patrol among the traffic; officers see around
// them and farther in a cone ahead (wider once a chase is on), and only what
// they see counts as an offence (felony.js). When a chase starts, the
// patrols nearby join in; from 2 stars, roadblocks are set up across the
// road ahead of the player.

const HEAT_STAR = 20;
const HEAT_GAIN_CAP = 40;                      // heat per second at most
const HEAT_DECAY = [0, 2.2, 1.8, 1.5, 1.2, 1.0]; // per second, unseen, by stars
const LOS_GRACE = 4;                           // s unseen before the heat goes down
const FOOT_MAX = [0, 2, 3, 4, 4, 5];
const CARS_MAX = [0, 0, 1, 2, 3, 4];
const BUST_TIME = 1.6;                         // s held by an officer
const BUST_RANGE = 3.4;
const SURVIVAL_PAY = 100;                      // every 30 s at 3 stars or more
const CAR_LEAVE = 380;                         // m: police cars farther away are dropped
const SIREN_RANGE = 120;
// Sight (cop_ai.c UpdateCopSightData): all around, and in a cone ahead
const SIGHT_CALM = { around: 20, ahead: 60, angle: Math.PI / 4 };
const SIGHT_CHASE = { around: 40, ahead: 120, angle: Math.PI / 2 };
const PATROLS = 2;               // police cars driving among the traffic
const PATROL_JOIN = 250;         // m: patrols this close join a chase
const ROADBLOCK_HEAT = 32;       // FELONY_ROADBLOCK_MIN_VALUE (1318 / 4096)
const ROADBLOCK_DELAY = [25, 40]; // s between roadblocks
const ROADBLOCK_AHEAD = 110;     // m ahead of the player
const ROADBLOCK_LEAVE = 300;     // m: roadblocks left behind are removed
export const POLICE_WHITE = '#f2f2ef';

// Red / blue light bar on the roof of a police car (body: the car's body
// group, height: roof height). Returns its two lamp materials.
export function addLightBar(body, height) {
  const red = new THREE.MeshStandardMaterial({ color: '#300', emissive: '#ff1a1a', emissiveIntensity: 0.3 });
  const blue = new THREE.MeshStandardMaterial({ color: '#003', emissive: '#1f4dff', emissiveIntensity: 0.3 });
  const bar = new THREE.Group();
  const frame = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.07, 0.28), new THREE.MeshStandardMaterial({ color: '#1a1a1a' }));
  const left = new THREE.Mesh(new THREE.BoxGeometry(0.45, 0.1, 0.24), red);
  const right = new THREE.Mesh(new THREE.BoxGeometry(0.45, 0.1, 0.24), blue);
  left.position.set(0.27, 0.08, 0);
  right.position.set(-0.27, 0.08, 0);
  bar.add(frame, left, right);
  bar.position.set(0, height, -0.25);
  bar.name = 'lightbar';
  body.add(bar);
  return { red, blue };
}

const eye = new THREE.Vector3();
const dir = new THREE.Vector3();

export class Police {
  // game: { crowd, traffic, world, vehicles, audio, hud, makeCar, removeCar,
  //   player state, addCash, onBusted, missions }
  constructor(game) {
    this.game = game;
    this.heat = 0;
    this.gain = 0;
    this.gainWindow = 0;
    this.unseenT = 0;
    this.bustT = 0;
    this.spawnT = 0;
    this.survivalT = 0;
    this.flashT = 0;
    this.cruisers = []; // { car, ai, path, pathT, stuckT, reverseT, dropped, parked, roadblock }
    this.seen = false;
    this.canSee = false;  // an officer sees the player right now (offences count)
    this.patrolT = 0;
    this.roadblockT = 0;
    this.roadblock = null; // { x, z, cars: [] }
    this.enabled = true;   // off: no police at all (no heat, patrols, chases)
  }

  // Police on or off. Off: everyone goes, the wanted level is cleared and
  // stays at zero.
  setEnabled(on) {
    this.enabled = on;
    if (on) return;
    const g = this.game;
    this.clear();
    for (const h of g.crowd.people) if (h.kind === 'cop') h.remove = true;
    for (const tc of [...(g.traffic?.cars ?? [])]) {
      if (!tc.cop) continue;
      g.traffic.cars.splice(g.traffic.cars.indexOf(tc), 1);
      g.traffic.removeCar(tc);
    }
    this.canSee = false;
    this.seen = false;
    g.crowd.copsShoot = false;
    g.missions?.onEvent('heatChanged', { stars: 0 });
  }

  get stars() {
    return this.heat <= 0 ? 0 : Math.min(5, Math.floor(this.heat / HEAT_STAR) + 1);
  }

  // uncapped: all at once (stealing a police car fills the bar)
  addHeat(amount, uncapped = false) {
    if (!this.enabled) return;
    const room = uncapped ? Infinity : Math.max(0, HEAT_GAIN_CAP - this.gain);
    const applied = Math.min(amount, room);
    if (applied <= 0) return;
    this.gain += applied;
    const before = this.stars;
    const heatBefore = this.heat;
    this.heat = Math.min(100, this.heat + applied);
    this.unseenT = 0; // a fresh crime restarts the cooldown
    // Roadblocks once the wanted level gets high (felony.c NoteFelony)
    if (heatBefore <= ROADBLOCK_HEAT && this.heat > ROADBLOCK_HEAT) this.roadblockT = this.roadblockDelay();
    if (this.stars !== before) {
      this.flashT = 1.2;
      this.game.missions?.onEvent('heatChanged', { stars: this.stars });
      if (this.stars > before) this.game.audio.sirenBlip();
    }
  }

  setStars(n) {
    if (!this.enabled) return;
    this.heat = n > 0 ? n * HEAT_STAR - 1 : 0;
    this.unseenT = 0;
    this.flashT = 1.2;
  }

  footCops() {
    return this.game.crowd.people.filter((h) => h.kind === 'cop' && h.state === 'hostile');
  }

  liveCruisers() {
    return this.cruisers.filter((c) => !c.car.wrecked);
  }

  roadblockDelay() {
    return ROADBLOCK_DELAY[0] + Math.random() * (ROADBLOCK_DELAY[1] - ROADBLOCK_DELAY[0]);
  }

  // Does an officer at `from` facing `yaw` (null: looks everywhere) see the
  // player? Around them, or in the cone ahead; walls block the view.
  watches(from, yaw, target, sight) {
    const dx = target.x - from.x;
    const dz = target.z - from.z;
    const d = Math.hypot(dx, dz);
    if (Math.abs(target.y - from.y) > 4 || d > sight.ahead) return false;
    if (d > sight.around && yaw !== null) {
      const off = Math.atan2(Math.sin(Math.atan2(dx, dz) - yaw), Math.cos(Math.atan2(dx, dz) - yaw));
      if (Math.abs(off) > sight.angle) return false;
    }
    return this.sees(from, target, sight.ahead);
  }

  // Every officer: patrols, police cars, roadblocks, on foot
  officerSees(target) {
    const g = this.game;
    const sight = this.stars > 0 ? SIGHT_CHASE : SIGHT_CALM;
    for (const c of g.traffic?.cars ?? []) {
      if (c.cop && this.watches(c.visual.position, c.visual.rotation.y, target, sight)) return true;
    }
    for (const c of this.liveCruisers()) {
      if (c.parked && !c.roadblock) continue;
      if (this.watches(c.car.position, c.roadblock ? null : c.car.yaw, target, c.roadblock ? { ...sight, ahead: sight.around } : sight)) return true;
    }
    for (const h of g.crowd.people) {
      if (h.kind === 'cop' && h.state !== 'down' && this.watches(h.pos, h.yaw, target, sight)) return true;
    }
    return false;
  }

  // Can (x, y, z) see the player's chest?
  sees(from, target, range) {
    const d = from.distanceTo(target);
    if (d > range) return false;
    eye.set(from.x, from.y + 1.5, from.z);
    dir.set(target.x, target.y + 1.2, target.z).sub(eye);
    const len = dir.length();
    const hit = this.game.world.raycast(eye, dir.divideScalar(len), len);
    return hit === null || hit > len - 2;
  }

  update(dt) {
    if (!this.enabled) return;
    const g = this.game;
    const target = g.focus(); // player or player's car position
    const stars = this.stars;

    this.gainWindow += dt;
    if (this.gainWindow >= 1) {
      this.gainWindow = 0;
      this.gain = 0;
    }
    if (this.flashT > 0) this.flashT -= dt;
    g.crowd.copsShoot = stars >= 2;

    // --- Line of sight and cooling down -------------------------------------------
    this.losT = (this.losT ?? 0) - dt;
    if (this.losT <= 0) {
      this.losT = 0.25;
      this.canSee = this.officerSees(target);
      this.seen = this.canSee;
    }
    if (stars > 0) {
      this.unseenT = this.seen ? 0 : this.unseenT + dt;
      if (this.unseenT > LOS_GRACE) {
        this.heat = Math.max(0, this.heat - HEAT_DECAY[stars] * dt);
        if (this.heat === 0) {
          this.standDown();
          g.missions?.onEvent('heatChanged', { stars: 0 });
          g.missions?.onEvent('evaded', {});
        }
      }
    }

    // --- Patrols among the traffic; they join a chase -------------------------------
    this.patrolT -= dt;
    if (g.traffic && this.patrolT <= 0) {
      this.patrolT = 3;
      const patrols = g.traffic.cars.filter((c) => c.cop);
      if (stars === 0 && patrols.length < PATROLS) g.traffic.spawn(target, g.patrolLook);
      if (stars > 0) {
        for (const tc of patrols) {
          if (tc.visual.position.distanceTo(target) < PATROL_JOIN) this.join(g.joinChase(tc));
        }
      }
    }

    // --- Roadblocks ------------------------------------------------------------------
    if (this.heat > ROADBLOCK_HEAT && g.driving) {
      this.roadblockT -= dt;
      if (this.roadblockT <= 0) {
        this.roadblockT = this.roadblockDelay();
        if (!this.roadblock) this.createRoadblock();
      }
    }
    if (this.roadblock && Math.hypot(this.roadblock.x - target.x, this.roadblock.z - target.z) > ROADBLOCK_LEAVE) {
      for (const car of this.roadblock.cars) {
        const c = this.cruisers.find((k) => k.car === car);
        if (c) this.drop(c);
      }
      this.roadblock = null;
    }

    // --- Reinforcements by stars ----------------------------------------------------
    this.spawnT -= dt;
    if (stars > 0 && this.spawnT <= 0) {
      this.spawnT = 2.5 + Math.random() * 2.5;
      if (this.footCops().length < FOOT_MAX[stars]) this.spawnFootCop(target);
      if (this.liveCruisers().filter((c) => !c.parked).length < CARS_MAX[stars]) this.spawnCruiser(target);
    }

    // --- Police cars --------------------------------------------------------------------
    for (const c of [...this.cruisers]) {
      const d = c.car.position.distanceTo(target);
      if (c.car === g.car && g.driving) continue; // stolen by the player
      if ((c.car.wrecked || c.parked) && d > 300) {
        this.drop(c);
        continue;
      }
      if (c.car.wrecked || c.parked) continue;
      if (d > CAR_LEAVE) {
        this.drop(c);
        continue;
      }
      this.pursue(c, dt, stars, target);
    }
    this.flashLights(dt);

    // --- Arrest -----------------------------------------------------------------------
    let holding = false;
    if (stars > 0) {
      const slow = g.driving ? Math.abs(g.car.speed) < 1.8 : g.playerSpeed() < 1;
      if (slow) {
        holding = g.crowd.people.some((h) => h.kind === 'cop' && h.state === 'hostile'
          && Math.hypot(h.pos.x - target.x, h.pos.z - target.z) < BUST_RANGE + (g.driving ? 1.5 : 0)
          && Math.abs(h.pos.y - target.y) < 2)
          || this.liveCruisers().some((c) => !c.parked && Math.abs(c.car.speed) < 2
            && c.car.position.distanceTo(target) < BUST_RANGE + 2.5);
      }
    }
    this.bustT = holding ? this.bustT + dt : Math.max(0, this.bustT - dt * 2);
    if (this.bustT >= BUST_TIME) {
      this.bustT = 0;
      g.onBusted();
    }

    // --- Pay for surviving at 3 stars and more -----------------------------------------
    if (stars >= 3) {
      this.survivalT += dt;
      if (this.survivalT >= 30) {
        this.survivalT = 0;
        g.addCash(SURVIVAL_PAY);
        g.hud.toast(`+${SURVIVAL_PAY} DH : toujours en vie à ${stars} ★`);
      }
    } else {
      this.survivalT = 0;
    }

    // Siren of the nearest police car
    let nearest = Infinity;
    for (const c of this.liveCruisers()) if (!c.parked) nearest = Math.min(nearest, c.car.position.distanceTo(target));
    g.audio.siren(nearest < SIREN_RANGE, Math.max(0, 1 - nearest / SIREN_RANGE));
  }

  // --- Spawning -------------------------------------------------------------------------
  spawnFootCop(target) {
    const g = this.game;
    const p = g.crowd.randomWalkPoint(target, 25, 60) ?? g.traffic?.randomRoadPoint(target, 25, 60);
    if (p) g.crowd.spawnHostile(new THREE.Vector3(p.x, p.y ?? g.groundAt(p.x, p.z), p.z), 'cop');
  }

  spawnCruiser(target) {
    const g = this.game;
    if (!g.traffic) return;
    const p = g.traffic.randomRoadPoint(target, 70, 140);
    if (!p) return;
    this.join(g.makePoliceCar(p));
  }

  // A police car joins the chase
  join(car) {
    if (!car) return null;
    const c = { car, path: null, pathT: 0, stuckT: 0, reverseT: 0, dropped: false, ai: car.ai };
    this.cruisers.push(c);
    return c;
  }

  // Police cars across the road ahead of the player (civ_ai.c
  // CreateRoadblock): look for a road straight ahead, then turning a little
  // more to each side, and park a car across every lane
  createRoadblock() {
    const g = this.game;
    if (!g.traffic) return;
    const v = g.focusVelocity();
    const heading = Math.hypot(v.x, v.z) > 2 ? Math.atan2(v.x, v.z) : g.car.yaw;
    const p = g.focus();
    for (let a = 0; a < Math.PI / 2; a += 0.14) {
      for (const turn of a ? [a, -a] : [0]) {
        const x = p.x + Math.sin(heading + turn) * ROADBLOCK_AHEAD;
        const z = p.z + Math.cos(heading + turn) * ROADBLOCK_AHEAD;
        const road = g.traffic.locate(x, z, 0);
        if (!road || road.edge.width < 6 || road.edge.length < 30) continue;
        if (road.along < 12 || road.along > road.edge.length - 12) continue;
        this.placeRoadblock(road, x, z);
        return;
      }
    }
  }

  placeRoadblock(road, x, z) {
    const g = this.game;
    const { tx, tz } = road;
    // Center line point, and across the road (left of a -> b)
    const cx = x + tz * -road.side;
    const cz = z - tx * -road.side;
    const lx = tz;
    const lz = -tx;
    const w = road.edge.width;
    const cars = [];
    const y0 = g.groundAt(cx, cz);
    // Across the road a car takes its length: as many as fit, centered
    const L = 5.2;
    const n = Math.max(1, Math.floor((w + 1) / L));
    for (let k = 0; k < n; k++) {
      const o = (k - (n - 1) / 2) * L;
      const px = cx + lx * o;
      const pz = cz + lz * o;
      const y = g.groundAt(px, pz, y0);
      if (!Number.isFinite(y) || g.world.pushSphere(new THREE.Vector3(px, y + 1, pz), 1.2)) continue;
      g.traffic.clearAround?.(px, pz, 7);
      const yaw = Math.atan2(lx, lz) + (Math.random() - 0.5) * 0.35;
      const car = g.makePoliceCar({ x: px, z: pz, yaw }, 0);
      if (!car) continue;
      const c = this.join(car);
      c.parked = true;
      c.roadblock = true;
      car.ai.handbrake = true;
      cars.push(car);
    }
    if (!cars.length) return;
    this.roadblock = { x: cx, z: cz, cars };
    // Two officers behind the cars (on the far side from the player)
    const p = g.focus();
    const away = Math.sign((cx - p.x) * tx + (cz - p.z) * tz) || 1;
    for (const o of [-1.5, 1.5]) {
      const q = new THREE.Vector3(cx + tx * away * 4 + lx * o, 0, cz + tz * away * 4 + lz * o);
      q.y = g.groundAt(q.x, q.z, y0);
      if (Number.isFinite(q.y)) g.crowd.spawnHostile(q, 'cop');
    }
  }

  drop(c) {
    this.cruisers.splice(this.cruisers.indexOf(c), 1);
    if (this.game.car !== c.car) this.game.removeCar(c.car);
  }

  // Heat is gone: officers walk away, police cars stop where they are (and
  // can be taken)
  standDown() {
    const g = this.game;
    for (const h of g.crowd.people) {
      if (h.kind === 'cop' && h.state === 'hostile') {
        h.state = 'walk';
        h.keep = false;
        h.aiming = false;
      }
    }
    this.roadblock = null; // its cars stay parked, then go when left behind
    for (const c of this.cruisers) {
      c.parked = true;
      c.ai.ahead = 0;
      c.ai.steer = 0;
      c.ai.handbrake = true;
    }
    g.audio.siren(false, 0);
    this.bustT = 0;
  }

  // Everything gone at once (respawn after WASTED / BUSTED)
  clear() {
    this.heat = 0;
    this.roadblock = null;
    for (const c of [...this.cruisers]) this.drop(c);
    for (const h of this.game.crowd.people) if (h.kind === 'cop') h.remove = true;
    this.game.audio.siren(false, 0);
    this.bustT = 0;
  }

  // --- Driving ----------------------------------------------------------------------------
  // Follows the road route to the player, then goes straight for them; below
  // 3 stars stops next to them (and drops an officer), from 3 stars rams.
  pursue(c, dt, stars, target) {
    const g = this.game;
    const car = c.car;
    const ai = c.ai;
    ai.handbrake = false;
    const lead = g.driving ? 0.6 : 0.2; // aim where the player will be
    const vel = g.focusVelocity();
    const tx = target.x + vel.x * lead;
    const tz = target.z + vel.z * lead;
    const d = Math.hypot(tx - car.position.x, tz - car.position.z);
    const direct = d < 45 && this.sees(car.position, target, 45);

    let aimX = tx;
    let aimZ = tz;
    // Turn coming up (rad): sets the speed
    let bend = 0;
    if (!direct) {
      const aim = routeAim(c, car, g.traffic, target, dt);
      if (aim) {
        aimX = aim.x;
        aimZ = aim.z;
        bend = aim.bend;
      }
    }

    const wantYaw = Math.atan2(aimX - car.position.x, aimZ - car.position.z);
    const dh = Math.atan2(Math.sin(wantYaw - car.yaw), Math.cos(wantYaw - car.yaw));
    const v = car.speed;

    // Stuck against something: back off for a moment
    if (c.reverseT > 0) {
      c.reverseT -= dt;
      ai.ahead = -1;
      ai.steer = -Math.sign(dh);
      return;
    }
    c.stuckT = Math.abs(v) < 1 && ai.ahead > 0 ? c.stuckT + dt : 0;
    if (c.stuckT > 1.5) {
      c.stuckT = 0;
      c.reverseT = 1.4;
      // Stuck again and again out of sight: replaced by a new car
      c.stuck = (c.stuck ?? 0) + 1;
      if (c.stuck >= 3 && d > 50) this.drop(c);
      return;
    }
    if (Math.abs(v) > 8) c.stuck = 0;

    ai.steer = THREE.MathUtils.clamp(dh * 1.8, -1, 1);
    // Slower before turns; stop next to the player below 3 stars
    let wanted = Math.max(6, 24 - Math.max(Math.abs(dh), bend) * 14);
    const ramming = stars >= 3;
    if (ramming && direct) wanted = 30;
    if (!ramming && direct && d < 14) wanted = Math.max(0, (d - 7) * 1.2);
    if (Math.abs(dh) > 2.2 && d < 25) {
      // Target behind: reverse-turn
      ai.ahead = -1;
      ai.steer = -Math.sign(dh);
      return;
    }
    ai.ahead = v < wanted - 1 ? 1 : v > wanted + 2 ? -1 : 0;
    ai.handbrake = Math.abs(dh) > 1.1 && v > 12;

    // Pulled up next to the player: an officer gets out
    if (!ramming && direct && d < 10 && Math.abs(v) < 1 && !c.dropped) {
      c.dropped = true;
      if (this.footCops().length < FOOT_MAX[stars] + 1) {
        const side = car.left.multiplyScalar(car.halfWidth + 0.8);
        const p = car.position.clone().add(side);
        p.y = g.groundAt(p.x, p.z, car.position.y);
        g.crowd.spawnHostile(p, 'cop');
      }
    }
    if (d > 20) c.dropped = false;
  }

  // Red and blue light bars
  flashLights(dt) {
    this.flashTime = (this.flashTime ?? 0) + dt;
    const on = Math.floor(this.flashTime * 6) % 2 === 0;
    for (const c of this.cruisers) {
      const bar = c.car.lightBar;
      if (!bar) continue;
      const active = (!c.parked || c.roadblock) && !c.car.wrecked && this.stars > 0;
      bar.red.emissiveIntensity = active && on ? 6 : 0.3;
      bar.blue.emissiveIntensity = active && !on ? 6 : 0.3;
    }
  }
}
