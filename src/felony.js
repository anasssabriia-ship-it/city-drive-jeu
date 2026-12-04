import { trafficLightState } from './props.js';

// Driving offences, after REDRIVER2's felony.c (MIT, Copyright (c) 2020
// SoapyMan, OpenDriver2). An offence only counts if an officer sees it
// (police.canSee), except stealing a police car. Each kind has a value while
// the player isn't wanted (enough for a first star) and a smaller one during
// a chase, a time it must last before it counts (wrong way, sliding) and a
// time before it counts again. Values are the game's felony points
// converted to heat (4096 felony = 100 heat), times are its frames at 30 fps.

const f = (felony) => (felony / 4096) * 100;
const s = (frames) => frames / 30;
const OFFENCES = {
  1: { name: 'piétons effrayés', calm: f(659), chase: f(75), lasts: 0, again: 0 },
  2: { name: 'excès de vitesse', calm: f(659), chase: 0, lasts: 0, again: s(128) },
  3: { name: 'feu rouge grillé', calm: f(659), chase: 0, lasts: 0, again: s(64) },
  4: { name: 'collision avec une voiture', calm: f(659), chase: f(659), lasts: 0, again: s(64) },
  5: { name: 'collision avec la police', calm: f(1318), chase: f(659), lasts: 0, again: s(32) },
  6: { name: 'collision contre un bâtiment', calm: f(659), chase: f(659), lasts: 0, again: s(32) },
  7: { name: 'dégradation', calm: f(659), chase: f(25), lasts: 0, again: 0 },
  8: { name: 'sens interdit', calm: f(659), chase: 0, lasts: s(24), again: s(128) },
  9: { name: 'conduite sans phares', calm: f(659), chase: 0, lasts: 0, again: s(256) },
  10: { name: 'conduite dangereuse', calm: f(659), chase: 0, lasts: s(24), again: 0 },
  11: { name: 'vol de voiture de police', calm: f(4096), chase: 0, lasts: 0, again: 0 },
};
export const FELONY = {
  SCARE: 1, SPEEDING: 2, RED_LIGHT: 3, HIT_CAR: 4, HIT_COP: 5, HIT_BUILDING: 6,
  PROPERTY: 7, WRONG_WAY: 8, NO_LIGHTS: 9, RECKLESS: 10, COP_CAR: 11,
};

// Speed limits (km/h): boulevards and other streets. Like the game, the
// police let you go a bit over: x 19/16 on the fastest roads, x 1.5 elsewhere.
const LIMIT_MAJOR = 60 * 19 / 16;
const LIMIT_MINOR = 40 * 1.5;
const JUNCTION = 9;        // m around a junction node
const SLIDE = 4;           // m/s sideways: sliding (reckless driving)

export class Felony {
  // game: { police, traffic, hud, car, driving }
  constructor(game) {
    this.game = game;
    this.held = {};   // s the condition has lasted
    this.wait = {};   // s before it can count again
    this.junction = -1;
  }

  // Offence of the given kind (scale 0..1: how bad)
  note(type, scale = 1) {
    const o = OFFENCES[type];
    const police = this.game.police;
    if ((this.held[type] ?? 0) < o.lasts) return;
    if (!police.canSee && type !== FELONY.COP_CAR) return;
    if ((this.wait[type] ?? 0) > 0) return;
    this.wait[type] = o.again;
    const calm = police.stars === 0;
    const heat = (calm ? o.calm : o.chase) * Math.min(1, scale);
    if (heat <= 0) return;
    police.addHeat(heat, type === FELONY.COP_CAR);
    if (calm && police.stars > 0) this.game.hud.toast(`La police t'a vu : ${o.name}`);
  }

  // Condition that must last (wrong way, sliding)
  hold(type, on, dt) {
    this.held[type] = on ? (this.held[type] ?? 0) + dt : 0;
    if (on) this.note(type);
  }

  // Checks while driving (felony.c CheckPlayerMiscFelonies)
  update(dt, night) {
    for (const k in this.wait) this.wait[k] = Math.max(0, this.wait[k] - dt);
    const g = this.game;
    if (!g.driving || !g.traffic) {
      this.junction = -1;
      return;
    }
    const car = g.car;
    const v = car.speed;
    const kmh = Math.abs(v) * 3.6;
    const road = g.traffic.locate(car.position.x, car.position.z);

    // Red light: entering a junction against the light
    let node = -1;
    if (road) {
      for (const n of [road.edge.a, road.edge.b]) {
        const N = g.traffic.nodes[n];
        if (Math.hypot(N.x - car.position.x, N.z - car.position.z) < JUNCTION) node = n;
      }
    }
    if (node >= 0 && node !== this.junction && Math.abs(v) > 3 && g.traffic.nodeLight(node)) {
      // Same light groups as the traffic: by the direction of travel
      const yaw = v < 0 ? car.yaw + Math.PI : car.yaw;
      const group = Math.abs(Math.cos(yaw)) > 0.707 ? 'A' : 'B';
      if (trafficLightState(group, g.traffic.time) === 'red') this.note(FELONY.RED_LIGHT);
    }
    this.junction = node;

    // Wrong way: against a one-way street, or on the left half of a two-way road
    let wrong = false;
    if (road && node < 0 && Math.abs(v) > 3) {
      const along = Math.sign((car.vel.x * road.tx + car.vel.y * road.tz) || 1); // 1: a -> b
      const e = road.edge;
      if (e.oneway) wrong = e.oneway !== along;
      else if (e.width >= 6) wrong = road.side * along > 0.8;
    }
    this.hold(FELONY.WRONG_WAY, wrong, dt);

    // Reckless driving: sliding
    this.hold(FELONY.RECKLESS, Math.abs(car.lateral) > SLIDE && Math.abs(v) > 5, dt);

    // Speeding
    if (road && kmh > (road.edge.major ? LIMIT_MAJOR : LIMIT_MINOR)) this.note(FELONY.SPEEDING);

    // No lights at night (smashed in: car badly damaged)
    if (night && car.hp < car.maxHp * 0.4) this.note(FELONY.NO_LIGHTS);
  }
}
