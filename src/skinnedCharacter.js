import * as THREE from 'three';
import { retargetClips, poseClip } from './retarget.js';

const MAX_PACE = 1.3;   // walk/run cycles at most 1.3x their own speed
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

// Characters that come with their own skeleton (Mixamo rig): used as they
// are. The file's animation (an idle) plays while standing; walking, running
// and jumping move the skeleton's bones, blended with the idle.
//
// The rig handed to Player has the same shape as the procedural ones: parts
// with rotation.x (swing around the character's left-right axis; positive
// moves a hanging limb backward) and body.position.y (meters). apply() puts
// them on the bones every frame.

// (and the names of other rigs: Sketchfab's « l leg / l knee » after three.js
// turned their spaces into _)
const BONES = {
  hips: ['Hips', 'hips'], leftUpLeg: ['LeftUpLeg', 'l_leg'], leftLeg: ['LeftLeg', 'l_knee'],
  rightUpLeg: ['RightUpLeg', 'r_leg'], rightLeg: ['RightLeg', 'r_knee'],
  leftArm: ['LeftArm', 'l_arm'], leftForeArm: ['LeftForeArm', 'l_forearm'],
  rightArm: ['RightArm', 'r_arm'], rightForeArm: ['RightForeArm', 'r_forearm'],
};

// glTF materials in the old specular-glossiness workflow (no longer read by
// three.js): diffuse texture -> color map, glossiness -> roughness.
class SpecularGlossinessPlugin {
  constructor(parser) {
    this.parser = parser;
    this.name = 'KHR_materials_pbrSpecularGlossiness';
  }

  getMaterialType(index) {
    const ext = this.parser.json.materials[index].extensions?.[this.name];
    return ext ? THREE.MeshStandardMaterial : null;
  }

  extendMaterialParams(index, params) {
    const ext = this.parser.json.materials[index].extensions?.[this.name];
    if (!ext) return Promise.resolve();
    const pending = [];
    if (ext.diffuseFactor) {
      params.color = new THREE.Color().fromArray(ext.diffuseFactor);
      params.opacity = ext.diffuseFactor[3];
    }
    if (ext.diffuseTexture) pending.push(this.parser.assignTexture(params, 'map', ext.diffuseTexture, THREE.SRGBColorSpace));
    params.roughness = 1 - (ext.glossinessFactor ?? 1);
    params.metalness = 0;
    return Promise.all(pending);
  }
}

export function isSkinned(gltf) {
  let skinned = false;
  gltf.scene.traverse((o) => { if (o.isSkinnedMesh) skinned = true; });
  return skinned;
}

export function characterLoader() {
  return new GLTFLoader().register((parser) => new SpecularGlossinessPlugin(parser));
}

// idle: name of the clip used as the idle (default: the first one);
// still: that clip held at its first frame (a clip that isn't an idle);
// walk: name of the model's own walk cycle, played on the ground instead of
// the procedural steps (walkSpeed: m/s it covers at its own pace);
// armsDown: a model in A-pose with no idle of its own: its arms lowered to
// this many degrees from the vertical, that pose its rest (no idle clip)
// motions: { gltf, walk, run, walkSpeed, runSpeed }: another rig's walk and run
// cycles played by this skeleton (retarget.js), blended by the speed
// (walkSpeed / runSpeed: the game's speeds of each gait); standing = the pose
// the character has once built (A-pose with armsDown...)
export function buildSkinnedCharacter(gltf, height, { idle: idleName = null, still = false, walk: walkName = null, walkSpeed = 1.4, armsDown = null, motions = null } = {}) {
  const model = gltf.scene;
  const root = new THREE.Group();
  root.add(model);

  const bones = {};
  model.traverse((o) => {
    if (o.isSkinnedMesh) {
      o.castShadow = true;
      o.frustumCulled = false; // bounds don't follow the animated pose
      // Blended materials draw badly on a body (no depth): cut out instead
      for (const m of [].concat(o.material)) {
        if (m.transparent) {
          m.transparent = false;
          m.alphaTest = 0.5;
          m.depthWrite = true;
        }
      }
    }
    if (!o.isBone) return;
    const name = o.name.replace(/^mixamorig:?/, '').replace(/_\d+$/, '');
    for (const [key, names] of Object.entries(BONES)) if (names.includes(name)) bones[key] = o;
  });

  // Idle animation, sampled at its first frame as the base pose
  const mixer = new THREE.AnimationMixer(model);
  const clip = armsDown === null ? gltf.animations.find((a) => a.name === idleName) ?? gltf.animations[0] : null;
  const idle = clip ? mixer.clipAction(clip) : null;
  idle?.play();
  if (idle && still) idle.timeScale = 0;
  // The walk cycle, in place: its hips keep their height track only
  let walk = null;
  const walkClip = walkName && gltf.animations.find((a) => a.name === walkName);
  if (walkClip) {
    const clip = walkClip.clone();
    for (const t of clip.tracks) {
      if (!/Hips.*\.position$/.test(t.name)) continue;
      for (let i = 0; i < t.values.length; i += 3) {
        t.values[i] = t.values[0];
        t.values[i + 2] = t.values[2];
      }
    }
    walk = mixer.clipAction(clip);
    walk.play();
    walk.setEffectiveWeight(0);
  }
  mixer.update(0);
  model.updateMatrixWorld(true);
  if (armsDown !== null) {
    for (const [arm, fore] of [['leftArm', 'leftForeArm'], ['rightArm', 'rightForeArm']]) {
      const a = bones[arm], f = bones[fore];
      if (!a || !f) continue;
      const from = f.getWorldPosition(new THREE.Vector3()).sub(a.getWorldPosition(new THREE.Vector3())).normalize();
      const side = new THREE.Vector3(from.x, 0, from.z).normalize();
      const r = THREE.MathUtils.degToRad(armsDown);
      const to = side.multiplyScalar(Math.sin(r)).add(new THREE.Vector3(0, -Math.cos(r), 0)).normalize();
      const turn = new THREE.Quaternion().setFromUnitVectors(from, to);
      const world = a.getWorldQuaternion(new THREE.Quaternion());
      const parentInv = a.parent.getWorldQuaternion(new THREE.Quaternion()).invert();
      a.quaternion.copy(parentInv.multiply(turn.multiply(world)));
      model.updateMatrixWorld(true);
    }
  }

  // Scale to the wanted height, feet on the ground, facing +z
  const box = new THREE.Box3().setFromObject(model, true);
  const scale = height / (box.max.y - box.min.y);
  model.scale.multiplyScalar(scale);
  const toe = new THREE.Vector3();
  const heel = new THREE.Vector3();
  const foot = findBone(model, 'LeftToeBase') ?? findBone(model, 'LeftToe_End') ?? findBone(model, 'l_toes');
  const ankle = findBone(model, 'LeftFoot') ?? findBone(model, 'l_foot');
  if (foot && ankle) {
    foot.getWorldPosition(toe);
    ankle.getWorldPosition(heel);
    root.rotation.y = -Math.atan2(toe.x - heel.x, toe.z - heel.z);
  }
  // Outer group: centered, feet at y = 0
  const outer = new THREE.Group();
  outer.add(root);
  outer.updateMatrixWorld(true);
  const fitted = new THREE.Box3().setFromObject(outer, true);
  const center = fitted.getCenter(new THREE.Vector3());
  root.position.set(-center.x, -fitted.min.y, -center.z);
  outer.updateMatrixWorld(true);

  // Base pose: bone rotations and their parent's rotation in root space
  const rootInv = outer.getWorldQuaternion(new THREE.Quaternion()).invert();
  const base = {};
  for (const [key, bone] of Object.entries(bones)) {
    const parent = bone.parent.getWorldQuaternion(new THREE.Quaternion()).premultiply(rootInv);
    base[key] = { q: bone.quaternion.clone(), parent, parentInv: parent.clone().invert() };
  }
  const hipsY = bones.hips?.position.y ?? 0;
  // Meters -> units of the hips' parent (the model is scaled)
  const hipsUnit = bones.hips ? bones.hips.parent.getWorldScale(new THREE.Vector3()).y : 1;
  const hipsHeight = bones.hips ? bones.hips.getWorldPosition(new THREE.Vector3()).y : height * 0.5;

  // Walk / run cycles from another rig
  let moves = null;
  if (motions) {
    try {
      const clips = retargetClips(motions.gltf, outer, [motions.walk, motions.run]);
      const w = clips[motions.walk], r = clips[motions.run];
      const action = (clip) => { const a = mixer.clipAction(clip); a.play(); a.timeScale = 0; a.setEffectiveWeight(0); return a; };
      moves = {
        rest: action(poseClip(model)), walk: action(w.clip), run: action(r.clip),
        strideWalk: w.stride, strideRun: r.stride, walkSpeed: motions.walkSpeed ?? 3, runSpeed: motions.runSpeed ?? 7.5, phase: 0,
      };
      moves.rest.setEffectiveWeight(1);
    } catch (e) { console.warn('character motions', e); }
  }

  const part = () => ({ rotation: { x: 0, z: 0 }, position: { y: 0 } });
  const rig = {
    body: part(),
    leftLeg: part(), rightLeg: part(), leftKnee: part(), rightKnee: part(),
    leftArm: part(), rightArm: part(), leftForeArm: part(), rightForeArm: part(),
    armRest: 0,
    jumpArm: -0.6,
    stride: 0.8,
    legLength: hipsHeight * 0.9,
  };
  const map = [
    ['leftLeg', 'leftUpLeg'], ['rightLeg', 'rightUpLeg'], ['leftKnee', 'leftLeg'], ['rightKnee', 'rightLeg'],
    ['leftArm', 'leftArm'], ['rightArm', 'rightArm'], ['leftForeArm', 'leftForeArm'], ['rightForeArm', 'rightForeArm'],
  ];
  const axis = new THREE.Vector3(1, 0, 0);
  const swing = new THREE.Quaternion();
  const procedural = new THREE.Quaternion();

  // idleWeight: 1 = the file's idle animation, 0 = procedural pose
  rig.apply = (dt, idleWeight, { speed = 0, onGround = true, armsOverride = false } = {}) => {
    if (moves) {
      // walk and run in step (one shared phase), the stride following the
      // blend so the feet don't slide; in the air: the procedural jump pose
      const m = moves;
      const w = onGround ? 1 - idleWeight : 0;
      const r = THREE.MathUtils.clamp((speed - m.walkSpeed) / (m.runSpeed - m.walkSpeed), 0, 1);
      const stride = THREE.MathUtils.lerp(m.strideWalk, m.strideRun, r);
      // cycles per second: the feet's pace (no sliding), but at most a little
      // over the clips' own pace: the game's 3 / 7.5 m/s played them 2.3-2.7x
      // too fast, arms and legs flailing (2026-11-02, the user); feet may slide
      const own = 1 / THREE.MathUtils.lerp(m.walk.getClip().duration, m.run.getClip().duration, r);
      if (w > 0 && stride > 0.05) m.phase = (m.phase + dt * Math.min(speed / stride, own * MAX_PACE)) % 1;
      m.walk.time = m.phase * m.walk.getClip().duration;
      m.run.time = m.phase * m.run.getClip().duration;
      m.rest.setEffectiveWeight(1 - w);
      m.walk.setEffectiveWeight(w * (1 - r));
      m.run.setEffectiveWeight(w * r);
      mixer.update(dt);
      if (onGround) {
        if (armsOverride) {
          for (const [part, key] of [['rightArm', 'rightArm'], ['rightForeArm', 'rightForeArm']]) {
            const bone = bones[key];
            if (!bone) continue;
            const b = base[key];
            swing.setFromAxisAngle(axis, rig[part].rotation.x);
            bone.quaternion.copy(b.parentInv).multiply(swing).multiply(b.parent).multiply(b.q);
          }
        }
        return;
      }
      idleWeight = 0;
    } else if (walk) {
      // On the ground: the idle and the walk cycle, blended by speed, faster
      // with the speed; in the air: the procedural jump pose
      const w = onGround ? 1 - idleWeight : 0;
      walk.setEffectiveWeight(w);
      idle?.setEffectiveWeight(1 - w);
      walk.timeScale = THREE.MathUtils.clamp(speed / walkSpeed, 0.6, 3.2);
      mixer.update(dt);
      if (onGround) {
        // procedural parts only for the arm aiming or punching
        if (armsOverride) {
          for (const [part, key] of [['rightArm', 'rightArm'], ['rightForeArm', 'rightForeArm']]) {
            const bone = bones[key];
            if (!bone) continue;
            const b = base[key];
            swing.setFromAxisAngle(axis, rig[part].rotation.x);
            bone.quaternion.copy(b.parentInv).multiply(swing).multiply(b.parent).multiply(b.q);
          }
        }
        return;
      }
      idleWeight = 0;
    } else if (idle) mixer.update(dt);
    for (const [part, key] of map) {
      const bone = bones[key];
      if (!bone) continue;
      const b = base[key];
      // Swing around the character's left-right axis, expressed in the parent's space
      swing.setFromAxisAngle(axis, rig[part].rotation.x);
      procedural.copy(b.parentInv).multiply(swing).multiply(b.parent).multiply(b.q);
      // (no idle clip: the rest pose)
      bone.quaternion.slerpQuaternions(procedural, idle ? bone.quaternion : b.q, idleWeight);
    }
    if (bones.hips) {
      const y = hipsY + rig.body.position.y / hipsUnit;
      bones.hips.position.y += (y - bones.hips.position.y) * (1 - idleWeight);
    }
  };
  rig.moves = moves;   // (debug: phase, actions)
  return { root: outer, rig };
}

function findBone(root, name) {
  let found = null;
  root.traverse((o) => {
    if (!found && o.isBone && o.name.replace(/^mixamorig:?/, '').replace(/_\d+$/, '') === name) found = o;
  });
  return found;
}
