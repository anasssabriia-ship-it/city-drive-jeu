// Exact geometry/lifecycle paths, actual assets. No WebGL or raster decoding.
import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const root = path.resolve(new URL('../../', import.meta.url).pathname);
const out = path.join(root, 'render-backups/freeze_study_20261109');
globalThis.self = globalThis;
globalThis.ProgressEvent ??= class { constructor(type, values) { Object.assign(this, values); } };
function dimensions(b) {
  if (b.readUInt32BE(0) === 0x89504e47) return [b.readUInt32BE(16), b.readUInt32BE(20)];
  if (b[0] === 255 && b[1] === 216) {
    let i = 2;
    while (i + 8 < b.length) {
      while (b[i] === 255) i++;
      const marker = b[i++];
      if ([0xc0, 0xc1, 0xc2, 0xc3, 0xc9, 0xca].includes(marker)) return [b.readUInt16BE(i + 5), b.readUInt16BE(i + 3)];
      const n = b.readUInt16BE(i); if (n < 2) break; i += n;
    }
  }
  throw Error('Unsupported raster header in CPU probe');
}
globalThis.createImageBitmap = async blob => {
  const b = Buffer.from(await blob.arrayBuffer()); const [width, height] = dimensions(b);
  return { width, height, close() { this.width = this.height = 0; } };
};
GLTFLoader.prototype.loadAsync = async function(url) {
  const b = await fs.readFile(path.join(root, url));
  return this.parseAsync(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), '');
};
let source = await fs.readFile(path.join(root, 'src/traffic.js'), 'utf8');
source = source.replace(/from\s+(['"])([^'"]+)\1/g, (_, q, spec) => {
  const url = spec === './props.js' ? 'data:text/javascript,export const trafficLightState=()=>"green";'
    : spec.startsWith('.') ? pathToFileURL(path.join(root, 'src', spec)).href : import.meta.resolve(spec);
  return `from ${JSON.stringify(url)}`;
}) + '\nexport { simplifyModel };';
const { Traffic, simplifyModel } = await import(`data:text/javascript,${encodeURIComponent(source)}`);
const { loadCarModel } = await import(pathToFileURL(path.join(root, 'src/carGltf.js')));
const { Car } = await import(pathToFileURL(path.join(root, 'src/car.js')));
const { estimateSceneBytes, sceneResources } = await import(pathToFileURL(path.join(root, 'src/sceneResources.js')));
const assets = ['assets/car.glb', ...['aventador', 'zhiguli_gta', 'petit_taxi', 'grand_taxi'].map(n => `assets/traffic/${n}.glb`),
  ...['mercedes_s600', 'mercedes_a45', 'tesla_model_s', 'ferrari_ff', 'lamborghini_gallardo', 'honda_civic', 'ford_fusion'].map(n => `assets/cars/${n}.glb`)];
for (const [dir, n] of [['low_poly_cars_pack', 39], ['low-poly_cars', 4], ['zhiguli_soviet_cars', 4]]) for (let i = 0; i < n; i++) assets.push(`assets/traffic/${dir}/car_${String(i).padStart(2, '0')}.glb`);
function cost(geos) {
  const unique = new Set(geos), buffers = new Set(); let tris = 0, gpuAttributeBytes = 0;
  for (const g of unique) {
    tris += (g.index?.count ?? g.attributes.position.count) / 3;
    for (const a of [g.index, ...Object.values(g.attributes)].filter(Boolean)) {
      const v = a.isInterleavedBufferAttribute ? a.data.array : a.array;
      gpuAttributeBytes += v.byteLength; buffers.add(v.buffer);
    }
  }
  return { geometries: unique.size, triangles: tris, cpuBackingBytes: [...buffers].reduce((s,b) => s + b.byteLength, 0), attributeBytes: gpuAttributeBytes };
}
function geometries(root) { const a = []; root.traverse(o => { if (o.isMesh) a.push(o.geometry); }); return a; }
const results = []; let lifecycle = null, dentLifecycle = null;
for (const url of assets) {
  const t0 = performance.now();
  let base = await loadCarModel(url, null); const t1 = performance.now();
  let model = simplifyModel(base); const t2 = performance.now();
  const near = [...model.bodyMeshes, ...model.wheelMeshes.flatMap(w => w.meshes)].map(m => m.geometry);
  const far = model.farMeshes.map(m => m.geometry); const baseGeos = [...geometries(model.body), ...geometries(model.wheels)];
  const row = { url, diskBytes: (await fs.stat(path.join(root,url))).size, loadAndPrepareCpuMs: t1-t0, trafficPrepareCpuMs: t2-t1,
    base: cost(baseGeos), near: cost(near), far: cost(far), retainedGeometry: cost([...baseGeos, ...near, ...far]) };
  row.transmissiveNear = [...model.bodyMeshes,...model.wheelMeshes.flatMap(w=>w.meshes)].filter(m=>m.material.transmission>0).map(m=>({name:m.material.name,transmission:m.material.transmission,doubleSided:m.material.side===THREE.DoubleSide,triangles:(m.geometry.index?.count??m.geometry.attributes.position.count)/3}));
  row.transmissiveFar = model.farMeshes.filter(m=>m.material.transmission>0).map(m=>({name:m.material.name,transmission:m.material.transmission,doubleSided:m.material.side===THREE.DoubleSide,triangles:(m.geometry.index?.count??m.geometry.attributes.position.count)/3}));
  results.push(row); console.log(url, 'near/far tris', row.near.triangles, row.far.triangles, 'retained MiB', (row.retainedGeometry.cpuBackingBytes/1048576).toFixed(2));
  if (url === 'assets/traffic/aventador.glb') {
    const traffic = new Traffic(new THREE.Scene(), null, null); traffic.families = [[{ ...model, keepColors: false }]]; traffic.familyWeights = [1];
    const warm = traffic.warmGroup(); let warmPaintMap = false;
    warm.traverse(o => { if (o.isMesh && o.material.map === model.paint.map) warmPaintMap = true; });
    const widthBefore = model.paint.map?.image?.width;
    // Reproduce the code's state after CITY.upload closes the decoded bitmap.
    model.paint.map?.image?.close();
    const car = { pos: new THREE.Vector3(), yaw: 0 }; traffic.makeVisual(car);
    let disposed = 0; car.paintMaterial.addEventListener('dispose', () => disposed++); traffic.removeCar(car);
    lifecycle = { source: url, imageWidthBefore: widthBefore, imageWidthAfterClose: model.paint.map?.image?.width,
      prewarmedPaintHadAtlas: warmPaintMap, spawnedPaintHasAtlas: !!car.paintMaterial.map, ownedPaintDisposeEventsOnRemoval: disposed };
  }
  if (url === 'assets/cars/mercedes_s600.glb') {
    const scene = new THREE.Scene(); const traffic = new Traffic(scene,null,null);
    const physics=traffic.physicsModel(model);const car=Object.assign(Object.create(Car.prototype),{body:physics.body,halfWidth:physics.halfWidth,halfLength:physics.halfLength,yaw:0,group:new THREE.Group()});
    car.group.add(physics.body,physics.wheels);scene.add(car.group);
    const t0=performance.now();car.dent(1,0,.08);const ms=performance.now()-t0;
    const owned=[];car.body.traverse(o=>{if(o.isMesh&&o.userData.rest)owned.push(o.geometry)});
    let events=0;for(const g of owned)g.addEventListener('dispose',()=>events++);
    const main=await fs.readFile(path.join(root,'src/main.js'),'utf8'),start=main.indexOf('function removeCar(v) {');
    const removeSource=main.slice(start,main.indexOf('\nfunction explode(',start));
    const vehicles=[car];new Function('scene','vehicleEntry','vehicles',removeSource+'\nreturn removeCar;')(scene,{active:null},vehicles)(car);
    dentLifecycle={source:url,scope:'Actual Car.dent method on real traffic-derived physics geometry, followed by current main.js removeCar; constructor/blinkers omitted, no GPU allocation.',dentCpuMs:ms,ownedClonedGeometries:owned.length,ownedGeometryBytes:cost(owned).cpuBackingBytes,ownedGeometryDisposeEvents:events,removedFromVehicles:!vehicles.includes(car)};
  }
  // Avoid retaining all assets during this audit; the game retains all families.
  base = model = null; globalThis.gc?.();
}
const map = new THREE.Texture({width:2048,height:2048}); const mesh = new THREE.Mesh(new THREE.BoxGeometry(), new THREE.MeshStandardMaterial({map}));
const estimateBeforeClose = estimateSceneBytes(sceneResources([mesh])); map.image.width = map.image.height = 0;
const estimateAfterClose = estimateSceneBytes(sceneResources([mesh]));
const report = { scope: 'CPU execution of the actual loadCarModel/simplifyModel/warmGroup/makeVisual/removeCar and resource accounting, with real asset geometry and PBR metadata. Raster pixels not decoded: true image dimensions retained, averageColor falls back to white. Traffic-light dependency stubbed. No WebGL, GPU timings, rendered appearance or FPS measured. Times are single noisy CPU samples including disk/JSON parsing; geometry counts and buffer sizes are exact for these paths.',
  assetCount: results.length, assets: results, lifecycle, dentLifecycle, closedBitmapCacheAccounting: { dimension: 2048, estimateBeforeClose, estimateAfterClose, expectedStillResidentGpuBytes: Math.ceil(2048*2048*4*4/3) } };
await fs.writeFile(path.join(out,'traffic-probe.json'), JSON.stringify(report,null,2));
