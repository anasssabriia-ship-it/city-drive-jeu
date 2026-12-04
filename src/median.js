import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { naturalMaterial } from './naturalMaterials.js';
import { selectLod } from './lodSelection.js';
import { cachedPlant } from './vegetation.js';
import { WorldCollider } from './collision.js';
import { mergeSoups } from './city.js';

// Planted medians of boulevards Sidi Mohammed Ben Abdellah and Moulay Youssef
// (laid out by tools/build_median.py and tools/build_moulay_youssef_median.py):
// a raised lawn between curbs, with the agaves, palms, billboard and lamp
// posts cut out of the generated roadside model
// (tools/prepare_median_kit.py, meshes and texture as in the model). Every
// piece has three levels of detail (the model's mesh near, lighter ones
// farther); each kind and level is one instanced mesh, refilled by distance.

const ROAD_Y = 0.05;           // the boulevard's surface
const CURB = 0.22;             // m of curb on each side, on the lawn's level
const NEAR = 40;               // m: the model's own meshes nearer than this
const MID = 130;               // m: lighter meshes up to this, lightest beyond
const VISIBLE = 600;
const SINK = 0.06;             // pieces set a little into the lawn (their cut base)
const REFILL = 0.25;           // s between two refills

export class Median {
  constructor(scene) {
    this.scene = scene;
    this.items = [];
    this.levels = new Map(); // kind -> [InstancedMesh lod0, lod1, lod2]
    this.timer = 0;
    this.heroPalmLevels = null;
    this.heroPalmItems = [];
  }

  // urls: medians laid out by the tools, one file each: { line, width } or
  // { segments: [{ line, widths }] } (a width per point), with height and items
  async load(urls, kitUrl, { envMap, reflections = 0.3 } = {}) {
    const files = await Promise.all([urls].flat().map(async (url) => (await fetch(url)).json()));
    const segments = files.flatMap((f) => f.segments ?? [{ line: f.line, widths: f.line.map(() => f.width) }]);
    const data = { height: files[0].height, items: files.flatMap((f) => f.items) };
    const url = [urls].flat()[0];
    const base = url.slice(0, url.lastIndexOf('/') + 1);
    const kit = await new GLTFLoader().loadAsync(kitUrl);
    kit.scene.updateMatrixWorld(true);

    // --- The raised median: lawn on top, curbs along its edges --------------
    const tex = (file, mirror = true) => {
      const t = new THREE.TextureLoader().load(base + file);
      t.colorSpace = THREE.SRGBColorSpace;
      t.wrapS = t.wrapT = mirror ? THREE.MirroredRepeatWrapping : THREE.RepeatWrapping;
      t.anisotropy = 8;
      return t;
    };
    const lawnMat = new THREE.MeshStandardMaterial({ map: tex('median_lawn.jpg'), roughness: 0.95, envMap, envMapIntensity: reflections });
    const curbMat = new THREE.MeshStandardMaterial({ map: tex('median_curb.jpg'), roughness: 0.85, envMap, envMapIntensity: reflections });
    const top = ROAD_Y + data.height;
    const lawn = { pos: [], uv: [] };
    const curb = { pos: [], uv: [] };
    const quad = (out, a, b, c, d, uva, uvb, uvc, uvd) => {
      out.pos.push(...a, ...b, ...c, ...a, ...c, ...d);
      out.uv.push(...uva, ...uvb, ...uvc, ...uva, ...uvc, ...uvd);
    };
    const LAWN_U = 3.2, LAWN_V = 1.4; // m covered by the lawn image (cut from the model's lawn)
    for (const segment of segments) {
      const line = segment.line.map(([x, z]) => new THREE.Vector2(x, z));
      const halves = segment.widths.map((w) => w / 2);
      // Offsets of the line's points (miter), the length along it
      const side = line.map((p, i) => {
        const a = line[Math.max(0, i - 1)];
        const b = line[Math.min(line.length - 1, i + 1)];
        const d = new THREE.Vector2().subVectors(b, a).normalize();
        return new THREE.Vector2(-d.y, d.x);
      });
      const along = [0];
      for (let i = 1; i < line.length; i++) along.push(along[i - 1] + line[i].distanceTo(line[i - 1]));
      const P = (i, off, y) => [line[i].x + side[i].x * off, y, line[i].y + side[i].y * off];
      for (let i = 0; i + 1 < line.length; i++) {
        const s0 = along[i], s1 = along[i + 1];
        const [h0, h1] = [halves[i], halves[i + 1]];
        const [n0, n1] = [h0 - CURB, h1 - CURB];
        quad(lawn, P(i, -n0, top), P(i + 1, -n1, top), P(i + 1, n1, top), P(i, n0, top),
          [s0 / LAWN_U, -n0 / LAWN_V], [s1 / LAWN_U, -n1 / LAWN_V], [s1 / LAWN_U, n1 / LAWN_V], [s0 / LAWN_U, n0 / LAWN_V]);
        for (const sg of [-1, 1]) {
          // curb top, then its side down to the road
          const [a0, b0] = sg < 0 ? [-h0, -n0] : [n0, h0];
          const [a1, b1] = sg < 0 ? [-h1, -n1] : [n1, h1];
          quad(curb, P(i, a0, top + 0.01), P(i + 1, a1, top + 0.01), P(i + 1, b1, top + 0.01), P(i, b0, top + 0.01),
            [s0, 0], [s1, 0], [s1, 0.25], [s0, 0.25]);
          const [lo, hi] = [ROAD_Y - 0.05, top + 0.01];
          const e0 = P(i, sg * h0, lo), e1 = P(i + 1, sg * h1, lo), f1 = P(i + 1, sg * h1, hi), f0 = P(i, sg * h0, hi);
          if (sg > 0) quad(curb, e0, f0, f1, e1, [s0, 0], [s0, 0.25], [s1, 0.25], [s1, 0]);
          else quad(curb, e0, e1, f1, f0, [s0, 0], [s1, 0], [s1, 0.25], [s0, 0.25]);
        }
      }
      // Ends: curb faces across the median
      for (const i of [0, line.length - 1]) {
        const h = halves[i];
        quad(curb, P(i, -h, ROAD_Y - 0.05), P(i, h, ROAD_Y - 0.05), P(i, h, top + 0.01), P(i, -h, top + 0.01),
          [0, 0], [2 * h, 0], [2 * h, 0.25], [0, 0.25]);
      }
    }
    const mesh = (part, material) => {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(part.pos, 3));
      g.setAttribute('uv', new THREE.Float32BufferAttribute(part.uv, 2));
      g.computeVertexNormals();
      const m = new THREE.Mesh(g, material);
      m.receiveShadow = true;
      m.material.side = THREE.DoubleSide;
      return m;
    };
    const body = new THREE.Group();
    this.lawn=mesh(lawn,lawnMat);
    body.add(this.lawn, mesh(curb, curbMat));
    this.scene.add(body);

    // --- Pieces of the model, instanced per kind and level ----------------------
    const parts = new Map(); // kind -> [ { geometry, material, matrix } per level ]
    kit.scene.traverse((o) => {
      if (!o.isMesh) return;
      const m = /^(.*)_lod(\d)$/.exec(o.name) ?? /^(.*)_lod(\d)$/.exec(o.parent?.name ?? '');
      if (!m) return;
      if (!parts.has(m[1])) parts.set(m[1], []);
      // Atlas is also used by metal street furniture: clone per botanical
      // kind, never turn the shared lamp/sign material into a plant.
      if (/^(palm|agave)/.test(m[1])) {
        o.material=o.material.clone();naturalMaterial(o.material,{leaf:false});
      }
      o.material.envMapIntensity = reflections;
      parts.get(m[1])[+m[2]] = { geometry: o.geometry, material: o.material, matrix: o.matrixWorld.clone() };
    });
    // Each piece stands on the lawn by its lowest point (a palm of the model
    // was cut 1.3 m above its foot and floated)
    const foot = new Map();
    for (const [kind, levels] of parts) {
      const g = levels[0].geometry;
      if (!g.boundingBox) g.computeBoundingBox();
      foot.set(kind, g.boundingBox.clone().applyMatrix4(levels[0].matrix).min.y);
    }
    const byKind = new Map();
    for (const [kind, x, z, yaw] of data.items) {
      if (!parts.has(kind)) continue;
      const matrix = new THREE.Matrix4().makeRotationY(yaw).setPosition(x, top - SINK - Math.max(0, foot.get(kind)), z);
      const item = { kind, x, z, matrix };
      this.items.push(item);
      if (!byKind.has(kind)) byKind.set(kind, []);
      byKind.get(kind).push(item);
    }
    for (const [kind, list] of byKind) {
      const levels = parts.get(kind).map((p, lod) => {
        const inst = new THREE.InstancedMesh(p.geometry, p.material, list.length);
        inst.userData.local = p.matrix;
        inst.count = 0;
        inst.castShadow = lod === 0;
        inst.receiveShadow = true;
        inst.frustumCulled = false;
        this.scene.add(inst);
        return inst;
      });
      this.levels.set(kind, { levels, list });
    }

    const palmKinds=[...this.levels.keys()].filter(k=>/^palm/.test(k));
    if(palmKinds.length){
      const detailed=await cachedPlant({url:'assets/plants/palmier_canaries_grand.glb',height:1}).catch(()=>null);
      if(detailed){
        for(const kind of palmKinds){
          const source=parts.get(kind)[0],bounds=source.geometry.boundingBox.clone().applyMatrix4(source.matrix);
          const height=bounds.max.y-bounds.min.y,scale=height*detailed.scale;
          const adjustment=new THREE.Matrix4().makeTranslation(0,bounds.min.y,0)
            .multiply(new THREE.Matrix4().makeScale(scale,scale,scale));
          for(const it of this.levels.get(kind).list){
            it.heroMatrix=it.matrix.clone().multiply(adjustment);this.heroPalmItems.push(it);
          }
        }
        this.heroPalmLevels=[[],[],[]];
        for(const p of detailed.parts){
          const level=p.lod?.level??0;if(level>2)continue;
          const mat=p.material.clone();naturalMaterial(mat);mat.envMap=envMap;mat.envMapIntensity=reflections;
          const inst=new THREE.InstancedMesh(p.geometry,mat,this.heroPalmItems.length);inst.count=0;inst.visible=false;
          inst.castShadow=level===0;inst.receiveShadow=true;inst.frustumCulled=false;inst.userData.local=p.matrix;
          this.scene.add(inst);this.heroPalmLevels[level].push(inst);
        }
      }
    }

    // --- Collisions: the median's body, trunks and poles as boxes --------------------
    const soups = [];
    const solid = (w, h, l, x, y, z, yaw) => {
      const g = new THREE.BoxGeometry(w, h, l).translate(0, h / 2, 0)
        .applyMatrix4(new THREE.Matrix4().makeRotationY(yaw).setPosition(x, y, z)).toNonIndexed();
      soups.push(g.attributes.position.array);
    };
    for (const { line, widths } of segments) {
      for (let i = 0; i + 1 < line.length; i++) {
        const [ax, az] = line[i], [bx, bz] = line[i + 1];
        const len = Math.hypot(bx - ax, bz - az);
        solid((widths[i] + widths[i + 1]) / 2, data.height + 0.05, len + 0.05, (ax + bx) / 2, ROAD_Y - 0.05, (az + bz) / 2, Math.atan2(bx - ax, bz - az));
      }
    }
    const SIZES = { palm_tall: [0.55, 9], palm_a: [0.45, 7], palm_b: [0.45, 7], lamp: [0.3, 8], billboard: [0.45, 3] };
    for (const it of this.items) {
      const s = SIZES[it.kind];
      if (s) solid(s[0], s[1], s[0], it.x, top, it.z, 0);
    }
    const geo = mergeSoups(soups);
    geo.computeBoundingBox();
    const b = geo.boundingBox;
    this.part = { collider: new WorldCollider(geo), minX: b.min.x, maxX: b.max.x, minZ: b.min.z, maxZ: b.max.z, landmark: true };
    return this;
  }

  // Each piece drawn with the level of detail of its distance
  update(position, dt = 0) {
    this.timer -= dt;
    if (this.timer > 0) return;
    this.timer = REFILL;
    const m = new THREE.Matrix4();
    for (const [kind,{ levels, list }] of this.levels) {

      for (const inst of levels) inst.count = 0;
      for (const it of list) {
        const d = Math.hypot(it.x - position.x, it.z - position.z);
        if (d > VISIBLE) continue;
        if(this.heroPalmLevels && /^palm/.test(kind))continue;
        const inst = levels[d < NEAR ? 0 : d < MID ? 1 : 2] ?? levels[levels.length - 1];
        inst.setMatrixAt(inst.count++, m.multiplyMatrices(it.matrix, inst.userData.local));
      }
      for (const inst of levels) {inst.visible=inst.count>0;inst.instanceMatrix.needsUpdate=true;}
    }
    if(this.heroPalmLevels){
      for(const levels of this.heroPalmLevels)for(const inst of levels)inst.count=0;
      for(const it of this.heroPalmItems){
        const d=Math.hypot(it.x-position.x,it.z-position.z);if(d>VISIBLE)continue;
        const level=selectLod(d,[42,130],it.heroLod,.08);it.heroLod=level;
        for(const inst of this.heroPalmLevels[level])inst.setMatrixAt(inst.count++,m.multiplyMatrices(it.heroMatrix,inst.userData.local));
      }
      for(const levels of this.heroPalmLevels)for(const inst of levels){inst.visible=inst.count>0;inst.instanceMatrix.needsUpdate=true;}
    }
  }
}
