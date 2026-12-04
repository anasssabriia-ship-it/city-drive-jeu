import * as THREE from 'three';

// Procedural supercar inspired by a yellow Lamborghini Huracán EVO.
// Car frame: +z forward, +x left, y up, origin on the ground at the center.

export const WHEEL_RADIUS = 0.36;
const TRACK = 0.86; // half distance between left and right wheels
const FRONT_AXLE = 1.35;
const REAR_AXLE = -1.3;
const ARCH_RADIUS = 0.47;
const ARCH_Y = 0.3;

function materials(envMap) {
  const std = (opts) => new THREE.MeshStandardMaterial({ envMap, ...opts });
  return {
    paint: std({ color: '#f2b200', metalness: 0.55, roughness: 0.28 }),
    glass: std({ color: '#0d1117', metalness: 0, roughness: 0.05, envMapIntensity: 1.5 }),
    black: std({ color: '#121212', metalness: 0.2, roughness: 0.6 }),
    carbon: std({ color: '#1e1e1e', metalness: 0.5, roughness: 0.4 }),
    head: std({ color: '#ffffff', emissive: '#e8f1ff', emissiveIntensity: 2 }),
    tail: std({ color: '#5a0000', emissive: '#ff1a1a', emissiveIntensity: 0.6 }),
    tire: std({ color: '#151515', roughness: 0.95 }),
    rim: std({ color: '#5b5f63', metalness: 0.9, roughness: 0.3 }),
    spoke: std({ color: '#c9ccd0', metalness: 1, roughness: 0.2 }),
    chrome: std({ color: '#d0d0d0', metalness: 1, roughness: 0.15 }),
  };
}

// Extrudes a side profile (x = length, y = height) across the car width and
// rotates it into the car frame.
function extrudeProfile(shape, width, bevel) {
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: width,
    bevelEnabled: true,
    bevelThickness: bevel,
    bevelSize: bevel * 0.75,
    bevelSegments: 4,
    curveSegments: 20,
  });
  geo.translate(0, 0, -width / 2);
  geo.rotateY(-Math.PI / 2); // profile x -> car z, extrusion z -> car x
  return geo;
}

// Narrows the geometry toward the nose and tail for a wedge-shaped plan view.
function taper(geo, { frontStart, frontScale, rearStart, rearScale, zFront, zRear }) {
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const z = pos.getZ(i);
    let s = 1;
    if (z > frontStart) s = THREE.MathUtils.lerp(1, frontScale, (z - frontStart) / (zFront - frontStart));
    if (z < rearStart) s = THREE.MathUtils.lerp(1, rearScale, (rearStart - z) / (rearStart - zRear));
    pos.setX(i, pos.getX(i) * s);
  }
  geo.computeVertexNormals();
}

function bodyShell(mat) {
  const s = new THREE.Shape();
  s.moveTo(-2.25, 0.2);
  s.lineTo(-2.3, 0.55);
  s.lineTo(-2.28, 0.84); // tail
  s.lineTo(-1.0, 0.9); // engine deck
  s.quadraticCurveTo(0.1, 0.84, 0.95, 0.8); // shoulder line
  s.quadraticCurveTo(1.6, 0.72, 2.05, 0.56); // hood
  s.quadraticCurveTo(2.3, 0.48, 2.32, 0.34); // nose
  s.lineTo(2.25, 0.16); // splitter
  s.lineTo(FRONT_AXLE + ARCH_RADIUS, 0.16);
  s.absarc(FRONT_AXLE, ARCH_Y, ARCH_RADIUS, 0, Math.PI, false);
  s.lineTo(REAR_AXLE + ARCH_RADIUS, 0.18);
  s.absarc(REAR_AXLE, ARCH_Y, ARCH_RADIUS, 0, Math.PI, false);
  s.lineTo(-2.25, 0.2);

  const geo = extrudeProfile(s, 1.86, 0.08);
  taper(geo, { frontStart: 1.5, frontScale: 0.8, rearStart: -1.9, rearScale: 0.92, zFront: 2.4, zRear: -2.4 });
  const m = new THREE.Mesh(geo, mat);
  m.castShadow = true;
  m.receiveShadow = true;
  return m;
}

function greenhouse(m) {
  const s = new THREE.Shape();
  s.moveTo(-1.2, 0.86);
  s.quadraticCurveTo(-0.85, 1.14, -0.45, 1.2); // rear pillar
  s.lineTo(0.15, 1.21); // roof
  s.quadraticCurveTo(0.6, 1.1, 1.05, 0.8); // very raked windshield
  s.lineTo(-1.2, 0.78);

  const group = new THREE.Group();
  const glassGeo = extrudeProfile(s, 1.34, 0.05);
  taper(glassGeo, { frontStart: 0.4, frontScale: 0.88, rearStart: -0.6, rearScale: 0.75, zFront: 1.08, zRear: -1.2 });
  const glass = new THREE.Mesh(glassGeo, m.glass);
  glass.castShadow = true;
  group.add(glass);

  // Painted roof panel over the glass
  const roof = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.03, 0.7), m.paint);
  roof.position.set(0, 1.245, -0.15);
  roof.castShadow = true;
  group.add(roof);
  return group;
}

function details(m) {
  const g = new THREE.Group();
  const add = (geo, mat, x, y, z, rx = 0, ry = 0, rz = 0) => {
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.set(x, y, z);
    mesh.rotation.set(rx, ry, rz);
    g.add(mesh);
    return mesh;
  };

  // --- Front ---
  // Central lower grille and big corner intakes
  add(new THREE.BoxGeometry(0.75, 0.14, 0.04), m.black, 0, 0.28, 2.37);
  for (const side of [1, -1]) {
    add(new THREE.BoxGeometry(0.42, 0.2, 0.04), m.black, side * 0.6, 0.3, 2.33, 0, side * -0.4, side * 0.15);
    // Slim, angled headlight with Y-shaped LED strips
    add(new THREE.BoxGeometry(0.42, 0.05, 0.16), m.black, side * 0.6, 0.6, 2.06, 0.25, side * -0.45);
    add(new THREE.BoxGeometry(0.34, 0.015, 0.02), m.head, side * 0.6, 0.62, 2.13, 0.25, side * -0.45);
    add(new THREE.BoxGeometry(0.16, 0.015, 0.02), m.head, side * 0.66, 0.6, 2.1, 0.25, side * -0.45, side * 0.6);
  }
  // Carbon splitter
  add(new THREE.BoxGeometry(1.8, 0.03, 0.22), m.carbon, 0, 0.15, 2.2);

  // --- Sides ---
  for (const side of [1, -1]) {
    // Side air intake behind the door
    add(new THREE.BoxGeometry(0.04, 0.28, 0.55), m.black, side * 1.0, 0.58, -0.72, -0.45, 0, side * 0.1);
    // Side skirt
    add(new THREE.BoxGeometry(0.06, 0.08, 1.7), m.carbon, side * 0.98, 0.22, 0.02);
    // Mirror on an arm
    add(new THREE.BoxGeometry(0.1, 0.03, 0.05), m.black, side * 0.78, 0.92, 0.78);
    add(new THREE.BoxGeometry(0.2, 0.1, 0.13), m.paint, side * 0.9, 0.95, 0.76, 0, 0, side * -0.1);
    // Door cut line
    add(new THREE.BoxGeometry(0.01, 0.4, 0.01), m.black, side * 0.995, 0.62, 0.5, 0.3);
  }

  // --- Engine cover with louvers ---
  add(new THREE.BoxGeometry(1.05, 0.02, 0.95), m.black, 0, 0.95, -1.6, -0.05);
  for (let i = 0; i < 5; i++) {
    add(new THREE.BoxGeometry(1.0, 0.025, 0.06), m.paint, 0, 0.965, -1.22 - i * 0.18, -0.05);
  }

  // --- Rear ---
  add(new THREE.BoxGeometry(1.75, 0.3, 0.06), m.black, 0, 0.55, -2.33); // rear mesh
  add(new THREE.BoxGeometry(1.5, 0.1, 0.3), m.carbon, 0, 0.22, -2.2); // diffuser
  for (const side of [1, -1]) {
    // Thin taillight strips
    add(new THREE.BoxGeometry(0.55, 0.04, 0.03), m.tail, side * 0.6, 0.76, -2.34);
    add(new THREE.BoxGeometry(0.03, 0.12, 0.03), m.tail, side * 0.86, 0.71, -2.34);
    // Twin exhausts
    for (const dx of [0.12, 0.28]) {
      add(new THREE.CylinderGeometry(0.05, 0.05, 0.06, 14), m.chrome, side * dx, 0.38, -2.34, Math.PI / 2);
    }
  }

  g.traverse((o) => { if (o.isMesh) o.castShadow = true; });
  return g;
}

function wheel(m, side) {
  const spin = new THREE.Group();
  const tire = new THREE.Mesh(new THREE.CylinderGeometry(WHEEL_RADIUS, WHEEL_RADIUS, 0.28, 28), m.tire);
  tire.rotation.z = Math.PI / 2;
  tire.castShadow = true;
  const rim = new THREE.Mesh(new THREE.CylinderGeometry(0.29, 0.29, 0.285, 28), m.rim);
  rim.rotation.z = Math.PI / 2;
  spin.add(tire, rim);

  // 5 twin spokes on the outer face
  const face = side * 0.145;
  const spokeGeo = new THREE.BoxGeometry(0.02, 0.26, 0.045);
  for (let i = 0; i < 5; i++) {
    const arm = new THREE.Group();
    arm.rotation.x = (i / 5) * Math.PI * 2;
    for (const off of [-0.035, 0.035]) {
      const spoke = new THREE.Mesh(spokeGeo, m.spoke);
      spoke.position.set(face, 0.14, off);
      spoke.rotation.x = off * 3;
      arm.add(spoke);
    }
    spin.add(arm);
  }
  const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.03, 12), m.chrome);
  hub.rotation.z = Math.PI / 2;
  hub.position.x = face + side * 0.01;
  spin.add(hub);
  return spin;
}

export function buildCarModel(envMap) {
  const m = materials(envMap);
  const body = new THREE.Group();
  body.add(bodyShell(m.paint), greenhouse(m), details(m));

  const wheels = new THREE.Group();
  const frontPivots = [];
  const spinners = [];
  for (const [x, z] of [[TRACK, FRONT_AXLE], [-TRACK, FRONT_AXLE], [TRACK, REAR_AXLE], [-TRACK, REAR_AXLE]]) {
    const side = Math.sign(x);
    const pivot = new THREE.Group();
    pivot.position.set(x, WHEEL_RADIUS, z);
    const spin = wheel(m, side);
    pivot.add(spin);
    wheels.add(pivot);
    spinners.push(spin);
    if (z > 0) frontPivots.push(pivot);
  }

  return {
    body,
    wheels,
    frontPivots,
    spinners,
    tailMaterial: m.tail,
    lights: null,
    wheelRadius: WHEEL_RADIUS,
    wheelBase: FRONT_AXLE - REAR_AXLE,
    halfWidth: 1.0,
    halfLength: 2.35,
  };
}
