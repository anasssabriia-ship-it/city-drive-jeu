import * as THREE from 'three';
import { retargetClips } from './retarget.js';
import { createFootPlant } from './locomotionFeet.js';
import { createVehicleEntryPose } from './vehicleEntryPose.js';

const MAX_PACE = 1.3;   // (comme skinnedCharacter.js : cadence au plus 1,3x celle du clip)

// Self-contained GLBs: the four clips belong to this mesh's skeleton.
// The Player continues to own movement, collision and jump height.
// motions (facultatif) : { gltf, walk, run, idle } d'un autre squelette (walkrun_and_idle.glb, vraie capture de
// mouvement) : marche, course et repos transférés sur ce squelette (retarget.js), le saut du fichier gardé.
// (2026-11-07 : les clips du personnage de Codex venaient d'un GIF vu de face, profondeur estimée)
export function buildEmbeddedCharacter(gltf, height = 1.8, motions = null) {
  const names = ['Idle', 'Walk', 'Run', 'Jump'];
  const clips = Object.fromEntries(names.map((name) => {
    const clip = gltf.animations.find((a) => a.name === name);
    if (!clip || clip.duration <= 0) throw new Error(`Character clip missing or empty: ${name}`);
    return [name, clip];
  }));
  const model = gltf.scene;
  const root = new THREE.Group();
  root.add(model);
  model.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(model, true);
  const size = box.getSize(new THREE.Vector3());
  if (!Number.isFinite(size.y) || size.y <= 0) throw new Error('Character has invalid bounds');
  const scale = height / size.y;
  model.scale.multiplyScalar(scale);
  model.position.sub(new THREE.Vector3((box.min.x + box.max.x) / 2, box.min.y, (box.min.z + box.max.z) / 2).multiplyScalar(scale));
  model.traverse((o) => {
    if (o.isSkinnedMesh) { o.castShadow = true; o.frustumCulled = false; }
  });
  root.updateMatrixWorld(true);
  const natural = !motions?.gltf && model.userData.naturalLocomotion?.version === 1 ? model.userData.naturalLocomotion : null;
  let strides = natural ? {walk:natural.walk.distance*scale,run:natural.run.distance*scale} : null;
  if (motions?.gltf) {
    try {
      const names = [motions.walk, motions.run, motions.idle].filter(Boolean);
      const r = retargetClips(motions.gltf, model, names);
      clips.Walk = r[motions.walk].clip; clips.Run = r[motions.run].clip;
      if (motions.idle) clips.Idle = r[motions.idle].clip;
      strides = { walk: r[motions.walk].stride, run: r[motions.run].stride };
    } catch (e) { console.warn('character motions (embedded)', e); }
  }
  const mixer = new THREE.AnimationMixer(model);
  const actions = Object.fromEntries(names.map((name) => {
    const action = mixer.clipAction(clips[name]);
    action.play().setEffectiveWeight(name === 'Idle' ? 1 : 0);
    if (name === 'Walk' || name === 'Run') action.timeScale = 0;
    if (name === 'Jump') {
      action.setLoop(THREE.LoopOnce, 1);
      action.clampWhenFinished = true;
      if(natural)action.timeScale=0;
    }
    return [name, action];
  }));
  const part = () => ({ rotation: { x: 0, z: 0 }, position: { y: 0 } });
  const rig = {
    body: part(), leftLeg: part(), rightLeg: part(), leftKnee: part(), rightKnee: part(),
    leftArm: part(), rightArm: part(), leftForeArm: part(), rightForeArm: part(),
    armRest: 0, stride: .8, legLength: height * .47,
  };
  const armBones = ['RightArm', 'RightForeArm'].map((name) => {
    const bone = model.getObjectByName(name);
    return bone ? { bone, rest: bone.quaternion.clone() } : null;
  });
  let phase = 0, wasGrounded = true, jumpElapsed=0;
  const footPlant=natural?createFootPlant(model,root,natural):null;
  const entryPose=createVehicleEntryPose(model);
  const weights = { Idle: 1, Walk: 0, Run: 0, Jump: 0 };
  const referenceClip = gltf.animations.find((clip) => clip.name === 'GIFReference');
  const referenceAction = referenceClip ? mixer.clipAction(referenceClip) : null;
  let referenceActive = false;
  rig.applyReference = (dt) => {
    if (!referenceAction) return;
    if (!referenceActive) {
      referenceAction.reset().play().setEffectiveWeight(1);
      for (const action of Object.values(actions)) action.setEffectiveWeight(0);
      referenceActive = true;
      footPlant?.reset();
    }
    mixer.update(Math.max(0, Math.min(dt, .1)));
  };
  rig.apply = (dt, idleWeight, { speed = 0, onGround = true, armsOverride = false, travelDistance, groundWorld } = {}) => {
    if (referenceActive) { referenceAction.stop(); referenceActive = false; }
    dt = Math.max(0, Math.min(dt, .1));
    if (!onGround && wasGrounded) { actions.Jump.reset().play();jumpElapsed=0; }
    if(natural&&!onGround){jumpElapsed+=dt;actions.Jump.time=Math.min(jumpElapsed,clips.Jump.duration-.00001);}
    wasGrounded = onGround;
    const travelledSpeed=natural&&Number.isFinite(travelDistance)?Math.max(0,travelDistance)/Math.max(dt,.001):speed;
    const moving = THREE.MathUtils.clamp(1 - idleWeight, 0, 1)*(natural?THREE.MathUtils.smoothstep(travelledSpeed,.02,.4):1);
    const running = THREE.MathUtils.clamp((speed - 3) / 4.5, 0, 1);
    const target = onGround
      ? { Idle: 1 - moving, Walk: moving * (1 - running), Run: moving * running, Jump: 0 }
      : { Idle: 0, Walk: 0, Run: 0, Jump: 1 };
    const smooth = 1 - Math.exp(-18 * dt);
    for (const name of names) {
      weights[name] += (target[name] - weights[name]) * smooth;
      actions[name].setEffectiveWeight(weights[name]);
    }
    if (onGround && speed > .03) {
      const duration = THREE.MathUtils.lerp(clips.Walk.duration, clips.Run.duration, running);
      if (strides) {   // pas de la capture : cadence des pieds, au plus 1,3x celle du clip (pas de bras affolés)
        const stride = THREE.MathUtils.lerp(strides.walk, strides.run, running);
        if (stride > .05) phase = (phase + dt * Math.min(travelledSpeed / stride, MAX_PACE / duration)) % 1;
      } else {
        const nominalSpeed = THREE.MathUtils.lerp(3, 7.5, running);
        phase = (phase + dt / duration * THREE.MathUtils.clamp(speed / nominalSpeed, .25, 1.3)) % 1;
      }
    }
    actions.Walk.time = phase * clips.Walk.duration;
    actions.Run.time = phase * clips.Run.duration;
    mixer.update(dt);
    footPlant?.apply(dt,{phase,running,speed:travelledSpeed,onGround,moving,groundWorld});
    if (armsOverride) {
      root.updateMatrixWorld(true);
      for (let i = 0; i < armBones.length; i++) {
        const entry = armBones[i];
        if (!entry) continue;
        const parent = entry.bone.parent.getWorldQuaternion(new THREE.Quaternion());
        const worldX = new THREE.Vector3(1, 0, 0).applyQuaternion(root.getWorldQuaternion(new THREE.Quaternion()));
        const axis = worldX.applyQuaternion(parent.invert());
        const angle = (i ? rig.rightForeArm : rig.rightArm).rotation.x;
        entry.bone.quaternion.setFromAxisAngle(axis, angle).multiply(entry.rest);
        entry.bone.updateMatrixWorld(true);
      }
    }
  };
  rig.clipState = () => ({ ...weights, phase, jumpTime: actions.Jump.time, ...footPlant?.state() });
  if(entryPose){
    rig.beginVehicleEntry=()=>{if(referenceActive){referenceAction.stop();referenceActive=false;}footPlant?.reset();entryPose.begin();};
    rig.applyVehicleEntry=(dt,pose)=>entryPose.apply(dt,pose);
    rig.endVehicleEntry=()=>{
      mixer.stopAllAction();entryPose.reset();footPlant?.reset();phase=0;wasGrounded=true;
      for(const name of names){weights[name]=name==='Idle'?1:0;actions[name].reset().play().setEffectiveWeight(weights[name]);}
      root.updateWorldMatrix(true,true);
    };
  }
  return { root, rig };
}
