import {readFile,writeFile} from 'node:fs/promises';
import {loadCharacter} from '../morocco_character/shoulder_io.mjs';
import {createSkinProbe,percentiles} from './skin_probe.mjs';

export async function measureEntryDeformation(posesFile){
 const data=JSON.parse(await readFile(posesFile,'utf8')),{gltf:g}=await loadCharacter(process.env.MOROCCO_GLB??new URL('../../assets/characters/morocco/morocco.glb',import.meta.url));g.scene.updateMatrixWorld(true);
 let mesh;g.scene.traverse(o=>{if(o.isSkinnedMesh)mesh=o;});
 const probe=createSkinProbe(mesh),byRegion={},frames=[],worst=[];
 for(const frame of data.frames){
  if(!frame.visible)continue;
  for(const [name,world]of Object.entries(frame.bones))g.scene.getObjectByName(name).matrixWorld.fromArray(world);
  const sample=probe(),regions={};
  for(const [name,ratios]of Object.entries(sample.regions)){const values=byRegion[name]??=[];for(const ratio of ratios)values.push(ratio);regions[name]=percentiles(ratios);}
  for(const spike of sample.spikes)worst.push({...spike,time:frame.time,stage:frame.stage});
  frames.push({time:frame.time,stage:frame.stage,spikes:sample.spikes.length,maxStretch:sample.maxStretch,regions});
 }
 const regions=Object.fromEntries(Object.entries(byRegion).map(([name,ratios])=>[name,percentiles(ratios)]));worst.sort((a,b)=>b.ratio-a.ratio);
 return {frames,regions,visibleSpikes:frames.reduce((n,f)=>n+f.spikes,0),worst:worst.slice(0,15)};
}
if(process.argv[1]?.endsWith('audit_deformation.mjs')){
 const input=process.argv[2]??'tools/vehicle_entry/poses.json',output=process.argv[3]??'tools/vehicle_entry/deformation.json';
 const report=await measureEntryDeformation(input);await writeFile(output,JSON.stringify(report,null,2)+'\n');console.log({visibleSpikes:report.visibleSpikes,regions:report.regions,worst:report.worst.slice(0,3)});
}
