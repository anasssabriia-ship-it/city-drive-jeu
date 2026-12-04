import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { WorldCollider } from './collision.js';
import { mergeSoups, textureQuality } from './city.js';
import { freeze } from './meshUtils.js';
import { selectLod } from './lodSelection.js';

// Detailed building models placed over a zone of the city by
// tools/place_buildings.py (the map's own buildings there are removed by the
// city loader, see `replaceZones`). Drawn as instanced meshes, with four
// levels of detail picked by distance to the camera.

const LOD_DISTANCES = [20, 60, 150, 1300]; // lod0 below 20 m ... lod3 below 1300 m, hidden beyond
const BASE_Y = 0.19;                    // just under the sidewalk surface (0.2)
// Small buildings are hidden sooner: beyond this many times their radius they
// are a few pixels high (a 10 m house: 400 m)
const HIDE_RADII = 40;
const frustum = new THREE.Frustum();
const viewProj = new THREE.Matrix4();
const sphere = new THREE.Sphere();
const eye = new THREE.Vector3();

export class DetailedBuildings {
  // url: the JSON written by tools/place_buildings.py
  constructor(scene, url) {
    this.scene = scene;
    this.url = url;
  }

  // covered(x, z): true where a landmark stands (a model placed in Godot over
  // the zone): the buildings there are left out
  async load(envMap, covered = () => false) {
    const base = this.url.slice(0, this.url.lastIndexOf('/') + 1);
    const data = await (await fetch(this.url)).json();
    this.zone = data.zone;
    const byModel = new Map();
    for (const [name, x, z, yaw, s, k] of data.instances) {
      if (covered(x, z)) continue;
      if (!byModel.has(name)) byModel.set(name, []);
      // T(x, y, z) R(yaw) S(s, s, s k) R(frontYaw)
      const front = new THREE.Matrix4().makeRotationY(data.models[name].frontYaw);
      const m = new THREE.Matrix4()
        .makeTranslation(x, BASE_Y, z)
        .multiply(new THREE.Matrix4().makeRotationY(yaw))
        .multiply(new THREE.Matrix4().makeScale(s, s, s * k))
        .multiply(front);
      byModel.get(name).push({ matrix: m, position: new THREE.Vector3(x, 0, z), radius: 0 });
    }

    this.groups = [];
    const loader = new GLTFLoader();
    const files = new Map();
    const soups = [];
    await Promise.all([...byModel].map(async ([name, items]) => {
      // (several models may be parts of one file, its root nodes: loaded once)
      const def = data.models[name];
      if (!files.has(def.file)) files.set(def.file, loader.loadAsync(base + def.file).then((g) => { g.scene.updateMatrixWorld(true); return g; }));
      const gltf = await files.get(def.file);
      const scope = def.root ? gltf.scene.getObjectByName(def.root) : gltf.scene;
      // Each level: one instanced mesh per material (a level with several
      // materials is a node with one mesh per material)
      const lods = [];
      for (const level of ['lod0', 'lod1', 'lod2', 'lod3']) {
        let node = null;
        scope.traverse((o) => { if (!node && o.name.startsWith(level)) node = o; });
        if (!node) continue;
        const meshes = [];
        node.traverse((o) => { if (o.isMesh) meshes.push(o); });
        lods.push(meshes.map((mesh) => {
          const geometry = mesh.geometry.clone().applyMatrix4(mesh.matrixWorld);
          const material = mesh.material;
          // (sharp at a grazing angle; the game's setting from the start: changed
          // later, the texture is sent to the GPU again, at first sight)
          if (material.map) material.map.anisotropy = textureQuality.anisotropy;
          if (envMap) material.envMap = envMap;
          material.envMapIntensity = 0.45;
          const inst = new THREE.InstancedMesh(geometry, material, items.length);
          inst.count = 0;
          inst.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
          inst.castShadow = level === 'lod0';
          inst.receiveShadow = true;
          inst.frustumCulled = false;
          this.scene.add(freeze(inst));
          return inst;
        }));
      }
      this.groups.push({ name, items, lods });
      // Bounding sphere of each instance, for culling
      const box = new THREE.Box3();
      for (const inst of lods[0]) box.union(new THREE.Box3().setFromBufferAttribute(inst.geometry.attributes.position));
      const sph = box.getBoundingSphere(new THREE.Sphere());
      for (const it of items) {
        const world = sph.clone().applyMatrix4(it.matrix);
        it.position.copy(world.center);
        it.radius = world.radius;
      }
      // Collision: the model's own boxes ([cx, cy, cz, sx, sy, sz] in model
      // meters, e.g. a fuel station you can drive into), or its bounding box
      const boxes = data.models[name].colliders
        ?? [[...box.getCenter(new THREE.Vector3()).toArray(), ...box.getSize(new THREE.Vector3()).multiply(new THREE.Vector3(0.96, 1, 0.96)).toArray()]];
      for (const [cx, cy, cz, sx, sy, sz] of boxes) {
        const geo = new THREE.BoxGeometry(sx, sy, sz).translate(cx, cy, cz).toNonIndexed();
        for (const it of items) soups.push(geo.clone().applyMatrix4(it.matrix).attributes.position.array);
      }
    }));
    this.collider = new WorldCollider(mergeSoups(soups));
    const [minX, maxX, minZ, maxZ] = this.zone;
    this.part = { collider: this.collider, minX: minX - 30, maxX: maxX + 30, minZ: minZ - 30, maxZ: maxZ + 30, landmark: true };
    return this;
  }

  // Call every frame with the camera used for rendering: only the buildings
  // in its view are drawn, each at the level of detail of its distance.
  update(camera) {
    camera.updateMatrixWorld();
    viewProj.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    frustum.setFromProjectionMatrix(viewProj);
    camera.getWorldPosition(eye);
    for (const g of this.groups) {
      // Static buildings: a slot's matrix stays valid until another building
      // occupies it. Recheck visibility/LOD every frame, upload only changes.
      g.selection ??= g.lods.map(() => []);
      g.counts ??= new Uint32Array(g.lods.length);
      g.changed ??= new Uint8Array(g.lods.length);
      const counts = g.counts;
      counts.fill(0);
      g.changed.fill(0);
      for (let item = 0; item < g.items.length; item++) {
        const it = g.items[item];
        if (!frustum.intersectsSphere(sphere.set(it.position, it.radius))) continue;
        const d = Math.max(0, eye.distanceTo(it.position) - it.radius * 0.5);
        if (d > it.radius * HIDE_RADII) continue;
        const level = selectLod(d, LOD_DISTANCES, it.lodLevel);
        it.lodLevel = level;
        if (!g.lods[level]) continue;
        const slot = counts[level];
        if (g.selection[level][slot] !== item) {
          for (const inst of g.lods[level]) inst.setMatrixAt(slot, it.matrix);
          g.selection[level][slot] = item;
          g.changed[level] = 1;
        }
        counts[level]++;
      }
      g.lods.forEach((list, i) => {
        for (const inst of list) {
          // (an empty level is not drawn at all: hundreds of them otherwise
          // still go through the renderer every frame, shadows included)
          inst.visible = counts[i] > 0;
          inst.count = counts[i];
          if (g.changed[i]) inst.instanceMatrix.needsUpdate = true;
        }
      });
    }
  }
}
