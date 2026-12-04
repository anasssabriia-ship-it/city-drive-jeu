// Execute only main.js's data/config prefix, stopping BEFORE WebGLRenderer.
import fs from 'node:fs/promises';
import path from 'node:path';
import * as THREE from 'three';
import { PHOTO_FACADE_LAYOUTS } from '../../src/photoFacadeLayouts.js';
import { applyBuildingLods } from '../../src/buildingLods.js';
import { makeGroundWarp, setGroundWarp } from '../../src/groundWarp.js';
const root = path.resolve(new URL('../../',import.meta.url).pathname);
const source = await fs.readFile(path.join(root,'src/main.js'),'utf8');
const prefix = source.slice(source.indexOf('const ENTER_DISTANCE'),source.indexOf('const renderer ='));
const localFetch = async url => {
  const filename = path.resolve(root,String(url));
  if (!filename.startsWith(root + '/')) throw Error('Non-project fetch refused');
  try { const text = await fs.readFile(filename,'utf8'); return {ok:true,json:async()=>JSON.parse(text)}; }
  catch { return {ok:false,json:async()=>{throw Error(`Missing ${url}`)}}; }
};
const AsyncFunction = Object.getPrototypeOf(async function(){}).constructor;
const city = await new AsyncFunction('THREE','PHOTO_FACADE_LAYOUTS','applyBuildingLods','location','fetch','makeGroundWarp','setGroundWarp',prefix+'\nreturn CITY;')(THREE,PHOTO_FACADE_LAYOUTS,applyBuildingLods,{search:''},localFetch,makeGroundWarp,setGroundWarp);
// The only extra landmark definitions appended later inside createCity().
for (const url of city.villaZones ?? []) {
  const zone = await (await localFetch(url)).json();
  for (const c of zone.cells) city.landmarks.push({url:c.url,scale:1,anchor:{model:[0,0,0],world:c.world},keepDebris:true,noCover:true});
}
const report = {scope:'Current data configuration before WebGLRenderer, actual Godot edit/move conditions and LOD catalog, plus createCity villa additions. No GPU/gameplay. Bounds cost audit omits subsequent vertex cuts/terrain warp/instanced procedural details.',
  loadRadius:city.loadRadius,unloadRadius:city.unloadRadius,memoryCacheMB:city.memoryCacheMB??256,playerSpawn:city.playerSpawn,catalog:city.landmarks};
await fs.writeFile(path.join(root,'render-backups/freeze_study_20261109/catalog.json'),JSON.stringify(report,(_,v)=>v instanceof RegExp?String(v):v,2));
console.log('Catalog',report.catalog.length,'definitions; spawn',report.playerSpawn);
