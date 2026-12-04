// Regenerate lightweight startup shader representatives after profiling a new map.
// No authored textures, geometry, GLSL strings or driver-specific keys are shipped.
import {readFile,writeFile} from 'node:fs/promises';
const report=JSON.parse(await readFile(process.argv[2],'utf8'));
const programs=report.instrumentation?.programs??report.programs;
if(!programs?.length)throw Error('No captured streaming programs');
const recipes=new Map();
for(const p of programs){
 let effect;
 if(p.custom==='onBeforeCompile( /* shaderobject, renderer */ ) {}')effect='plain';
 else if(p.custom.endsWith('|natural-v1:1'))effect='leaf';
 else if(p.custom.endsWith('|natural-v1:0'))effect='bark';
 else if(p.custom.endsWith('fx-lmwall-0.7-2'))effect='wall';
 else if(p.custom.endsWith('fx-rooms-metal'))effect='shop';
 else if(p.custom.endsWith('fx-rooms'))effect='room';
 else if(p.custom==='flagWave')effect='flag';
 else throw Error('Unrecognised effect: '+p.custom);
 const {name,...material}=p.spec;
 // A shared material can already own programs for several source geometries.
 // Recover the actual program's attribute flags rather than trusting the
 // first mesh on which that shared material happened to be encountered.
 const parts=p.key.slice(0,-p.custom.length).split(',');
 const mask=Number(parts.at(-4));
 if(!Number.isInteger(mask))throw Error('Unexpected Three.js program key');
 const attributes={...p.attributes};
 for(let channel=1;channel<=3;channel++){
  if(mask&(1<<(12+channel)))attributes['uv'+channel]=2;else delete attributes['uv'+channel];
 }
 if(mask&(1<<16))attributes.tangent=4;else delete attributes.tangent;
 if(material.vertexColors)attributes.color=mask&(1<<12)?4:3;
 const recipe={material,attributes,instanced:!!(mask&(1<<2)),instanceColor:!!(mask&(1<<3)),effect};
 recipes.set(JSON.stringify(recipe),recipe);
}
await writeFile('src/streamingShaderRecipes.json',JSON.stringify([...recipes.values()],null,2)+'\n');
console.log(`${recipes.size} shader representatives`);
