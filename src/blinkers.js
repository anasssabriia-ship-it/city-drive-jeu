import * as THREE from 'three';

// Turn signals and hazard lights of a car: four amber lamps at the corners
// of its head and rear lights (the car models have no indicators of their
// own), blinking at 1.5 Hz. Like a real car's switch, the indicator cancels
// itself once the car has turned (35 degrees or more) and the wheel comes
// back to straight; a lane change keeps it on until switched off.

const PERIOD = 0.68;              // s, a flash and its pause (~88 a minute)
const CANCEL_TURN = 0.6;          // rad turned while signaling before the wheel can cancel it
const AMBER = new THREE.Color(1.0, 0.55, 0.08);

let glowTexture = null;
function glow() {
  if (glowTexture) return glowTexture;
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  const grad = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  grad.addColorStop(0, 'rgba(255,255,255,1)');
  grad.addColorStop(0.25, 'rgba(255,255,255,0.55)');
  grad.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grad;
  g.fillRect(0, 0, 64, 64);
  glowTexture = new THREE.CanvasTexture(c);
  glowTexture.colorSpace = THREE.SRGBColorSpace;
  return glowTexture;
}

const lensMaterial = new THREE.MeshBasicMaterial({ color: AMBER, toneMapped: false, side: THREE.DoubleSide });
let haloMaterial = null;

// Bounds (in the body's frame) of its meshes whose material name matches re,
// leaving out their glass (larger than the lamps) and the ones in the middle
// (the third brake light, high up)
function partBounds(body, re) {
  const box = new THREE.Box3();
  const part = new THREE.Box3();
  body.traverse((m) => {
    if (!m.isMesh) return;
    const names = [].concat(m.material).map((x) => x.name ?? '').join(' ');
    if (!re.test(names) || /glass/i.test(names)) return;
    part.setFromObject(m);
    if (Math.max(Math.abs(part.min.x), Math.abs(part.max.x)) > 0.35) box.union(part);
  });
  return box.isEmpty() ? null : box;
}

export class Blinkers {
  // body: the car's body group (lamps follow its pitch, roll and dents)
  constructor(body, halfWidth, halfLength) {
    haloMaterial ??= new THREE.SpriteMaterial({
      map: glow(), color: AMBER, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false,
    });
    this.side = 0;                // -1 right, 1 left, 0 off
    this.hazard = false;
    this.t = 0;
    this.lit = false;
    this.turned = 0;
    this.lamps = { left: [], right: [] };
    body.updateMatrixWorld(true);
    const head = partBounds(body, /head/i);
    const rear = partBounds(body, /brake|tail/i);
    const ray = new THREE.Raycaster();
    const solid = [];
    body.traverse((m) => { if (m.isMesh && !m.renderOrder) solid.push(m); });
    for (const [end, box, y0] of [[1, head, 0.62], [-1, rear, 0.85]]) {
      const y = box ? (box.min.y + box.max.y) / 2 : y0;
      for (const side of [1, -1]) {
        // the outer edge of the light cluster, on the body's surface
        const x = box ? side * Math.max(Math.abs(box.min.x), Math.abs(box.max.x)) * 0.82 : side * halfWidth * 0.75;
        ray.set(new THREE.Vector3(x, y, end * (halfLength + 2)), new THREE.Vector3(0, 0, -end));
        const hit = ray.intersectObjects(solid, false)[0];
        // in the body's frame (the ray ran in the world's)
        const p = body.worldToLocal(hit ? hit.point.clone() : new THREE.Vector3(x, y, end * halfLength));
        const n = hit?.face ? hit.face.normal.clone().transformDirection(hit.object.matrixWorld) : new THREE.Vector3(0, 0, end);
        n.transformDirection(body.matrixWorld.clone().invert());
        const lens = new THREE.Mesh(new THREE.PlaneGeometry(0.14, 0.07), lensMaterial);
        lens.position.copy(p).addScaledVector(n, 0.012);
        lens.lookAt(lens.position.clone().add(n));
        const halo = new THREE.Sprite(haloMaterial);
        halo.position.copy(p).addScaledVector(n, 0.05);
        halo.scale.setScalar(0.4);
        for (const o of [lens, halo]) {
          o.visible = false;
          o.renderOrder = 2;
          body.add(o);
          this.lamps[side > 0 ? 'left' : 'right'].push(o);
        }
      }
    }
  }

  // side: 1 left, -1 right; the same again switches it off
  toggle(side) {
    this.side = this.side === side ? 0 : side;
    this.turned = 0;
    if (this.side && !this.hazard) this.t = 0;
  }

  toggleHazard() {
    this.hazard = !this.hazard;
    this.t = 0;
  }

  // steer: the front wheels' angle; yawRate: rad/s. Returns true when the
  // lamps switch on or off (the relay's click)
  update(dt, steer, yawRate) {
    if (this.side) {
      this.turned += yawRate * dt;
      if (Math.abs(this.turned) > CANCEL_TURN && Math.abs(steer) < 0.02) this.side = 0;
    }
    const on = this.hazard || this.side !== 0;
    this.t = on ? (this.t + dt) % PERIOD : 0;
    const lit = on && this.t < PERIOD / 2;
    const changed = lit !== this.lit;
    this.lit = lit;
    const left = lit && (this.hazard || this.side > 0);
    const right = lit && (this.hazard || this.side < 0);
    for (const o of this.lamps.left) o.visible = left;
    for (const o of this.lamps.right) o.visible = right;
    return changed && on;
  }
}
