import * as THREE from 'three';
import { money } from './hud.js';
import { LeadDriver } from './lead.js';

// Missions, after OVERDRIVE CITY's missions.js (MIT, Copyright (c) 2026
// appleweiping). Colored beacons around the player offer ten kinds of jobs,
// generated on the spot from the same pieces: a random point / car /
// character, a timer, the wanted level and a reward that grows with the
// distance (and at night). Money from crimes is "dirty": paid once the
// police have lost track of the player.

const TYPES = {
  courier: { name: 'COURSIER', color: '#f2c230', blurb: 'Livraison chronométrée' },
  multidrop: { name: 'HEURE DE POINTE', color: '#f2953a', blurb: 'Plusieurs livraisons, dans l\'ordre que tu veux' },
  taxi: { name: 'TAXI CLANDESTIN', color: '#30c8f2', blurb: 'Emmène un client à travers la ville' },
  ghost: { name: 'LIVRAISON DISCRÈTE', color: '#b58af2', blurb: 'Livrer sans attirer la police' },
  boost: { name: 'VOL SUR COMMANDE', color: '#7ef29a', blurb: 'Vole la voiture désignée, livre-la intacte' },
  getaway: { name: 'CAVALE', color: '#f25a5a', blurb: 'Tu pars recherché. Disparais.' },
  circuit: { name: 'CIRCUIT URBAIN', color: '#5a8af2', blurb: 'Course contre la montre entre des balises' },
  drift: { name: 'DRIFT', color: '#f25ad0', blurb: 'Fais des dérapages dans la zone' },
  holdout: { name: 'TENIR LE TERRAIN', color: '#ff8844', blurb: 'Tiens le coin de rue contre les vagues' },
  bounty: { name: 'PRIME', color: '#e23c3c', blurb: 'Une cible protégée. Pas de remboursement.' },
  // After REDRIVER2's chase and tail missions (leadai.c)
  chase: { name: 'POURSUITE', color: '#16d6a6', blurb: 'Rattrape la voiture en fuite et arrête-la' },
  tail: { name: 'FILATURE', color: '#c8ccd2', blurb: 'Suis une voiture sans te faire repérer' },
};
const TYPE_KEYS = Object.keys(TYPES);
const MARKERS = 7;
const MARKER_MIN = 60;
const MARKER_MAX = 500;
const MARKER_DROP = 800; // markers left this far behind are moved

const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const irange = (a, b) => a + Math.floor(Math.random() * (b - a + 1));
const pick = (list) => list[Math.floor(Math.random() * list.length)];

// Glowing column marking a job or an objective
function makeBeacon(scene, color, r = 1.8) {
  const g = new THREE.Group();
  const column = new THREE.Mesh(
    new THREE.CylinderGeometry(r, r, 30, 24, 1, true),
    new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.45, side: THREE.DoubleSide, depthWrite: false, fog: false, toneMapped: false }),
  );
  column.position.y = 15;
  const ring = new THREE.Mesh(
    new THREE.TorusGeometry(r, 0.12, 8, 32).rotateX(Math.PI / 2),
    new THREE.MeshBasicMaterial({ color, fog: false, toneMapped: false }),
  );
  ring.position.y = 0.25;
  g.add(column, ring);
  g.ring = ring;
  scene.add(g);
  return g;
}

function zoneRing(scene, color, x, y, z, r) {
  const ring = new THREE.Mesh(
    new THREE.TorusGeometry(r, 0.35, 8, 64).rotateX(Math.PI / 2),
    new THREE.MeshBasicMaterial({ color }),
  );
  ring.position.set(x, y + 0.3, z);
  scene.add(ring);
  return ring;
}

export class Missions {
  // game: { scene, crowd, traffic, police, hud, audio, focus(), driving, car,
  //   addCash, pendingCash, isNight(), groundAt(x, z), carOf(trafficCar),
//   makeMissionCar(roadPoint) }
  constructor(game) {
    this.game = game;
    this.markers = [];
    this.active = null;
    this.completed = 0;
    this.time = 0;
  }

  get busy() {
    return !!this.active;
  }

  refillMarkers() {
    const g = this.game;
    const me = g.focus();
    for (const m of [...this.markers]) {
      if (dist(m, me) > MARKER_DROP) this.removeMarker(m);
    }
    for (let tries = 0; this.markers.length < MARKERS && tries < 4; tries++) {
      const p = g.crowd.randomWalkPoint(me, MARKER_MIN, MARKER_MAX);
      if (!p || this.markers.some((m) => dist(m, p) < 70)) continue;
      // Each kind of job at most twice on the map
      const counts = Object.fromEntries(TYPE_KEYS.map((k) => [k, this.markers.filter((m) => m.type === k).length]));
      const type = pick(TYPE_KEYS.filter((k) => counts[k] < 2));
      const mesh = makeBeacon(g.scene, TYPES[type].color);
      mesh.position.copy(p);
      this.markers.push({ x: p.x, y: p.y, z: p.z, type, mesh });
    }
  }

  removeMarker(m) {
    this.markers.splice(this.markers.indexOf(m), 1);
    this.game.scene.remove(m.mesh);
  }

  // Hint shown at the bottom of the screen ('' for none)
  hint() {
    if (this.active) return '';
    const me = this.game.focus();
    const near = this.markers.find((m) => dist(m, me) < 26);
    if (near) return `${TYPES[near.type].name} : ${TYPES[near.type].blurb}`;
    return '';
  }

  update(dt) {
    const g = this.game;
    // désactivées (outils de test : game.missions.disabled = true) : ni balises ni mission en cours
    if (this.disabled) {
      for (const m of [...this.markers]) this.removeMarker(m);
      this.active = null;
      return;
    }
    this.time += dt;
    this.refillMarkers();
    for (const m of this.markers) {
      m.mesh.rotation.y = this.time;
      m.mesh.ring.position.y = 0.25 + Math.sin(this.time * 2 + m.x) * 0.15;
    }
    if (!this.active) {
      const me = g.focus();
      const m = this.markers.find((k) => dist(k, me) < 3.5 && Math.abs(k.y - me.y) < 3);
      if (m) this.start(m);
      return;
    }
    const a = this.active;
    if (a.timeLimit != null) {
      a.timer -= dt;
      if (a.timer <= 0) return this.fail('Temps écoulé');
    }
    a.update(dt);
  }

  start(marker) {
    const g = this.game;
    this.removeMarker(marker);
    const job = this[`gen_${marker.type}`](marker);
    if (!job) return;
    this.active = job;
    job.type = marker.type;
    g.audio.ding();
    g.hud.toast(`${TYPES[marker.type].name} : c'est parti`);
  }

  // --- Rewards ------------------------------------------------------------------------
  nightMult() {
    return this.game.isNight() ? 1.2 : 1;
  }

  objective(text, frac = null) {
    const a = this.active;
    this.game.hud.objective(TYPES[a.type].name, text, a.timeLimit != null ? a.timer / a.timeLimit : frac);
  }

  complete(reward, { bank = false } = {}) {
    const g = this.game;
    reward = Math.round(reward);
    this.cleanup();
    this.completed++;
    if (bank && g.police.stars > 0) {
      g.pendingCash += reward;
      g.hud.banner('passed', 'TRAVAIL FAIT', `${money(reward)} quand tu auras semé la police`);
    } else {
      g.addCash(reward);
      g.hud.banner('passed', 'MISSION RÉUSSIE', `+${money(reward)}`);
    }
    g.audio.jingle();
  }

  fail(why) {
    if (!this.active) return;
    this.cleanup();
    this.game.hud.banner('failed', 'MISSION ÉCHOUÉE', why);
    this.game.audio.fail();
  }

  cleanup() {
    const a = this.active;
    if (!a) return;
    a.cleanup?.();
    this.game.hud.objective(null);
    this.active = null;
  }

  onEvent(name, data) {
    const g = this.game;
    if (name === 'evaded' && g.pendingCash > 0) {
      const p = g.pendingCash;
      g.pendingCash = 0;
      g.addCash(p);
      g.hud.toast(`Police semée : ${money(p)} encaissés`);
    }
    this.active?.onEvent?.(name, data);
  }

  // Minimap marks: [{ x, z, color, ring }]
  blips() {
    const out = this.markers.map((m) => ({ x: m.x, z: m.z, color: TYPES[m.type].color }));
    if (this.active?.blips) out.push(...this.active.blips());
    return out;
  }

  // --- Shared pieces ------------------------------------------------------------------
  beacon(color, p, r) {
    const b = makeBeacon(this.game.scene, color, r ?? 1.6);
    b.position.set(p.x, p.y ?? this.game.groundAt(p.x, p.z), p.z);
    return b;
  }

  walkPoint(from, min, max) {
    return this.game.crowd.randomWalkPoint(from, min, max)
      ?? this.game.crowd.randomWalkPoint(from, min * 0.5, max);
  }

  // One destination; arrive (maybe stopped)
  pointRunner({ marker, color, min, max, arriveR = 4.5, needStopped = false }) {
    const g = this.game;
    const dest = this.walkPoint(marker, min, max);
    if (!dest) return null;
    const beam = this.beacon(color, dest);
    return {
      dest,
      dist: dist(marker, dest),
      arrived() {
        if (dist(dest, g.focus()) > arriveR) return false;
        return !needStopped || !g.driving || Math.abs(g.car.speed) < 2;
      },
      cleanup: () => g.scene.remove(beam),
      blips: () => [{ x: dest.x, z: dest.z, color: '#ffffff', ring: true }],
    };
  }

  // --- The jobs -----------------------------------------------------------------------
  gen_courier(marker) {
    const g = this.game;
    const run = this.pointRunner({ marker, color: TYPES.courier.color, min: 220, max: 520 });
    if (!run) return null;
    const timeLimit = run.dist / 11 + 20;
    return {
      ...run, timeLimit, timer: timeLimit,
      update: () => {
        this.objective(`Livre le colis : ${Math.round(dist(run.dest, g.focus()))} m`);
        if (run.arrived()) this.complete((70 + run.dist * 0.5) * this.nightMult());
      },
    };
  }

  gen_multidrop(marker) {
    const g = this.game;
    const n = irange(3, 5);
    const drops = [];
    let prev = marker;
    let total = 0;
    for (let i = 0; i < n; i++) {
      const p = this.walkPoint(prev, 130, 300);
      if (!p) break;
      drops.push({ x: p.x, y: p.y, z: p.z, beam: this.beacon(TYPES.multidrop.color, p) });
      total += dist(prev, p);
      prev = p;
    }
    if (!drops.length) return null;
    const count = drops.length;
    const timeLimit = total / 9.5 + 25;
    return {
      timeLimit, timer: timeLimit,
      update: () => {
        for (const d of [...drops]) {
          if (dist(d, g.focus()) < 5) {
            g.scene.remove(d.beam);
            drops.splice(drops.indexOf(d), 1);
            g.audio.ding();
            if (drops.length) g.hud.toast(`Livré : encore ${drops.length}`);
          }
        }
        this.objective(`${drops.length} colis à livrer, dans l'ordre que tu veux`);
        if (!drops.length) this.complete((count * 65 + total * 0.35) * this.nightMult());
      },
      cleanup: () => drops.forEach((d) => g.scene.remove(d.beam)),
      blips: () => drops.map((d) => ({ x: d.x, z: d.z, color: '#ffffff', ring: true })),
    };
  }

  gen_taxi(marker) {
    const g = this.game;
    const fare = g.crowd.spawnVIP(new THREE.Vector3(marker.x + 1, marker.y, marker.z + 1));
    if (!fare) return null;
    fare.wait = 1e9; // waits for the cab
    const run = this.pointRunner({ marker, color: TYPES.taxi.color, min: 180, max: 420, needStopped: true, arriveR: 6 });
    if (!run) {
      fare.remove = true;
      return null;
    }
    const timeLimit = run.dist / 9 + 35;
    let aboard = false;
    const job = {
      ...run, timeLimit, timer: timeLimit,
      update: () => {
        if (fare.state === 'down') return this.fail('Le client est à terre');
        if (!aboard) {
          this.objective('Prends le client : arrête-toi à côté de lui, en voiture');
          if (g.driving && Math.abs(g.car.speed) < 2 && dist(fare.pos, g.focus()) < 7) {
            aboard = true;
            fare.remove = true;
            g.audio.ding();
          }
          return;
        }
        this.objective(`Dépose le client : ${Math.round(dist(run.dest, g.focus()))} m`);
        if (g.driving && run.arrived()) {
          const tip = 1 + (job.timer / timeLimit) * 0.8;
          this.complete((60 + run.dist * 0.4) * tip);
        }
      },
      cleanup: () => {
        run.cleanup();
        if (!aboard) fare.wait = 0;
        fare.keep = false;
      },
      blips: () => (aboard ? run.blips() : [{ x: fare.pos.x, z: fare.pos.z, color: TYPES.taxi.color, ring: true }]),
    };
    return job;
  }

  gen_ghost(marker) {
    const g = this.game;
    const run = this.pointRunner({ marker, color: TYPES.ghost.color, min: 300, max: 620 });
    if (!run) return null;
    let maxStars = g.police.stars;
    return {
      ...run,
      update: () => {
        maxStars = Math.max(maxStars, g.police.stars);
        if (maxStars >= 3) return this.fail('Beaucoup trop bruyant');
        const mult = maxStars === 0 ? 2 : maxStars === 1 ? 1 : 0.5;
        this.objective(`Livre sans te faire remarquer : 0 ★ paie double (×${mult})`);
        if (run.arrived()) this.complete((110 + run.dist * 0.45) * mult);
      },
    };
  }

  gen_boost(marker) {
    const g = this.game;
    if (!g.traffic) return null;
    const p = g.traffic.randomRoadPoint(marker, 150, 350);
    if (!p) return null;
    const tc = g.traffic.spawnAt(p);
    const garage = g.traffic.randomRoadPoint(p, 250, 600) ?? this.walkPoint(p, 250, 600);
    if (!garage) return null;
    const beam = this.beacon(TYPES.boost.color, garage, 3);
    const hp0 = 100;
    let stolen = false;
    const car = () => g.carOf(tc);
    return {
      update: () => {
        const c = car();
        if (c?.wrecked) return this.fail('La marchandise est en miettes');
        if (!stolen) {
          this.objective('Vole la voiture désignée, sans l\'abîmer');
          if (c && g.driving && g.car === c) {
            stolen = true;
            g.audio.ding();
          }
          return;
        }
        if (!g.driving || g.car !== c) this.objective('Remonte dans la voiture désignée');
        else this.objective(`Livre-la : ${Math.round(dist(garage, g.focus()))} m · état ${Math.round((c.hp / hp0) * 100)} %`);
        if (g.driving && g.car === c && dist(garage, g.focus()) < 7 && Math.abs(c.speed) < 2) {
          const condition = Math.max(0.3, c.hp / hp0);
          this.complete((240 + dist(p, garage) * 0.3) * condition, { bank: true });
        }
      },
      cleanup: () => {
        g.scene.remove(beam);
        tc.keep = false;
      },
      blips: () => {
        if (stolen) return [{ x: garage.x, z: garage.z, color: '#ffffff', ring: true }];
        const pos = car()?.position ?? tc.visual.position;
        return [{ x: pos.x, z: pos.z, color: TYPES.boost.color, ring: true }];
      },
    };
  }

  gen_getaway(marker) {
    const g = this.game;
    const stars = irange(2, 4);
    g.police.setStars(stars);
    const safe = this.walkPoint(marker, 350, 650);
    if (!safe) return null;
    const beam = this.beacon(TYPES.getaway.color, safe);
    beam.visible = false;
    return {
      update: () => {
        beam.visible = g.police.stars === 0;
        if (g.police.stars > 0) {
          this.objective(`Sème la police (${g.police.stars} ★), puis va à la planque`);
        } else {
          this.objective(`Plus personne ne te suit. Va à la planque : ${Math.round(dist(safe, g.focus()))} m`);
          if (dist(safe, g.focus()) < 4.5) this.complete(150 * stars ** 1.5 + dist(marker, safe) * 0.2);
        }
      },
      cleanup: () => g.scene.remove(beam),
      blips: () => (g.police.stars === 0 ? [{ x: safe.x, z: safe.z, color: '#ffffff', ring: true }] : []),
    };
  }

  gen_circuit(marker) {
    const g = this.game;
    if (!g.traffic) return null;
    // Random walk over the junctions of the road network
    let cur = g.traffic.nearestNode(marker.x, marker.z);
    if (cur < 0) return null;
    const N = g.traffic.nodes;
    const K = irange(6, 9);
    const cps = [];
    let prev = -1;
    let pathLen = 0;
    let at = N[cur];
    for (let i = 0; i < K; i++) {
      // Skip short hops: next junction at least 40 m away
      let hop = 0;
      let next = cur;
      let back = prev;
      do {
        const options = g.traffic.neighbors(next).filter((o) => o.node !== back);
        const o = options.length ? pick(options) : g.traffic.neighbors(next)[0];
        if (!o) break;
        back = next;
        next = o.node;
        hop += o.edge.length;
      } while (hop < 40);
      if (next === cur) break;
      prev = back;
      cur = next;
      const n = N[cur];
      pathLen += hop;
      at = n;
      const beam = this.beacon(TYPES.circuit.color, { x: n.x, z: n.z }, 4);
      beam.visible = i === 0;
      cps.push({ x: n.x, z: n.z, beam });
    }
    if (cps.length < 3) {
      cps.forEach((c) => g.scene.remove(c.beam));
      return null;
    }
    const count = cps.length;
    const par = pathLen / 13 + count * 1.3;
    const timeLimit = par * 1.25;
    const job = {
      timeLimit, timer: timeLimit,
      update: () => {
        const cp = cps[0];
        if (!cp) return;
        this.objective(`Balise ${count - cps.length + 1}/${count} : or en moins de ${Math.round(par * 0.85)} s`);
        if (dist(cp, g.focus()) < 8) {
          g.scene.remove(cp.beam);
          cps.shift();
          g.audio.ding();
          if (cps.length) {
            cps[0].beam.visible = true;
            return;
          }
          const used = timeLimit - job.timer;
          const mult = used < par * 0.85 ? 2.2 : used < par ? 1.5 : 1;
          const medal = mult === 2.2 ? 'OR' : mult === 1.5 ? 'ARGENT' : 'BRONZE';
          g.hud.toast(`${medal} : ${used.toFixed(1)} s`);
          this.complete(pathLen * 0.4 * mult);
        }
      },
      cleanup: () => cps.forEach((c) => g.scene.remove(c.beam)),
      blips: () => (cps[0] ? [{ x: cps[0].x, z: cps[0].z, color: '#ffffff', ring: true }] : []),
    };
    return job;
  }

  gen_drift(marker) {
    const g = this.game;
    const zoneR = 34;
    const target = 1000 + irange(0, 600);
    const ring = zoneRing(g.scene, TYPES.drift.color, marker.x, marker.y, marker.z, zoneR);
    const timeLimit = 75;
    let score = 0;
    let combo = 1;
    let comboT = 0;
    return {
      timeLimit, timer: timeLimit,
      update: (dt) => {
        const c = g.driving ? g.car : null;
        const inZone = dist(marker, g.focus()) < zoneR;
        const lat = c ? Math.abs(c.lateral) : 0;
        if (c && inZone && lat > 2.5 && Math.abs(c.speed) > 5) {
          score += lat * Math.abs(c.speed) * dt * 0.45 * combo;
          comboT = 2;
          combo = Math.min(3, combo + dt * 0.35);
        } else {
          comboT -= dt;
          if (comboT <= 0) combo = 1;
        }
        this.objective(c ? `Score ${Math.round(score)}/${target} · combo ×${combo.toFixed(1)} (frein à main : Espace)`
          : 'Il te faut une voiture pour drifter', Math.min(1, score / target));
        if (score >= target) this.complete(180 * Math.min(2.5, score / target) * this.nightMult());
      },
      onEvent: (name) => {
        if (name === 'carDamaged') combo = 1;
      },
      cleanup: () => g.scene.remove(ring),
      blips: () => [{ x: marker.x, z: marker.z, color: TYPES.drift.color, ring: true }],
    };
  }

  gen_holdout(marker) {
    const g = this.game;
    const zoneR = 26;
    const waves = irange(3, 4);
    const ring = zoneRing(g.scene, TYPES.holdout.color, marker.x, marker.y, marker.z, zoneR);
    let wave = 0;
    let goons = [];
    let between = 3;
    let outT = 0;
    let total = 0;
    return {
      update: (dt) => {
        goons = goons.filter((h) => h.state !== 'down' && !h.remove);
        if (!goons.length) {
          if (wave >= waves) return this.complete(140 * waves + 32 * total, { bank: true });
          between -= dt;
          this.objective(`Vague ${wave + 1}/${waves} en approche…`);
          if (between <= 0) {
            wave++;
            between = 4;
            const n = 1 + wave;
            for (let i = 0; i < n; i++) {
              const p = g.crowd.randomWalkPoint(marker, zoneR + 4, zoneR + 25);
              if (!p) continue;
              const h = g.crowd.spawnHostile(p, 'gang');
              if (h) goons.push(h);
            }
            total += goons.length;
          }
          return;
        }
        const inZone = dist(marker, g.focus()) < zoneR;
        outT = inZone ? 0 : outT + dt;
        if (outT > 10) return this.fail('Tu as abandonné le terrain');
        this.objective(`Vague ${wave}/${waves} : encore ${goons.length}` + (inZone ? '' : ` · REVIENS (${Math.ceil(10 - outT)})`));
      },
      cleanup: () => {
        g.scene.remove(ring);
        goons.forEach((h) => { h.remove = true; });
      },
      blips: () => [
        { x: marker.x, z: marker.z, color: TYPES.holdout.color, ring: true },
        ...goons.map((h) => ({ x: h.pos.x, z: h.pos.z, color: '#e23c3c' })),
      ],
    };
  }

  // Car driven by a LeadDriver for chase / tail jobs
  leadCar(from, min, max, mode, to = null) {
    const g = this.game;
    if (!g.traffic) return null;
    const p = g.traffic.randomRoadPoint(from, min, max);
    const car = p && g.makeMissionCar(p);
    if (!car) return null;
    car.target = true;
    return { car, driver: new LeadDriver(car, g, mode, to) };
  }

  gen_chase(marker) {
    const g = this.game;
    const lead = this.leadCar(marker, 60, 140, 'flee');
    if (!lead) return null;
    const { car, driver } = lead;
    let stoppedT = 0;
    let lostT = 0;
    let started = false;
    const timeLimit = 150;
    return {
      timeLimit, timer: timeLimit,
      update: (dt) => {
        const d = car.position.distanceTo(g.focus());
        if (car.wrecked) return this.complete(450 * this.nightMult());
        // It waits until it sees you coming, then runs
        if (!started && d < 70) started = true;
        if (started) driver.update(dt);
        else car.ai.handbrake = true;
        // Boxed in: stopped with the player right there
        stoppedT = started && Math.abs(car.speed) < 1 && g.driving && d < 10 ? stoppedT + dt : 0;
        if (stoppedT > 3) return this.complete(350 * this.nightMult());
        lostT = d > 300 ? lostT + dt : 0;
        if (lostT > 8) return this.fail('Elle t\'a semé');
        this.objective(started
          ? `Détruis-la ou bloque-la (3 s) : ${Math.round(d)} m${stoppedT > 0 ? ` · ${Math.ceil(3 - stoppedT)}` : ''}`
          : `Va trouver la voiture : ${Math.round(d)} m`);
      },
      cleanup: () => { car.ai = null; car.target = false; },
      blips: () => [{ x: car.position.x, z: car.position.z, color: TYPES.chase.color, ring: true }],
    };
  }

  gen_tail(marker) {
    const g = this.game;
    if (!g.traffic) return null;
    const lead = this.leadCar(marker, 40, 90, 'cruise');
    if (!lead) return null;
    const { car, driver } = lead;
    const dest = g.traffic.randomRoadPoint(car.position, 600, 900);
    if (!dest) {
      g.removeCar(car);
      return null;
    }
    driver.to = dest;
    let closeT = 0;
    let lostT = 0;
    const length = car.position.distanceTo(new THREE.Vector3(dest.x, car.position.y, dest.z));
    return {
      update: (dt) => {
        if (car.wrecked) return this.fail('La cible est détruite');
        driver.update(dt);
        const d = car.position.distanceTo(g.focus());
        // Too close for too long: spotted. Too far: lost.
        closeT = d < 18 ? closeT + dt : Math.max(0, closeT - dt);
        if (closeT > 3) {
          driver.mode = 'flee';
          return this.fail('Il t\'a repéré');
        }
        lostT = d > 140 ? lostT + dt : 0;
        if (lostT > 10) return this.fail('Tu l\'as perdu');
        if (driver.arrived && d < 140) return this.complete((200 + length * 0.3) * this.nightMult());
        const warn = closeT > 0.5 ? ' · TROP PRÈS' : lostT > 0 ? ` · TROP LOIN (${Math.ceil(10 - lostT)})` : '';
        this.objective(`Suis-la sans te faire repérer (20 à 140 m) : ${Math.round(d)} m${warn}`);
      },
      cleanup: () => {
        if (driver.mode !== 'flee') car.ai = null;
        car.target = false;
      },
      blips: () => [{ x: car.position.x, z: car.position.z, color: TYPES.tail.color, ring: true }],
    };
  }

  gen_bounty(marker) {
    const g = this.game;
    const p = this.walkPoint(marker, 220, 520);
    if (!p) return null;
    const target = g.crowd.spawnVIP(p);
    if (!target) return null;
    target.wait = 1e9; // stands there
    const nGuards = irange(2, 3);
    const guards = [];
    for (let i = 0; i < nGuards; i++) {
      const q = new THREE.Vector3(p.x + Math.cos(i * 2.1) * 2.5, 0, p.z + Math.sin(i * 2.1) * 2.5);
      q.y = g.groundAt(q.x, q.z, p.y);
      const h = g.crowd.spawnGuard(Number.isFinite(q.y) ? q : p.clone());
      if (h) guards.push(h);
    }
    let provoked = false;
    const provoke = () => {
      if (provoked) return;
      provoked = true;
      guards.forEach((h) => g.crowd.provoke(h));
      target.wait = 0;
      g.crowd.scare(target, g.focus(), 30);
    };
    return {
      update: () => {
        if (target.state === 'down') return this.complete(300 + nGuards * 70, { bank: true });
        if (target.remove || dist(target.pos, g.focus()) > 700) return this.fail('Cible perdue');
        if (dist(target.pos, g.focus()) < 26) provoke();
        this.objective(`Élimine la cible : ${nGuards} gardes du corps`);
      },
      onEvent: (name, data) => {
        if (name === 'shotPerson' && (data.person === target || guards.includes(data.person))) provoke();
      },
      cleanup: () => {
        target.keep = false;
        target.wait = 0;
        guards.forEach((h) => { h.remove = true; });
      },
      blips: () => [{ x: target.pos.x, z: target.pos.z, color: TYPES.bounty.color, ring: true }],
    };
  }
}
