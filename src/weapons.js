import * as THREE from 'three';

// Hitscan weapons, after OVERDRIVE CITY's weapons.js (MIT, Copyright (c) 2026
// appleweiping): no bullets, a ray from the camera through the crosshair,
// tested against people (spheres along the body), cars (oriented boxes) and
// the city (BVH), and a tracer from the gun to the impact.

export const WEAPONS = [
  { key: 'fist', name: 'Poings', dmg: 12, interval: 0.42, range: 1.9, spread: 0, auto: false },
  { key: 'pistol', name: 'Pistolet', dmg: 26, interval: 0.34, range: 80, spread: 0.009, auto: false, magazine: 15, reserve: 90, reload: 1.65 },
  { key: 'smg', name: 'Mitraillette', dmg: 11, interval: 0.085, range: 60, spread: 0.025, auto: true, magazine: 30, reserve: 180, reload: 2.15 },
];

const BODY = [[.35,.28,'legs'],[.82,.3,'body'],[1.25,.3,'body'],[1.55,.105,'body'],[1.7,.12,'head']];
const CAR_HEIGHT = 1.45;

const dir = new THREE.Vector3();
const origin = new THREE.Vector3();
const to = new THREE.Vector3();
const muzzle = new THREE.Vector3();
const aimPoint = new THREE.Vector3(), shoulder = new THREE.Vector3();
const right = new THREE.Vector3(), up = new THREE.Vector3();

export function raySphere(o,d,center,radius) {
  const x=center.x-o.x,y=center.y-o.y,z=center.z-o.z;
  const t=x*d.x+y*d.y+z*d.z, discriminant=radius*radius-(x*x+y*y+z*z-t*t);
  if(discriminant<0)return null;
  const front=t-Math.sqrt(discriminant),back=t+Math.sqrt(discriminant);
  return back<0 ? null : Math.max(0,front);
}

// Ray (o, d) against an upright box (center bottom at p, rotated by yaw):
// distance or null
export function rayBox(o, d, p, yaw, hw, height, hl) {
  const c = Math.cos(yaw);
  const s = Math.sin(yaw);
  // World to box frame: x = left, z = forward
  const ox = o.x - p.x;
  const oz = o.z - p.z;
  const lo = [ox * c - oz * s, o.y - p.y, ox * s + oz * c];
  const ld = [d.x * c - d.z * s, d.y, d.x * s + d.z * c];
  const min = [-hw, 0, -hl];
  const max = [hw, height, hl];
  let t0 = 0;
  let t1 = Infinity;
  for (let i = 0; i < 3; i++) {
    if (Math.abs(ld[i]) < 1e-9) {
      if (lo[i] < min[i] || lo[i] > max[i]) return null;
      continue;
    }
    let a = (min[i] - lo[i]) / ld[i];
    let b = (max[i] - lo[i]) / ld[i];
    if (a > b) [a, b] = [b, a];
    t0 = Math.max(t0, a);
    t1 = Math.min(t1, b);
    if (t0 > t1) return null;
  }
  return t0;
}

export class Weapons {
  // game: { camera, player, crowd, vehicles, traffic, world, effects, audio,
  //   police, missions, onPersonHit, damageCar, damageTraffic }
  constructor(game) {
    this.game = game;
    this.current = 0;
    this.cooldown = 0;
    this.ads = false;
    this.readyT = 0;
    this.bloom = 0;
    this.reloadT = 0;
    this.triggerHeld = false;
    this.random = Math.random;
    this.refill();
  }

  get weapon() {
    return WEAPONS[this.current];
  }

  select(i) {
    if (i < 0 || i >= WEAPONS.length || i === this.current) return;
    this.current = i;
    this.reloadT = 0;
    this.game.audio.click();
  }

  cycle(step = 1) {
    this.select((this.current + step + WEAPONS.length) % WEAPONS.length);
  }

  get aiming() {
    return this.equipped && this.ads;
  }

  get equipped() { return this.weapon.key !== 'fist'; }
  get ready() { return this.equipped && (this.ads || this.readyT>0); }
  get ammo() { return this.ammunition[this.current]; }
  get reloading() { return this.reloadT>0; }

  refill() {
    this.ammunition=WEAPONS.map(w=>({clip:w.magazine??0,reserve:w.reserve??0}));
    this.reloadT=0;this.cooldown=0;this.bloom=0;
  }

  holster() { this.ads=false;this.readyT=0;this.reloadT=0;this.triggerHeld=false; }

  reload() {
    if(!this.equipped || this.reloading || this.ammo.clip===this.weapon.magazine || !this.ammo.reserve)return false;
    this.reloadT=this.weapon.reload;
    this.game.audio.reload?.();
    return true;
  }

  // fire: trigger state this frame { pressed, held }
  update(dt, trigger, onFoot) {
    this.cooldown -= dt;
    this.readyT=Math.max(0,this.readyT-dt);this.bloom*=Math.exp(-5*dt);
    this.punchT = Math.max(0, (this.punchT ?? 0) - dt);
    if(!onFoot) { this.holster();this.cooldown=Math.max(0,this.cooldown);return; }
    if(this.reloadT>0) {
      this.reloadT=Math.max(0,this.reloadT-dt);
      if(!this.reloadT) {
        const rounds=Math.min(this.weapon.magazine-this.ammo.clip,this.ammo.reserve);
        this.ammo.clip+=rounds;this.ammo.reserve-=rounds;
      }
      this.triggerHeld=trigger.held;return;
    }
    const want = this.weapon.auto ? trigger.held : trigger.pressed;
    if(!this.triggerHeld) this.cooldown=Math.max(0,this.cooldown);
    const sprinting=this.game.player.running && this.game.player.speed>2.2;
    let shots=0;
    while (want && !sprinting && this.cooldown <= 0 && shots<3) {
      if(this.equipped && !this.ammo.clip) { this.reload();break; }
      this.cooldown += this.weapon.interval; shots++;
      if (this.weapon.key === 'fist') {this.punch();break;}
      this.ammo.clip--;this.readyT=.4;this.bloom=Math.min(1,this.bloom+.16);
      this.game.player.recoil=Math.min(1,(this.game.player.recoil??0)+.6);
      this.fire();
      if(!this.weapon.auto)break;
    }
    this.triggerHeld=trigger.held;
    if(!want || sprinting) this.cooldown=Math.max(0,this.cooldown);
  }

  // Gun position, for tracers and the muzzle flash
  muzzle() {
    const p = this.game.player;
    if(p.gun) {
      if(p.weaponMuzzle)muzzle.copy(p.weaponMuzzle);else muzzle.set(0,0,.13);
      return p.gun.localToWorld(muzzle);
    }
    const fx = Math.sin(p.yaw);
    const fz = Math.cos(p.yaw);
    return muzzle.set(p.position.x + fx * 0.55 - fz * 0.25, p.position.y + 1.4, p.position.z + fz * 0.55 + fx * 0.25);
  }

  fire() {
    const g = this.game;
    const spec = this.weapon;
    const cam = g.camera;
    if(g.aimDirection)g.aimDirection(dir);else cam.getWorldDirection(dir);
    dir.normalize();
    const spread=spec.spread*(this.aiming ? .35 : 2.1)*(1+(g.player.speed??0)*.35+this.bloom);
    right.crossVectors(dir,THREE.Object3D.DEFAULT_UP);
    if(right.lengthSq()<1e-6)right.set(1,0,0);else right.normalize();
    up.crossVectors(right,dir).normalize();
    const radius=Math.sqrt(this.random())*spread,angle=this.random()*Math.PI*2;
    dir.addScaledVector(right,Math.cos(angle)*radius).addScaledVector(up,Math.sin(angle)*radius).normalize();
    // The reticle selects an aim point. The actual bullet then travels from
    // the muzzle, so a nearby wall/car can block an otherwise visible target.
    const pp = g.player.position;
    const m = this.muzzle();
    const skip = Math.max(0, to.subVectors(m, cam.position).dot(dir)-.1);
    origin.copy(cam.position).addScaledVector(dir, skip);
    const cameraHit=this.trace(origin,dir,spec.range);
    aimPoint.copy(origin).addScaledVector(dir,cameraHit.distance);
    shoulder.copy(pp);shoulder.y+=1.35;
    dir.subVectors(m,shoulder);const barrelLength=dir.length();dir.normalize();
    let hit=this.trace(shoulder,dir,barrelLength);
    if(hit.distance<barrelLength-1e-4) origin.copy(shoulder);
    else {
      origin.copy(m);dir.subVectors(aimPoint,m).normalize();
      hit=this.trace(origin,dir,spec.range);
    }
    const end = origin.clone().addScaledVector(dir,hit.distance);
    g.effects.tracer(m.x, m.y, m.z, end.x, end.y, end.z);
    g.effects.muzzle(m.x, m.y, m.z);
    g.audio.shot(spec.key, 1);
    g.crowd.panic(pp, 30);
    g.police.addHeat(2); // gunfire in the street never goes unnoticed
    g.recoil?.(spec.key === 'smg' ? 0.3 : 0.8);

    if (hit?.person) {
      g.onPersonHit(hit.person, spec.dmg*(hit.region==='head' ? 1.8 : hit.region==='legs' ? .75 : 1), end);
    } else if (hit?.car) {
      g.damageCar(hit.car, spec.dmg * 0.7, 'player');
      g.effects.sparks(end.x, end.y, end.z, 4);
    } else if (hit?.traffic) {
      g.damageTraffic(hit.traffic, spec.dmg * 0.7);
      g.effects.sparks(end.x, end.y, end.z, 4);
    } else if (hit.wall) {
      g.effects.sparks(end.x, end.y, end.z, 3); // dust off the wall
    }
  }

  trace(o,d,range) {
    const g=this.game,wall=g.world.raycast(o,d,range);
    let hit={distance:wall??range,wall:wall!==null};
    for(const h of g.crowd.people) {
      if(h.state==='down')continue;
      const scale=h.height??1;
      for(const [y,r,region] of BODY) {
        to.set(h.pos.x,h.pos.y+y*scale,h.pos.z);
        const t=raySphere(o,d,to,r*scale*(h.width??1));
        if(t!==null && t<hit.distance)hit={distance:t,person:h,region};
      }
    }
    for(const car of g.vehicles) {
      if(car===g.car&&g.driving)continue;
      const t=rayBox(o,d,car.position,car.yaw,car.halfWidth,CAR_HEIGHT,car.halfLength);
      if(t!==null&&t<hit.distance)hit={distance:t,car};
    }
    for(const c of g.traffic?.cars??[]) {
      const t=rayBox(o,d,c.visual.position,c.visual.rotation.y,c.halfWidth,CAR_HEIGHT,c.halfLength);
      if(t!==null&&t<hit.distance)hit={distance:t,traffic:c};
    }
    return hit;
  }

  punch() {
    const g = this.game;
    const p = g.player;
    this.punchT = 0.25;
    g.audio.shot('fist', 1);
    let best = null;
    let bestD = this.weapon.range;
    for (const h of g.crowd.people) {
      if (h.state === 'down' || Math.abs(h.pos.y - p.position.y) > 1.2) continue;
      const dx=h.pos.x-p.position.x,dz=h.pos.z-p.position.z;
      const d = Math.hypot(dx,dz);
      if(dx*Math.sin(p.yaw)+dz*Math.cos(p.yaw)<d*.35)continue;
      if (d < bestD) {
        best = h;
        bestD = d;
      }
    }
    if (!best) return;
    const target=to.set(best.pos.x-p.position.x,best.pos.y-p.position.y,best.pos.z-p.position.z);
    const distance=target.length();target.normalize();
    origin.copy(p.position);origin.y+=1.05;
    const wall=g.world.raycast(origin,target,distance);
    if(wall!==null && wall<distance)return;
    g.police.addHeat(3);
    g.onPersonHit(best, this.weapon.dmg, new THREE.Vector3(best.pos.x, best.pos.y + 1.2, best.pos.z));
  }
}
