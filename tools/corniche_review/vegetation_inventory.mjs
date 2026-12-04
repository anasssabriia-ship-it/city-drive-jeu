import {readFile,writeFile} from 'node:fs/promises';
import {inCornicheVegetationZone,cornicheTreeKind} from '../../src/cornicheVegetation.js';
const main=await readFile('src/main.js','utf8'),props=await readFile('src/props.js','utf8');
const block=main.slice(main.indexOf('    extraProps:'),main.indexOf('    underpass:',main.indexOf('    extraProps:')));
const files=[...new Set([...block.matchAll(/'(assets\/[^']+\.props\.json)'/g)].map(m=>m[1]))].filter(f=>!f.includes('villas/anfa2'));
const table=props.match(/const TREE_KIND\s*=\s*\{([\s\S]*?)\};/)[1],kinds=Object.fromEntries([...table.matchAll(/(\w+):\s*'(tree_\d+)'/g)].map(m=>[m[1],m[2]]));
const palms=[],removed=[],unchanged=[],seen=new Set();
for(const file of files){const list=JSON.parse(await readFile(file));for(const row of list){const [kind,x,y,z,yaw=0]=row;if(!inCornicheVegetationZone(x,z))continue;const resolved=kinds[kind.replace(/_free$/,'')];if(!resolved)continue;const key=[kind,x,y,z,yaw].join(',');if(seen.has(key))continue;seen.add(key);const effective=cornicheTreeKind(resolved,x,z);
 if(!effective)removed.push({file,kind,position:[x,y,z]});else if(effective==='tree_17'||effective==='tree_18')palms.push({file,kind,position:[x,y,z],yaw,height:effective==='tree_18'?25:19});else unchanged.push({file,kind,position:[x,y,z]});}}
const report={scope:'Unique authored extra-prop candidates in the corridor, before city clear-zone filters. Automatic tile/scatter trees additionally follow the runtime policy; these counts are not full-game visibility counts.',radius_m:110,removed_explicit_tree_candidates:removed.length,replaced_explicit_palm_candidates:palms.length,retained_shrub_hedge_candidates:unchanged.length,removed,palms,retained:unchanged};
await writeFile('render-backups/corniche_review_20261109/vegetation.json',JSON.stringify(report,null,2)+'\n');console.log({removed:removed.length,palms:palms.length,shrubs:unchanged.length});
