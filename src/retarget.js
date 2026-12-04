import * as THREE from 'three';

// Moves of one rigged character played by another skeleton (2026-11-02: the
// player walks and runs with « Walk, Run and Idle » by C. Anastasiadis, CC-BY,
// assets/characters/walkrun_and_idle.glb).
// Sampled once at load, it gives ordinary clips for the target's bones:
// - the target's rest first bent into the source's rest pose (each limb aimed
//   where the source's points: works whatever the two rest poses);
// - then each bone takes the source bone's full turn from its rest (bends,
//   twists), applied to that matched rest;
// - hips height: the source's up-and-down, scaled to the target's legs.
// Both characters are seen in their own "character frame" (y up, facing +z).

// Generic key -> bone names found in the rigs (suffix _N removed, mixamorig: too)
const NAMES = {
  hips: ['Hips', 'hips'],
  spine: ['Spine', 'spine1', 'spine'],
  chest: ['Chest', 'spine3', 'Spine2', 'chest'],
  neck: ['Neck', 'neck'],
  head: ['Head', 'head'],
  lShoulder: ['Shoulder.L', 'l shoulder', 'LeftShoulder'], rShoulder: ['Shoulder.R', 'r shoulder', 'RightShoulder'],
  lArm: ['Upper Arm.L', 'l arm', 'LeftArm'], rArm: ['Upper Arm.R', 'r arm', 'RightArm'],
  lFore: ['Lower Arm.L', 'l forearm', 'LeftForeArm'], rFore: ['Lower Arm.R', 'r forearm', 'RightForeArm'],
  lHand: ['Hand.L', 'l hand', 'LeftHand'], rHand: ['Hand.R', 'r hand', 'RightHand'],
  lUpLeg: ['Upper Leg.L', 'l leg', 'LeftUpLeg'], rUpLeg: ['Upper Leg.R', 'r leg', 'RightUpLeg'],
  lLeg: ['Lower Leg.L', 'l knee', 'LeftLeg'], rLeg: ['Lower Leg.R', 'r knee', 'RightLeg'],
  lFoot: ['Foot.L', 'l foot', 'LeftFoot'], rFoot: ['Foot.R', 'r foot', 'RightFoot'],
  lToes: ['Toes.L', 'l toes', 'LeftToeBase'], rToes: ['Toes.R', 'r toes', 'RightToeBase'],
};
// Bones aimed at their child to match the rest poses (key -> child key)
const AIM = {
  lShoulder: 'lArm', rShoulder: 'rArm', lArm: 'lFore', rArm: 'rFore', lFore: 'lHand', rFore: 'rHand',
  lUpLeg: 'lLeg', rUpLeg: 'rLeg', lLeg: 'lFoot', rLeg: 'rFoot', lFoot: 'lToes', rFoot: 'rToes',
};

// (three's GLTFLoader turns spaces into _ and drops dots: compared letters only)
const norm = (name) => name.replace(/^mixamorig:?/, '').replace(/_\d+$/, '').toLowerCase().replace(/[^a-z0-9]/g, '');
export function findRigBones(root) {
  const bones = {};
  root.traverse((o) => {
    if (!o.isBone) return;
    const n = norm(o.name);
    for (const [key, names] of Object.entries(NAMES)) if (!bones[key] && names.some((x) => norm(x) === n)) bones[key] = o;
  });
  return bones;
}

const pos = (o) => o.getWorldPosition(new THREE.Vector3());
// World -> character frame (y = the true vertical, z toward the toes; the
// hips -> head axis leant the target 7 degrees back, 2026-11-02)
function characterFrame(b) {
  const up = new THREE.Vector3(0, 1, 0);
  const fwd = pos(b.lToes).add(pos(b.rToes)).sub(pos(b.lFoot)).sub(pos(b.rFoot));
  fwd.y = 0; fwd.normalize();
  const x = new THREE.Vector3().crossVectors(up, fwd);
  const m = new THREE.Matrix4().makeBasis(x, up, fwd);
  return new THREE.Quaternion().setFromRotationMatrix(m).invert();
}
const legLength = (b, s) => pos(b[s + 'UpLeg']).distanceTo(pos(b[s + 'Leg'])) + pos(b[s + 'Leg']).distanceTo(pos(b[s + 'Foot']));

// source: the moves' glTF; target: the character's model (its bones at rest,
// world matrices up to date); clips: names in source.animations.
// Returns { [name]: { clip, stride } } (stride: m covered per cycle by the target)
export function retargetClips(source, target, names, fps = 30) {
  const S = findRigBones(source.scene), T = findRigBones(target);
  for (const k of Object.keys(NAMES)) if (!S[k] || !T[k]) throw Error('retarget: bone ' + k + ' missing');
  source.scene.updateMatrixWorld(true);
  target.updateMatrixWorld(true);
  // source rest, target rest
  const sToChar = characterFrame(S);
  const tToChar = characterFrame(T);
  const tFromChar = tToChar.clone().invert();
  const C = tFromChar.clone().multiply(sToChar);          // source world -> target world
  const sHips0 = pos(S.hips).applyQuaternion(sToChar);
  const ratio = (legLength(T, 'l') + legLength(T, 'r')) / (legLength(S, 'l') + legLength(S, 'r'));
  const upT = new THREE.Vector3(0, 1, 0).applyQuaternion(tFromChar);
  const tHipsWorld0 = pos(T.hips);
  const hipsParentInv = T.hips.parent.matrixWorld.clone().invert();

  // target bones in hierarchy order (parents first), with their rest
  const order = [];
  T.hips.traverse((o) => { if (o.isBone) order.push(o); });
  const restLocal = new Map(order.map((o) => [o, o.quaternion.clone()]));
  const keyOf = new Map(Object.entries(T).map(([k, o]) => [o, k]));
  const hipsParentWorld = T.hips.parent.getWorldQuaternion(new THREE.Quaternion());
  const animated = order.filter((o) => keyOf.has(o));
  const Cinv = C.clone().invert();

  // 1. The target's rest bent into the source's rest pose: each limb aimed
  //    where the source's points (A-pose -> the source's pose), once.
  // 2. Every frame, each mapped bone gets the source bone's full turn from its
  //    rest (bends, twists), applied to that matched rest:
  //    world(t) = C * source(t) * source(rest)^-1 * C^-1 * matched rest
  const sRest = {};
  for (const k of Object.keys(NAMES)) sRest[k] = S[k].getWorldQuaternion(new THREE.Quaternion()).invert();
  const matched = new Map();
  {
    const cur = new THREE.Vector3(), dir = new THREE.Vector3();
    for (const o of order) {
      const parentW = o === T.hips ? hipsParentWorld : matched.get(o.parent);
      let w = parentW.clone().multiply(restLocal.get(o));
      const k = keyOf.get(o);
      if (k && AIM[k]) {
        cur.copy(T[AIM[k]].position).normalize().applyQuaternion(w);
        dir.copy(pos(S[AIM[k]])).sub(pos(S[k])).normalize().applyQuaternion(C);
        w = new THREE.Quaternion().setFromUnitVectors(cur, dir).multiply(w);
      }
      matched.set(o, w);
    }
  }

  const mixer = new THREE.AnimationMixer(source.scene);
  const out = {};
  for (const name of names) {
    const clip = source.animations.find((a) => a.name === name);
    if (!clip) throw Error('retarget: no clip ' + name);
    mixer.stopAllAction();
    mixer.clipAction(clip).reset().play();
    const frames = Math.max(2, Math.round(clip.duration * fps));
    const times = [], values = new Map(animated.map((o) => [o, []])), hipsPos = [];
    let zMin = Infinity, zMax = -Infinity;
    const world = new Map();
    const tmp = new THREE.Quaternion();
    for (let i = 0; i < frames; i++) {
      const t = (i / frames) * clip.duration;
      mixer.setTime(t);
      source.scene.updateMatrixWorld(true);
      times.push(t);
      world.clear();
      for (const o of order) {
        const parentW = o === T.hips ? hipsParentWorld : world.get(o.parent);
        const k = keyOf.get(o);
        let w;
        if (k) {
          const delta = S[k].getWorldQuaternion(tmp).multiply(sRest[k]);
          w = C.clone().multiply(delta).multiply(Cinv).multiply(matched.get(o));
        } else w = parentW.clone().multiply(restLocal.get(o));
        world.set(o, w);
        if (k) values.get(o).push(...parentW.clone().invert().multiply(w).toArray());
      }
      // hips: up and down only
      const h = pos(S.hips).applyQuaternion(sToChar);
      const p = tHipsWorld0.clone().addScaledVector(upT, (h.y - sHips0.y) * ratio).applyMatrix4(hipsParentInv);
      hipsPos.push(p.x, p.y, p.z);
      const toe = pos(S.lFoot).applyQuaternion(sToChar).z - h.z;
      zMin = Math.min(zMin, toe); zMax = Math.max(zMax, toe);
    }
    // loop: the first frame again at the end
    times.push(clip.duration);
    for (const v of values.values()) v.push(...v.slice(0, 4));
    hipsPos.push(...hipsPos.slice(0, 3));
    const tracks = animated.map((o) => new THREE.QuaternionKeyframeTrack(o.uuid + '.quaternion', times, values.get(o)));
    tracks.push(new THREE.VectorKeyframeTrack(T.hips.uuid + '.position', times, hipsPos));
    out[name] = { clip: new THREE.AnimationClip(name, clip.duration, tracks), stride: 2 * (zMax - zMin) * ratio };
  }
  mixer.stopAllAction();
  // back to the rest pose
  for (const [o, q] of restLocal) o.quaternion.copy(q);
  target.updateMatrixWorld(true);
  return out;
}

// The target's current pose as a one-frame clip (its standing pose)
export function poseClip(target, name = 'rest') {
  const tracks = [];
  target.traverse((o) => {
    if (!o.isBone) return;
    tracks.push(new THREE.QuaternionKeyframeTrack(o.uuid + '.quaternion', [0], o.quaternion.toArray()));
    tracks.push(new THREE.VectorKeyframeTrack(o.uuid + '.position', [0], o.position.toArray()));
  });
  return new THREE.AnimationClip(name, 0, tracks);
}
