import { updateFacadeDetails } from './nearbyFacadeDetails.js';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { CompositeCollider } from './collision.js';
import { collisionBuilder } from './collisionBuilder.js';
import { loadLandmarks, prepareCityPart, mergeSoups, prepStats, releaseFile, getLandmarkSources, getLoadedFileScene, textureQuality } from './city.js';
import { MemoryCache } from './memoryCache.js';
import { sceneResources, retainedResourceSet, disposeSceneResources, estimateSceneBytes, refreshTextureQuality } from './sceneResources.js';
import { lawnSpotsAsync } from './vegetation.js';
import { freeze, mergeStatic } from './meshUtils.js';
import { PolygonIndex } from './polygonIndex.js';
// placed props that are trees (removed in clearTreeZones)
const TREE_PROP = /^(ficus|palm|tree|plant)/;

// A big city split into tiles (see tools/tile_city.py), streamed around the
// player: tiles within loadRadius are loaded (closest first, one at a time),
// tiles beyond unloadRadius enter a bounded memory cache. Landmarks stream likewise:
// each is loaded once at the start (its footprint, which cuts the tiles'
// buildings under it, and its bounds stay), then only those within
// loadRadius stay in the scene; beyond unloadRadius their preparations are
// retained within the cache budget, then freed in least-recently-used order.
// Tall ones (seen from afar: the mosque) always stay.
//
// options: { tiles: 'path/tiles.json', loadRadius, unloadRadius,
//            landmarks, textures, plants, memoryCacheMB: 256 };
//            upload(root): sends a part's textures to the GPU before it is shown
export class TiledCity {
  constructor(scene, options) {
    this.scene = scene;
    this.options = options;
    this.loadRadius = options.loadRadius ?? 900;
    this.unloadRadius = options.unloadRadius ?? 1400;
    this.collider = new CompositeCollider();
    this.loaded = new Map(); // file -> { group, part, info }
    this.tileRevision = 0; // also catches a replacement with an unchanged tile count
    this.pending = new Map(); // file -> promise
    this.loading = null; // promise of the tile being loaded
    this.memoryEpoch = 0;
    this.memoryCache = new MemoryCache((options.memoryCacheMB ?? 256) * 1024 * 1024);
    this.resourceSnapshots = new WeakMap();   // settled root -> sceneResources (keptResources)
    this.cachedLandmarks = new Map();
    this.loadingSources = new Map();
    this.landmarks = [];
  }

  landmarkDefinition(l) { return JSON.stringify(l.def, (_, v) => v instanceof RegExp ? String(v) : v); }
  landmarkVersion(l) { return `${this.memoryEpoch}:${this.landmarkDefinition(l)}`; }
  tileVersion(info) { return `${this.memoryEpoch}:${JSON.stringify(info)}`; }

  sourceUrls(def) {
    return [...new Set([def.url, def.far].filter(Boolean).flatMap((url) => [url, url.replace(/\.glb$/, '.collision.glb')]))];
  }

  pinSources(def, amount) {
    for (const url of this.sourceUrls(def)) {
      const count = (this.loadingSources.get(url) ?? 0) + amount;
      if (count) this.loadingSources.set(url, count); else this.loadingSources.delete(url);
    }
  }

  // Resource snapshots are only traversed while retaining/disposing an entry,
  // never in the per-frame update loop.
  keptResources() {
    // Settled roots (frozen tiles, attached landmarks, cached entries) don't
    // change: their snapshots are kept per root (a full walk of every loaded
    // tile and landmark at each eviction stalled the game 0.2-0.4 s).
    const groups = [];
    const settled = (root, opts) => {
      let r = this.resourceSnapshots.get(root);
      if (!r) { r = sceneResources([root], opts); this.resourceSnapshots.set(root, r); }
      return r;
    };
    const addLandmark = (root, sources, stable) => {
      if (stable) {
        groups.push(settled(root));
        for (const s of sources ?? []) groups.push(settled(s.scene));
      } else groups.push(sceneResources([root, ...(sources ?? []).map((s) => s.scene)]));
    };
    for (const l of this.landmarks) {
      if (l.root) addLandmark(l.root, l.sources, !l.loading);
      if (l.loadingRoot) addLandmark(l.loadingRoot, getLandmarkSources(l.loadingRoot), false);
    }
    for (const value of this.cachedLandmarks.values()) addLandmark(value.root, value.sources, true);
    for (const value of this.memoryCache.values()) if (value.kind === 'tile') groups.push(settled(value.tile.group, { tile: true }));
    for (const tile of this.loaded.values()) groups.push(settled(tile.group, { tile: true }));
    for (const url of this.loadingSources.keys()) groups.push(sceneResources([getLoadedFileScene(url)]));
    return retainedResourceSet(groups);
  }

  destroyLandmark(value) {
    if (this.cachedLandmarks.get(value.landmark) === value) this.cachedLandmarks.delete(value.landmark);
    const keep = this.keptResources();
    const sources = value.sources ?? [];
    disposeSceneResources(sceneResources([value.root, ...sources.map((s) => s.scene)]), keep);
    for (const source of sources) {
      // Scenes themselves are not GPU resources; inspect whether any other
      // placement/source still owns this exact source scene before releasing.
      const used = this.landmarks.some((l) => (l.root || l.loadingRoot) && (l.sources ?? getLandmarkSources(l.loadingRoot ?? l.root)).some((s) => s.scene === source.scene))
        || [...this.cachedLandmarks.values()].some((v) => v.sources.some((s) => s.scene === source.scene))
        || this.loadingSources.has(source.url) && getLoadedFileScene(source.url) === source.scene;
      if (!used) releaseFile(source.url, source.scene);
    }
  }

  destroyTile(tile) {
    disposeSceneResources(sceneResources([tile.group], { tile: true }), this.keptResources());
  }

  clearMemoryCache() {
    // In-flight/active preparations from before this point may finish, but
    // cannot be put back in the newly invalidated cache afterwards.
    this.memoryEpoch++;
    this.memoryCache.clear();
  }

  setMemoryCacheMB(mb) { this.memoryCache.setBudget(mb * 1024 * 1024); }

  invalidateAsset(url) {
    for (const l of this.landmarks) if (this.sourceUrls(l.def).includes(url) || l.sources?.some((s) => s.url === url)) l.needsFootprintRefresh = true;
    this.clearMemoryCache();
    const urls = new Set([url, url.replace(/\.glb$/, '.collision.glb')]);
    // Live/in-flight assets retain their originals. Once detached they are
    // discarded rather than cached; restart for an immediate visible reload.
    if ([...urls].some((key) => this.loadingSources.has(key)) || this.landmarks.some((l) =>
      (l.root || l.loadingRoot) && (l.sources ?? getLandmarkSources(l.loadingRoot ?? l.root)).some((s) => urls.has(s.url)))) return false;
    releaseFile(url);
    return true;
  }

  async init() {
    const url = this.options.tiles;
    this.base = url.slice(0, url.lastIndexOf('/') + 1);
    this.index = (await (await fetch(url)).json()).tiles;
    this.bounds = new THREE.Box3();
    for (const t of this.index) {
      this.bounds.expandByPoint(new THREE.Vector3(t.minX, t.minY, t.minZ));
      this.bounds.expandByPoint(new THREE.Vector3(t.maxX, t.maxY, t.maxZ));
    }
    this.collider.isPending = (x, z) => this.index.some((t) => inside(t, x, z) && !this.loaded.has(t.file));

    // Props placed by hand (extraProps: urls of [[kind, x, y, z, yaw], ...]),
    // added to the props of the tile they fall in
    const clearProps = new PolygonIndex(this.options.clearZones);
    const clearTrees = new PolygonIndex(this.options.clearTreeZones);
    this.extraProps = (await Promise.all((this.options.extraProps ?? []).map((u) => fetch(u).then((r) => r.json())))).flat()
      .filter(([, x, , z]) => !clearProps.contains(x, z))
      .filter(([kind, x, , z]) => !TREE_PROP.test(kind) || !clearTrees.contains(x, z));
    // Landmarks a few at a time, the far ones freed at once (memory peak)
    const spawn = this.options.playerSpawn ?? new THREE.Vector3();
    const defs = this.options.landmarks ?? [];
    this.landmarks = [];
    for (let i = 0; i < defs.length; i += LANDMARK_BATCH) {
      const batch = defs.slice(i, i + LANDMARK_BATCH);
      const epoch = this.memoryEpoch;
      const versions = batch.map((def) => this.landmarkVersion({ def }));
      const pins = batch.map((def) => ({ url: def.url, far: def.far }));
      pins.forEach((def) => this.pinSources(def, 1));
      let placed;
      try { placed = await loadLandmarks(batch); }
      finally { pins.forEach((def) => this.pinSources(def, -1)); }
      placed.forEach((l, k) => {
        l.def = batch[k];
        l.sources = getLandmarkSources(l.root);
        l.memoryEpoch = epoch; l.memoryVersion = versions[k];
        l.definitionKey = versions[k].slice(versions[k].indexOf(':') + 1);
        l.always = l.bounds.max.y - l.bounds.min.y > ALWAYS_HEIGHT || boxDistance(l.bounds, spawn) < SPAWN_KEEP;
        this.landmarks.push(l);
      });
      for (const l of placed) {
        if (l.always || boxDistance(l.bounds, spawn) < this.loadRadius) {
          await this.options.upload?.(l.root);     // (while loading: not all at once at first sight)
          await this.attachLandmark(l);
        }
        else {
          l.soups = null;
          this.releaseLandmark(l);
        }
      }
    }
  }

  // A landmark's model and collider in the world (its data just loaded)
  async attachLandmark(l) {
    await mergeStatic(l.root);
    const collider = await collisionBuilder.build(mergeSoups(l.soups));
    // shaders compiled in the background before the first draw (else the
    // first frame it is seen waits for the GPU driver: 0.2-0.8 s)
    await this.options.precompile?.(l.root);
    this.scene.add(freeze(l.root));
    // Turning parts (nodes named spin_*: a radar...), turned in update()
    l.spinners = [];
    l.visibilityUnbounded = false;
    l.root.traverse((o) => {
      if (/^spin_/.test(o.name)) l.spinners.push(o);
      // A light can illuminate visible geometry while its own root is offscreen;
      // skinning/custom uncullable nodes can move beyond imported static bounds.
      if (o.isLight || o.isSkinnedMesh || o.frustumCulled === false) l.visibilityUnbounded = true;
    });
    const b = l.bounds;
    l.part = {
      collider,
      minX: b.min.x, maxX: b.max.x, minZ: b.min.z, maxZ: b.max.z, landmark: true,
    };
    this.collider.add(l.part);
    l.sources ??= getLandmarkSources(l.root);
    l.colliders = null;
    l.soups = null;
  }

  // Frees a landmark's model, textures and collider (its footprint and bounds stay)
  releaseLandmark(l) {
    if (!l.root) return;
    const value = { kind: 'landmark', landmark: l, root: l.root, part: l.part,
      spinners: l.spinners, sources: l.sources ?? getLandmarkSources(l.root) };
    this.scene.remove(value.root);
    if (l.part) this.collider.remove(l.part);
    // (2026-11-10) collisionMeshes too: the near meshes of a landmark with a far level, needed only while loading
    // (footprint, collider), but kept on the landmark for good: every LOD landmark ever visited stayed in memory
    // with its geometry (~160 MB measured, growing over a drive)
    l.part = null; l.root = null; l.sources = null; l.spinners = null; l.colliders = null; l.soups = null; l.collisionMeshes = null;
    if (value.part && l.memoryEpoch === this.memoryEpoch && l.memoryVersion === this.landmarkVersion(l)) {
      this.cachedLandmarks.set(l, value);
      const resources = sceneResources([value.root, ...value.sources.map((s) => s.scene)]);
      this.memoryCache.put(l, value, estimateSceneBytes(resources, { collider: value.part.collider }), (v) => this.destroyLandmark(v), l.memoryVersion);
    } else this.destroyLandmark(value);
  }

  // Loads a freed landmark again (its model, its collider)
  showLandmark(l) {
    if (l.root || l.loading) return l.loading;
    const definitionKey = this.landmarkDefinition(l);
    const definitionChanged = l.definitionKey !== undefined && l.definitionKey !== definitionKey;
    if (definitionChanged) this.clearMemoryCache();
    const refreshFootprint = Boolean(l.needsFootprintRefresh || definitionChanged || !l.bounds || !l.bvh);
    const version = this.landmarkVersion(l), epoch = this.memoryEpoch;
    const cached = this.memoryCache.take(l, version);
    if (cached) {
      this.cachedLandmarks.delete(l);
      Object.assign(l, { root: cached.root, part: cached.part, sources: cached.sources, spinners: cached.spinners });
      refreshTextureQuality(l.root, textureQuality.anisotropy);
      this.scene.add(l.root); this.collider.add(l.part);
      return Promise.resolve();
    }
    const pins = { url: l.def.url, far: l.def.far };
    let pinned = true;
    this.pinSources(pins, 1);
    l.loading = loadLandmarks([l.def], { reload: !refreshFootprint }).then(async ([fresh]) => {
      l.loadingRoot = fresh.root;
      await this.options.upload?.(fresh.root);
      l.root = fresh.root;
      l.soups = fresh.soups;
      l.sources = getLandmarkSources(l.root);
      l.memoryEpoch = epoch; l.memoryVersion = version;
      l.definitionKey = definitionKey;
      if (fresh.bounds) {
        l.bounds = fresh.bounds; l.bvh = fresh.bvh; l.minY = fresh.minY;
        l.always ||= fresh.bounds.max.y - fresh.bounds.min.y > ALWAYS_HEIGHT;
      }
      await this.attachLandmark(l);
      if (epoch === this.memoryEpoch) l.needsFootprintRefresh = false;
    }).catch((err) => {
      const failedRoot = l.loadingRoot;
      l.loadingRoot = null;
      this.pinSources(pins, -1); pinned = false;
      if (l.root) this.releaseLandmark(l);
      else if (failedRoot) this.destroyLandmark({ landmark: l, root: failedRoot, sources: getLandmarkSources(failedRoot) });
      console.warn('landmark', l.def.url, err);
    }).finally(() => { l.loadingRoot = null; if (pinned) this.pinSources(pins, -1); l.loading = null; });
    return l.loading;
  }

  // Landmarks in or out by distance, one load at a time
  updateLandmarks(position) {
    if (this.landmarkLoading) return;
    for (const l of this.landmarks) {
      if (l.root && !l.always && boxDistance(l.bounds, position) > this.unloadRadius) this.releaseLandmark(l);
    }
    let next = null, nearest = this.loadRadius;
    for (const l of this.landmarks) {
      if (l.root) continue;
      const d = boxDistance(l.bounds, position);
      if (d < nearest) { nearest = d; next = l; }
    }
    if (next) this.landmarkLoading = this.showLandmark(next).finally(() => { this.landmarkLoading = null; });
  }

  // Loads the tiles and landmarks within radius of a position and waits for
  // them (start, respawn: the rest comes in the background, as one plays)
  async loadAround(position, radius = this.loadRadius) {
    this.detailFocus=position.clone();
    for (const t of this.needed(position)) {
      if (distance(t, position) < radius && !this.loaded.has(t.file)) await this.loadTile(t);
    }
    for (const l of this.landmarks) {
      if (!l.root && boxDistance(l.bounds, position) < radius) await this.showLandmark(l);
    }
  }

  nearSpawn(info) {
    return !!this.options.playerSpawn && distance(info, this.options.playerSpawn) < SPAWN_KEEP;
  }

  // Call every frame with the player's position; loads in the background.
  update(position) {
    this.updateProps(position);
    this.updateLandmarks(position);
    this.turnSpinners();
    for (const [file, tile] of this.loaded) {
      if (distance(tile.info, position) > this.unloadRadius && !this.nearSpawn(tile.info)) this.unloadTile(file);
    }
    if (this.loading) return;
    // Only one tile is loaded at a time: no need to allocate and sort the
    // entire city's candidates every frame (needed() still serves loadAround).
    let next = null, nearest = this.loadRadius;
    for (const t of this.index) {
      if (this.loaded.has(t.file)) continue;
      const d = distance(t, position);
      if (d < nearest) { nearest = d; next = t; }
    }
    if (next) this.loading = this.loadTile(next).finally(() => { this.loading = null; });
  }

  // The landmarks' turning parts: around their own vertical axis (their
  // parents are frozen: their world matrices are set here)
  turnSpinners() {
    const angle = (performance.now() / 1000) * SPIN_SPEED;
    for (const l of this.landmarks) {
      if (!l.root || !l.spinners?.length) continue;
      for (const o of l.spinners) {
        o.quaternion.setFromAxisAngle(UP_AXIS, angle);
        o.updateMatrix();
        o.matrixWorld.multiplyMatrices(o.parent.matrixWorld, o.matrix);
        for (const c of o.children) c.updateMatrixWorld(true);
      }
    }
  }

  // Street furniture, plants and roof equipment (instanced meshes) are
  // costly in numbers: hidden on far tiles, shadows only on the closest.
  updateProps(position) {
    this.detailFocus??=new THREE.Vector3();this.detailFocus.copy(position);
    // (only when the focus has moved a few meters, or tiles came or went)
    const last = this.propsAt;
    if (last && last.n === this.loaded.size && Math.hypot(last.x - position.x, last.z - position.z) < PROPS_STEP) return;
    this.propsAt = { x: position.x, z: position.z, n: this.loaded.size };
    for (const tile of this.loaded.values()) {
      updateFacadeDetails(tile.group,position);
      tile.chunks ??= collectChunks(tile.group);
      for (const o of tile.chunks) {
        const s = o.boundingSphere;
        const c = Math.hypot(s.center.x - position.x, s.center.z - position.z);
        const d = Math.max(0, c - s.radius);
        const lod = o.userData.lod;   // detailed trees: a model per distance range
        if (!lod) {
          o.visible = d < (o.userData.detailDistance ?? PROPS_VISIBLE);
          o.castShadow = o.userData.detailShadow !== false && d < PROPS_SHADOWS;
          continue;
        }
        const [lo, hi] = plantRange(lod);
        if (d >= PROPS_VISIBLE || c + s.radius < lo || d >= hi) o.visible = false;
        else {
          if (d >= lo && c + s.radius < hi) restorePlants(o);
          else sortPlants(o, position, lo, hi);
          o.visible = o.count > 0;
        }
        o.castShadow = d < PROPS_SHADOWS && lod.level === 0;
      }
    }
  }

  // Traffic lights of the loaded tiles within r of (x, z)
  trafficLightsNear(x, z, r) {
    const out = [];
    for (const tile of this.loaded.values()) {
      if (distance(tile.info, { x, z }) > r) continue;
      for (const l of tile.lights ?? []) if (Math.hypot(l.x - x, l.z - z) < r) out.push(l);
    }
    return out;
  }

  needed(position) {
    return this.index
      .map((t) => ({ t, d: distance(t, position) }))
      .filter(({ d }) => d < this.loadRadius)
      .sort((a, b) => a.d - b.d)
      .map(({ t }) => t);
  }

  loadTile(info) {
    if (!this.pending.has(info.file)) {
      this.pending.set(info.file, this.fetchTile(info).finally(() => this.pending.delete(info.file)));
    }
    return this.pending.get(info.file);
  }

  async fetchTile(info) {
    const version = this.tileVersion(info), epoch = this.memoryEpoch;
    const cached = this.memoryCache.take(`tile:${info.file}`, version);
    if (cached) {
      const tile = cached.tile; tile.info = info;
      refreshTextureQuality(tile.group, textureQuality.anisotropy);
      updateFacadeDetails(tile.group,this.detailFocus??new THREE.Vector3((info.minX+info.maxX)/2,0,(info.minZ+info.maxZ)/2),true);
      this.scene.add(tile.group); this.collider.add(tile.part);
      this.loaded.set(info.file, tile); this.propsAt = null;
      this.tileRevision++;
      return;
    }
    const [gltf, props] = await Promise.all([
      new GLTFLoader().loadAsync(this.base + info.file),
      info.props ? fetch(this.base + info.props).then((r) => r.json()) : [],
    ]);
    props.push(...this.extraProps.filter(([, x, , z]) => inside(info, x, z)));
    const group = new THREE.Group();
    group.add(gltf.scene);
    group.updateMatrixWorld(true);
    const soups = await prepareCityPart(gltf.scene, this.options, this.landmarks, group, props);
    await new Promise((resolve) => setTimeout(resolve, 0));
    const t0 = performance.now();
    const collider = await collisionBuilder.build(mergeSoups(soups));
    prepStats.collider = (prepStats.collider ?? 0) + performance.now() - t0;
    prepStats.tiles = (prepStats.tiles ?? 0) + 1;
    const part = {
      collider,
      minX: info.minX, maxX: info.maxX, minZ: info.minZ, maxZ: info.maxZ,
    };
    updateFacadeDetails(group,this.detailFocus??new THREE.Vector3((info.minX+info.maxX)/2,0,(info.minZ+info.maxZ)/2),true);
    await this.options.upload?.(group);
    const lights = props.filter((p) => p[0] === 'trafficlight').map(([, x, , z, yaw]) => ({ x, z, yaw }));
    // the lawns' grass tufts, drawn around the camera (grass.js)
    let grass = null;
    const g = this.options.grass;
    if (g) {
      const lawns = [];
      gltf.scene.traverse((o) => { if (o.isMesh && g.match.test(o.name)) lawns.push(o); });
      grass = await lawnSpotsAsync(lawns, g.density, g.max);
    }
    await this.options.precompile?.(group);
    this.scene.add(freeze(group));
    this.collider.add(part);
    this.loaded.set(info.file, { group, part, info, lights, grass, memoryEpoch: epoch, memoryVersion: version });
    this.tileRevision++;
    this.propsAt = null;
  }

  unloadTile(file) {
    const tile = this.loaded.get(file);
    if (!tile) return;
    this.scene.remove(tile.group);
    this.collider.remove(tile.part);
    this.loaded.delete(file);
    this.tileRevision++;
    this.propsAt = null;
    if (tile.memoryEpoch === this.memoryEpoch && tile.memoryVersion === this.tileVersion(tile.info)) {
      const resources = sceneResources([tile.group], { tile: true });
      this.memoryCache.put(`tile:${file}`, { kind: 'tile', tile }, estimateSceneBytes(resources, { collider: tile.part.collider, arrays: [tile.grass] }), (v) => this.destroyTile(v.tile), tile.memoryVersion);
    } else this.destroyTile(tile);
  }
}

const PROPS_VISIBLE = 260; // m from a chunk's edge (chunks of PROP_CELL m, props.js)
const PROPS_SHADOWS = 50;
const PROPS_STEP = 3;     // m the focus moves before the props are sorted again
// m: trees in their most detailed model nearer than the first, then each
// level up to the next (the last one beyond), tree by tree
const PLANT_LIMITS = [60, 130];

// Distance range [lo, hi) of a tree model ({ level, last }, see vegetation.js)
function plantRange({ level, last }) {
  return [level ? PLANT_LIMITS[level - 1] : 0, last ? Infinity : PLANT_LIMITS[level]];
}

// A tree chunk across a limit keeps only its trees in [lo, hi)
function sortPlants(o, position, lo, hi) {
  const all = o.userData.matrices;
  const out = o.instanceMatrix.array;
  let n = 0;
  for (let i = 0; i < all.length; i += 16) {
    const d = Math.hypot(all[i + 12] - position.x, all[i + 14] - position.z);
    if (d < lo || d >= hi) continue;
    for (let k = 0; k < 16; k++) out[n * 16 + k] = all[i + k];
    n++;
  }
  o.count = n;
  o.instanceMatrix.needsUpdate = true;
  o.userData.sorted = true;
}

function restorePlants(o) {
  if (!o.userData.sorted) return;
  o.userData.sorted = false;
  o.instanceMatrix.array.set(o.userData.matrices);
  o.count = o.userData.matrices.length / 16;
  o.instanceMatrix.needsUpdate = true;
}

function collectChunks(group) {
  const out = [];
  group.traverse((o) => { if (o.userData.chunk) out.push(o); });
  return out;
}

function inside(t, x, z) {
  return x >= t.minX && x <= t.maxX && z >= t.minZ && z <= t.maxZ;
}

const SPIN_SPEED = 1.3;          // rad/s: the turning parts (a radar)
const UP_AXIS = new THREE.Vector3(0, 1, 0);
const LANDMARK_BATCH = 6;     // landmarks loaded at once at the start
const ALWAYS_HEIGHT = 60;     // m: landmarks this tall stay (seen from afar)
const SPAWN_KEEP = 100;       // m: the tiles and landmarks around the spawn stay (respawn at once)

// Distance from a position to a box, seen from above (0 inside)
function boxDistance(b, p) {
  const dx = Math.max(b.min.x - p.x, 0, p.x - b.max.x);
  const dz = Math.max(b.min.z - p.z, 0, p.z - b.max.z);
  return Math.hypot(dx, dz);
}

// Distance from a position to a tile's rectangle (0 inside).
function distance(t, p) {
  const dx = Math.max(t.minX - p.x, 0, p.x - t.maxX);
  const dz = Math.max(t.minZ - p.z, 0, p.z - t.maxZ);
  return Math.hypot(dx, dz);
}
