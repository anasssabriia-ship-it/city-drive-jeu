import * as THREE from 'three';
import { routeAim } from './route.js';

// Driver of a mission car, after REDRIVER2's leadai.c (MIT, Copyright (c)
// 2020 SoapyMan, OpenDriver2): drives the car (car.ai, an AIDriver) along
// road routes.
//   'flee':   heads for a point ~400 m away, away from the player, then the
//             next one; faster when the player is close (chase missions)
//   'cruise': drives calmly to a fixed destination (tail missions)

const FLEE_RANGE = 400;
const PANIC = 35;          // m: the player this close makes it floor it

export class LeadDriver {
  // game: { traffic, focus() }; to: destination for 'cruise'
  constructor(car, game, mode, to = null) {
    this.car = car;
    this.game = game;
    this.mode = mode;
    this.to = to;
    this.route = {};
    this.stuckT = 0;
    this.reverseT = 0;
    this.arrived = false;
    this.left = Infinity;
  }

  // Next place to flee to: a road ~400 m away, roughly away from the player
  pickEscape() {
    const { car, game } = this;
    const p = game.focus();
    const away = Math.atan2(car.position.x - p.x, car.position.z - p.z);
    for (let i = 0; i < 20; i++) {
      const a = away + (Math.random() - 0.5) * 2.1;
      const n = game.traffic.nearestNode(car.position.x + Math.sin(a) * FLEE_RANGE, car.position.z + Math.cos(a) * FLEE_RANGE);
      if (n < 0) continue;
      const N = game.traffic.nodes[n];
      this.to = { x: N.x, z: N.z };
      this.route = {};
      return;
    }
  }

  update(dt) {
    const { car, game } = this;
    const ai = car.ai;
    if (!ai || car.wrecked) return;
    if (this.mode === 'flee' && (!this.to || this.left < 40)) this.pickEscape();
    if (!this.to) return;
    const aim = routeAim(this.route, car, game.traffic, this.to, dt, 8);
    if (!aim) {
      ai.ahead = 0;
      if (this.mode === 'flee') this.to = null;
      return;
    }
    this.left = aim.left;
    if (this.mode === 'cruise' && aim.left < 15) {
      this.arrived = true;
      ai.ahead = Math.abs(car.speed) > 1 ? -1 : 0;
      ai.handbrake = Math.abs(car.speed) < 1;
      return;
    }

    const dh = Math.atan2(Math.sin(Math.atan2(aim.x - car.position.x, aim.z - car.position.z) - car.yaw),
      Math.cos(Math.atan2(aim.x - car.position.x, aim.z - car.position.z) - car.yaw));
    const v = car.speed;
    // Stuck: back off for a moment
    if (this.reverseT > 0) {
      this.reverseT -= dt;
      ai.ahead = -1;
      ai.steer = -Math.sign(dh);
      ai.handbrake = false;
      return;
    }
    this.stuckT = Math.abs(v) < 1 && ai.ahead > 0 ? this.stuckT + dt : 0;
    if (this.stuckT > 1.5) {
      this.stuckT = 0;
      this.reverseT = 1.2;
      return;
    }

    // Missed a turn (the route is behind): brake, then back up while turning
    if (Math.abs(dh) > 1.9) {
      ai.ahead = -1;
      ai.steer = -Math.sign(dh);
      ai.handbrake = false;
      return;
    }

    const turn = Math.max(Math.abs(dh), aim.bend);
    let wanted;
    if (this.mode === 'flee') {
      const near = car.position.distanceTo(game.focus()) < PANIC;
      wanted = Math.max(6, (near ? 30 : 25) - turn * 14);
    } else {
      wanted = Math.max(5, 14 - turn * 8);
    }
    ai.steer = THREE.MathUtils.clamp(dh * 1.8, -1, 1);
    ai.ahead = v < wanted - 1 ? 1 : v > wanted + 2 ? -1 : 0;
    ai.handbrake = Math.abs(dh) > 1.1 && v > 12;
  }
}
