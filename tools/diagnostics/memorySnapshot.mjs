import {sceneResources,estimateSceneBytes} from '../../src/sceneResources.js';

// Call between measurements: scene traversal and resource accounting must
// never run inside a measured frame. These are estimates, not VRAM readings.
export function memorySnapshot(game) {
 const roots=[game.scene,...game.city.landmarks.flatMap(l=>(l.sources??[]).map(s=>s.scene))];
 const resources=sceneResources(roots);
 const sum=(items,fn)=>[...items].reduce((s,x)=>s+fn(x),0);
 const landmarks=game.city.landmarks.filter(l=>l.root).map(l=>({
   url:l.def.url,always:l.always,
   estimatedBytes:estimateSceneBytes(sceneResources([l.root,...(l.sources??[]).map(s=>s.scene)]),{collider:l.part?.collider})
 })).sort((a,b)=>b.estimatedBytes-a.estimatedBytes);
 return {note:'Scene plus active GLTF sources, union by identity; excludes inactive cache, unloaded footprint BVHs, browser/native overhead and driver copies. Per-landmark estimates overlap when resources are shared. Decoded pixels/GPU views are estimates, not actual VRAM.',
   cpuArrayBytes:sum(resources.cpuBuffers,b=>b.byteLength),gpuGeometryBytes:sum(resources.gpuViews,v=>v.byteLength),
   decodedPixelsBytes:sum(resources.images,i=>i.data?.byteLength??(i.width??0)*(i.height??0)*4),
   textures:resources.textures.size,images:resources.images.size,
   estimatedSceneBytes:estimateSceneBytes(resources),landmarks};
}
