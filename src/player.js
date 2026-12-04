import * as THREE from 'three';
import { KEYS } from './input.js';
import { resolveCircleOBB, damp, dampAngle } from './physics.js';

const WALK_SPEED = 3;
const RUN_SPEED = 7.5;
const JUMP_VELOCITY = 8;
const GRAVITY = 25;
const STEP_HEIGHT = 0.4; // curbs and stairs are climbed automatically
const WALL_PROBES = [0.85, 1.5]; // heights of the collision spheres

const probe = new THREE.Vector3();

function box(w, h, d, color) {
  const mesh = new THREE.Mesh(
    new THREE.BoxGeometry(w, h, d),
    new THREE.MeshStandardMaterial({ color, roughness: 0.7 }),
  );
  mesh.castShadow = true;
  return mesh;
}

// A limb whose pivot is at the top, so rotation.x swings it like a joint.
function limb(w, h, d, color, x, y) {
  const pivot = new THREE.Group();
  pivot.position.set(x, y, 0);
  const mesh = box(w, h, d, color);
  mesh.position.y = -h / 2;
  pivot.add(mesh);
  return pivot;
}

// Box character used when no model is given.
function buildBlockCharacter() {
  const root = new THREE.Group();
  const skin = '#e2b48c';
  const torso = box(0.6, 0.7, 0.32, '#2f6fb3');
  torso.position.y = 1.2;
  const head = box(0.36, 0.36, 0.36, skin);
  head.position.y = 1.75;
  const hair = box(0.38, 0.1, 0.38, '#3b2a1e');
  hair.position.y = 1.96;
  const nose = box(0.06, 0.06, 0.06, skin);
  nose.position.set(0, 1.74, 0.2);

  const leftArm = limb(0.18, 0.65, 0.18, skin, 0.4, 1.52);
  const rightArm = limb(0.18, 0.65, 0.18, skin, -0.4, 1.52);
  const leftLeg = limb(0.24, 0.85, 0.26, '#2b2d42', 0.15, 0.85);
  const rightLeg = limb(0.24, 0.85, 0.26, '#2b2d42', -0.15, 0.85);

  root.add(torso, head, hair, nose, leftArm, rightArm, leftLeg, rightLeg);
  return { root, rig: { body: torso, leftLeg, rightLeg, leftArm, rightArm, armRest: 0, jumpArm: -2.4 } };
}

export class Player {
  // model: from loadCharacterModel(), or null for the box character
  constructor(scene, model = null) {
    this.group = new THREE.Group();
    this.position = this.group.position;
    this.radius = 0.4;
    this.yaw = 0;
    this.speed = 0;
    this.moveDir = new THREE.Vector2(0, 1);
    this.velY = 0;
    this.onGround = true;
    this.animTime = 0;
    this.hp = 100;
    this.aiming = false; // holding a gun: faces the crosshair, arm raised
    this.punchT = 0;     // > 0 while punching

    const { root, rig } = model ?? buildBlockCharacter();
    this.rig = rig;
    this.bodyBaseY = rig.body.position.y;
    // Arms hang along the body (models come in A/T-pose)
    rig.leftArm.rotation.z = -rig.armRest;
    rig.rightArm.rotation.z = rig.armRest;
    this.group.add(root);

    // Gun held in the right hand (-x) at shoulder height while aiming
    const gunMat = new THREE.MeshStandardMaterial({ color: '#16181c', roughness: 0.4, metalness: 0.6 });
    this.gun = new THREE.Group();
    const slide = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.07, 0.26), gunMat);
    const grip = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.12, 0.06), gunMat);
    grip.position.set(0, -0.08, -0.07);
    grip.rotation.x = 0.25;
    this.gun.add(slide, grip);
    this.gun.position.set(-0.2, 1.42, 0.62);
    this.gun.visible = false;
    this.group.add(this.gun);
    scene.add(this.group);
  }

  update(dt, input, camYaw, world, car) {
    const startX=this.position.x,startZ=this.position.z;
    const f = input.axis(KEYS.back, KEYS.forward);
    const s = input.axis(KEYS.left, KEYS.right);
    const running = input.down(...KEYS.run);

    // Camera-relative movement: forward = (sin yaw, cos yaw), right = (-cos yaw, sin yaw)
    let mx = Math.sin(camYaw) * f - Math.cos(camYaw) * s;
    let mz = Math.cos(camYaw) * f + Math.sin(camYaw) * s;
    const len = Math.hypot(mx, mz);
    if (len > 0) {
      mx /= len;
      mz /= len;
      this.moveDir.set(mx, mz);
      if (!this.aiming) this.yaw = dampAngle(this.yaw, Math.atan2(mx, mz), 14, dt);
    }
    // Aiming: the body turns to the crosshair
    if (this.aiming) this.yaw = dampAngle(this.yaw, camYaw, 20, dt);

    const targetSpeed = len > 0 ? (running ? RUN_SPEED : WALK_SPEED) : 0;
    // Less control while airborne
    this.speed = damp(this.speed, targetSpeed, this.onGround ? 10 : 2, dt);
    this.position.x += this.moveDir.x * this.speed * dt;
    this.position.z += this.moveDir.y * this.speed * dt;

    if (this.onGround && input.justPressed('Space')) {
      this.velY = JUMP_VELOCITY;
      this.onGround = false;
    }
    this.velY -= GRAVITY * dt;
    this.position.y += this.velY * dt;

    for (const h of WALL_PROBES) {
      probe.set(this.position.x, this.position.y + h, this.position.z);
      if (world.pushSphere(probe, this.radius)) {
        this.position.x = probe.x;
        this.position.z = probe.z;
      }
    }
    if (this.position.y < car.position.y + 1.1) {
      resolveCircleOBB(this.position, this.radius, car.position, car.yaw, car.halfWidth, car.halfLength);
    }

    const ground = world.groundHeight(this.position.x, this.position.y, this.position.z, STEP_HEIGHT);
    const snapDown = this.onGround && this.velY <= 0 && this.position.y - ground < STEP_HEIGHT;
    if (this.position.y <= ground || snapDown) {
      this.position.y = ground;
      this.velY = 0;
      this.onGround = true;
    } else {
      this.onGround = false;
    }

    this.group.rotation.y = this.yaw;
    this.animate(dt);
    // Right arm forward: aiming the gun, or punching
    this.punchT = Math.max(0, this.punchT - dt);
    this.gun.visible = this.aiming;
    if (this.aiming || this.punchT > 0) {
      this.rig.rightArm.rotation.x = -1.5;
      if (this.rig.rightForeArm) this.rig.rightForeArm.rotation.x = 0;
    }
    // Rigged models: blend the procedural pose with their idle animation
    const idle = this.onGround ? THREE.MathUtils.clamp(1 - this.speed / 1.2, 0, 1) : 0;
    this.rig.apply?.(dt, idle, { speed: this.speed, onGround: this.onGround, armsOverride: this.aiming || this.punchT > 0,
      travelDistance:Math.hypot(this.position.x-startX,this.position.z-startZ),groundWorld:world });
  }

  animate(dt) {
    const r = this.rig;
    if (!this.onGround) {
      // Jump pose
      r.leftLeg.rotation.x = damp(r.leftLeg.rotation.x, -0.6, 12, dt);
      r.rightLeg.rotation.x = damp(r.rightLeg.rotation.x, 0.3, 12, dt);
      if (r.leftKnee) r.leftKnee.rotation.x = damp(r.leftKnee.rotation.x, 0.9, 12, dt);
      if (r.rightKnee) r.rightKnee.rotation.x = damp(r.rightKnee.rotation.x, 0.5, 12, dt);
      const arm = r.jumpArm ?? -0.9;
      r.leftArm.rotation.x = damp(r.leftArm.rotation.x, arm, 12, dt);
      r.rightArm.rotation.x = damp(r.rightArm.rotation.x, arm, 12, dt);
      return;
    }

    this.animTime += dt * (2 + this.speed * 1.6);
    const amp = Math.min(this.speed / RUN_SPEED, 1);
    const swing = Math.sin(this.animTime) * amp * (r.stride ?? 1);
    r.leftLeg.rotation.x = swing;
    r.rightLeg.rotation.x = -swing;
    // Knees bend while the leg is behind the body
    if (r.leftKnee) r.leftKnee.rotation.x = Math.max(0, swing) * 1.3;
    if (r.rightKnee) r.rightKnee.rotation.x = Math.max(0, -swing) * 1.3;
    r.leftArm.rotation.x = -swing * 0.9;
    r.rightArm.rotation.x = swing * 0.9;
    if (r.leftForeArm) r.leftForeArm.rotation.x = -0.2 - amp * 0.5;
    if (r.rightForeArm) r.rightForeArm.rotation.x = -0.2 - amp * 0.5;
    // Small bob when moving; with a skeleton, also lower the hips as the
    // legs spread so the feet stay on the ground
    const drop = r.legLength ? r.legLength * (1 - Math.cos(swing)) : 0;
    r.body.position.y = this.bodyBaseY - drop + Math.abs(Math.cos(this.animTime)) * 0.05 * amp;
  }
}
