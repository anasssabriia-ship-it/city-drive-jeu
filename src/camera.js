import * as THREE from 'three';
import { damp, dampAngle } from './physics.js';
import { GAMEPLAY } from './gameplayTuning.js';

const MOUSE_SENSITIVITY = 0.0025;
const AUTO_FOLLOW_DELAY_MS = 1500;

// Third-person orbit camera. yaw is the direction the camera looks
// (forward = (sin yaw, cos yaw)), using the same convention as the actors.
export class FollowCamera {
  // world: WorldCollider used to keep the camera out of walls
  constructor(camera, world) {
    this.camera = camera;
    this.world = world;
    this.yaw = 0;
    this.pitch = 0.1;   // nearly level, low behind the shoulder
    this.distance = 6;
    this.focus = new THREE.Vector3();
    this.initialized = false;
    this.recoilPitch = 0;
    this.clearDistance = 6;
    this.baseFov = camera.fov;
    this.eye = new THREE.Vector3();
    this.desiredFocus = new THREE.Vector3();
    this.back = new THREE.Vector3();
    this.right = new THREE.Vector3();
    this.up = new THREE.Vector3();
    this.probeDirection = new THREE.Vector3();
  }

  kick(amount) { this.recoilPitch=Math.min(.09,this.recoilPitch+amount*.04); }

  direction(out=new THREE.Vector3()) {
    const pitch=this.pitch-this.recoilPitch;
    return out.set(Math.sin(this.yaw)*Math.cos(pitch),-Math.sin(pitch),Math.cos(this.yaw)*Math.cos(pitch));
  }

  updateLook(dt,input,followYaw) {
    this.yaw -= input.mouseDX * MOUSE_SENSITIVITY;
    this.pitch += input.mouseDY * MOUSE_SENSITIVITY;
    this.pitch = Math.max(-.7, Math.min(1.2, this.pitch));
    this.recoilPitch=damp(this.recoilPitch,0,10,dt);
    if(followYaw!==undefined && performance.now()-input.lastMouseTime>AUTO_FOLLOW_DELAY_MS) {
      this.yaw=dampAngle(this.yaw,followYaw,2.5,dt);
      this.pitch=damp(this.pitch,.25,2,dt);
    }
  }

  // side: m to the right of the target (over the shoulder: the target sits a
  // little left of the middle of the picture)
  update(dt, input, { target, height, distance, followYaw, side = 0, aiming = false, lookUpdated = false }) {
    if (!Number.isFinite(dt) || dt <= 0) return;
    if(!lookUpdated)this.updateLook(dt,input,followYaw);
    const tune=GAMEPLAY.camera;
    const fov=damp(this.camera.fov,aiming ? Math.min(this.baseFov,tune.aimFov) : this.baseFov,tune.fovResponse,dt);
    if(Math.abs(fov-this.camera.fov)>1e-5) {this.camera.fov=fov;this.camera.updateProjectionMatrix();}
    this.eye.copy(target);this.eye.y+=height;
    const desiredFocus=this.desiredFocus.copy(this.eye);
    desiredFocus.x+=Math.cos(this.yaw)*side;
    desiredFocus.z-=Math.sin(this.yaw)*side;
    if (!this.initialized) {
      this.focus.copy(desiredFocus);
      this.distance=distance;this.clearDistance=distance;
      this.initialized = true;
    } else {
      this.focus.lerp(desiredFocus, 1 - Math.exp(-15 * dt));
    }
    this.distance = damp(this.distance, distance, 4, dt);
    // The shoulder pivot itself must stay on the player's side of a wall.
    this.probeDirection.subVectors(this.focus,this.eye);
    const offset=this.probeDirection.length();
    if(offset>1e-5) {
      this.probeDirection.divideScalar(offset);
      const hit=this.world.raycast(this.eye,this.probeDirection,offset+tune.clearance);
      if(hit!==null)this.focus.copy(this.eye).addScaledVector(this.probeDirection,Math.max(0,hit-tune.clearance));
    }
    const dir=this.direction(this.back).negate();
    let allowed=this.distance;
    const centerHit=this.world.raycast(this.focus,dir,allowed);
    if(centerHit!==null)allowed=Math.max(.02,centerHit-tune.clearance);
    // Probe all four near-plane corners as well as the lens. A centre ray
    // alone allows the edges of the screen to slice through a nearby wall.
    this.right.set(Math.cos(this.yaw),0,-Math.sin(this.yaw));
    this.up.crossVectors(dir,this.right).normalize();
    const near=this.camera.near;
    const halfHeight=near*Math.tan(THREE.MathUtils.degToRad(this.camera.fov*.5));
    const halfWidth=halfHeight*this.camera.aspect;
    const axial=Math.max(.001,this.distance-near);
    for(const x of [-1,1])for(const y of [-1,1]) {
      this.probeDirection.copy(dir).multiplyScalar(axial)
        .addScaledVector(this.right,x*halfWidth).addScaledVector(this.up,y*halfHeight);
      const length=this.probeDirection.length();this.probeDirection.divideScalar(length);
      const hit=this.world.raycast(this.focus,this.probeDirection,length);
      if(hit!==null)allowed=Math.min(allowed,Math.max(.02,hit/length*axial+near-tune.clearance));
    }
    // Pull in immediately to avoid a collision; recover slowly when the
    // obstacle clears so walking past pillars does not cause a camera snap.
    this.clearDistance=allowed<this.clearDistance ? allowed : damp(this.clearDistance,allowed,tune.recovery,dt);
    this.camera.position.copy(this.focus).addScaledVector(dir,this.clearDistance);
    this.camera.lookAt(this.focus);
  }
}
