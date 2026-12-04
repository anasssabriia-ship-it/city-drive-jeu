import * as THREE from 'three';
import { characterLoader, isSkinned, buildSkinnedCharacter } from './skinnedCharacter.js';
import { buildEmbeddedCharacter } from './embeddedCharacter.js';

// Loads a static (unrigged) humanoid in A-pose or T-pose and gives it a
// simple procedural skeleton so it can be animated. The model must face +z
// with y up. Each vertex is attached to the nearest bone segment, blended
// between the two closest ones so joints bend smoothly.
//
// Joint positions are fractions of the character height and fit a typical
// adult proportion; the hands are found as the vertices farthest from the
// center line.

const JOINTS = {
  hips: 0.47,
  knee: 0.255,
  ankle: 0.03,
  legX: 0.055,
  shoulderX: 0.115,
  shoulderY: 0.79,
  neck: 0.78,
  chest: 0.7,
};
// Meshes whose material matches this follow the hips only (skirts, belts...)
const HIPS_ONLY_RE = /skirt|cloth|cape/i;

// motions: { url, walk, run, walkSpeed, runSpeed }: walk/run cycles of another rig (skinnedCharacter.js)
export async function loadCharacterModel(url, { height = 1.85, idle = null, still = false, walk = null, walkSpeed, armsDown = null, motions = null, embeddedLocomotion = false } = {}) {
  const [gltf, motionGltf] = await Promise.all([
    characterLoader().loadAsync(url),
    motions ? characterLoader().loadAsync(motions.url).catch((e) => { console.warn('character motions', e); return null; }) : null,
  ]);
  if (motions) motions = motionGltf ? { ...motions, gltf: motionGltf } : null;
  if (embeddedLocomotion) return buildEmbeddedCharacter(gltf, height, motions);
  // Rigged models (Mixamo...) keep their own skeleton and animation
  if (isSkinned(gltf)) return buildSkinnedCharacter(gltf, height, { idle, still, walk, walkSpeed, armsDown, motions });
  gltf.scene.updateMatrixWorld(true);

  const parts = [];
  gltf.scene.traverse((m) => {
    if (m.isMesh) parts.push({ geo: m.geometry.clone().applyMatrix4(m.matrixWorld), material: m.material });
  });

  // Scale to the wanted height, feet on the ground, centered
  const box = new THREE.Box3();
  for (const p of parts) box.union(bounds(p.geo));
  const scale = height / (box.max.y - box.min.y);
  const center = box.getCenter(new THREE.Vector3());
  const fit = new THREE.Matrix4()
    .makeScale(scale, scale, scale)
    .multiply(new THREE.Matrix4().makeTranslation(-center.x, -box.min.y, -center.z));
  for (const p of parts) p.geo.applyMatrix4(fit);

  const H = height;
  const hand = farthestVertex(parts);
  const j = {
    hips: new THREE.Vector3(0, JOINTS.hips * H, 0),
    chest: new THREE.Vector3(0, JOINTS.chest * H, 0),
    neck: new THREE.Vector3(0, JOINTS.neck * H, 0),
    top: new THREE.Vector3(0, H, 0),
    upLeg: new THREE.Vector3(JOINTS.legX * H, JOINTS.hips * H, 0),
    knee: new THREE.Vector3(JOINTS.legX * H * 1.15, JOINTS.knee * H, 0),
    ankle: new THREE.Vector3(JOINTS.legX * H * 1.25, JOINTS.ankle * H, 0),
    shoulder: new THREE.Vector3(JOINTS.shoulderX * H, JOINTS.shoulderY * H, 0),
    hand: new THREE.Vector3(Math.abs(hand.x), hand.y, 0),
  };
  j.elbow = j.shoulder.clone().lerp(j.hand, 0.5);
  const mirror = (v) => new THREE.Vector3(-v.x, v.y, v.z);

  // Skeleton
  const bone = (name, at, parent) => {
    const b = new THREE.Bone();
    b.name = name;
    b.userData.at = at.clone();
    b.position.copy(parent ? at.clone().sub(parent.userData.at) : at);
    parent?.add(b);
    return b;
  };
  const hips = bone('hips', j.hips, null);
  const spine = bone('spine', j.hips, hips);
  const head = bone('head', j.neck, spine);
  const leftUpLeg = bone('leftUpLeg', j.upLeg, hips);
  const leftLeg = bone('leftLeg', j.knee, leftUpLeg);
  const rightUpLeg = bone('rightUpLeg', mirror(j.upLeg), hips);
  const rightLeg = bone('rightLeg', mirror(j.knee), rightUpLeg);
  const leftArm = bone('leftArm', j.shoulder, spine);
  const leftForeArm = bone('leftForeArm', j.elbow, leftArm);
  const rightArm = bone('rightArm', mirror(j.shoulder), spine);
  const rightForeArm = bone('rightForeArm', mirror(j.elbow), rightArm);
  const bones = [hips, spine, head, leftUpLeg, leftLeg, rightUpLeg, rightLeg, leftArm, leftForeArm, rightArm, rightForeArm];

  // Bone segments used to attach vertices: [bone index, from, to]
  const segments = [
    [1, j.hips, j.chest],
    [1, j.chest, j.neck],
    [2, j.neck, j.top],
    [3, j.upLeg, j.knee],
    [4, j.knee, j.ankle],
    [5, mirror(j.upLeg), mirror(j.knee)],
    [6, mirror(j.knee), mirror(j.ankle)],
    [7, j.shoulder, j.elbow],
    [8, j.elbow, j.hand],
    [9, mirror(j.shoulder), mirror(j.elbow)],
    [10, mirror(j.elbow), mirror(j.hand)],
  ];

  const root = new THREE.Group();
  root.add(hips);
  root.updateMatrixWorld(true);
  const skeleton = new THREE.Skeleton(bones);

  for (const p of parts) {
    const hipsOnly = HIPS_ONLY_RE.test(p.material.name ?? '');
    skinGeometry(p.geo, segments, hipsOnly ? 0 : null);
    const mesh = new THREE.SkinnedMesh(p.geo, p.material);
    mesh.castShadow = true;
    mesh.frustumCulled = false; // bounds don't follow the animated pose
    root.add(mesh);
    mesh.bind(skeleton);
  }

  // Bring the arms down from the A/T-pose to hang along the body
  const armAngle = Math.atan2(j.shoulder.y - j.hand.y, j.hand.x - j.shoulder.x);
  const armRest = Math.max(0, Math.PI / 2 - 0.2 - armAngle);

  return {
    root,
    rig: {
      body: hips,
      leftLeg: leftUpLeg,
      rightLeg: rightUpLeg,
      leftKnee: leftLeg,
      rightKnee: rightLeg,
      leftArm,
      rightArm,
      leftForeArm,
      rightForeArm,
      armRest,
      stride: 0.75,
      legLength: j.upLeg.y - j.ankle.y,
    },
  };
}

function bounds(geo) {
  geo.computeBoundingBox();
  return geo.boundingBox.clone();
}

function farthestVertex(parts) {
  let best = new THREE.Vector3();
  const v = new THREE.Vector3();
  for (const p of parts) {
    const pos = p.geo.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i);
      if (Math.abs(v.x) > Math.abs(best.x)) best.copy(v);
    }
  }
  return best;
}

const seg = new THREE.Line3();
const closest = new THREE.Vector3();
const vertex = new THREE.Vector3();

// Writes skinIndex/skinWeight: each vertex follows its two nearest bone
// segments, weighted by inverse distance. fixedBone forces a single bone.
function skinGeometry(geo, segments, fixedBone) {
  const pos = geo.attributes.position;
  const indices = new Uint16Array(pos.count * 4);
  const weights = new Float32Array(pos.count * 4);
  for (let i = 0; i < pos.count; i++) {
    if (fixedBone !== null) {
      indices[i * 4] = fixedBone;
      weights[i * 4] = 1;
      continue;
    }
    vertex.fromBufferAttribute(pos, i).setZ(0);
    let b1 = 0, d1 = Infinity, b2 = 0, d2 = Infinity;
    for (const [boneIndex, from, to] of segments) {
      seg.set(from, to).closestPointToPoint(vertex, true, closest);
      const d = closest.distanceTo(vertex);
      if (d < d1) {
        if (boneIndex !== b1) { b2 = b1; d2 = d1; }
        b1 = boneIndex; d1 = d;
      } else if (d < d2 && boneIndex !== b1) {
        b2 = boneIndex; d2 = d;
      }
    }
    // Blend only near the boundary between two bones
    const w2 = d2 === Infinity ? 0 : THREE.MathUtils.clamp(0.5 - (d2 - d1) / 0.12, 0, 0.5);
    indices[i * 4] = b1;
    indices[i * 4 + 1] = b2;
    weights[i * 4] = 1 - w2;
    weights[i * 4 + 1] = w2;
  }
  geo.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(indices, 4));
  geo.setAttribute('skinWeight', new THREE.Float32BufferAttribute(weights, 4));
}
