import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {insidePolygon} from '../src/retexture.js';
import {PolygonIndex} from '../src/polygonIndex.js';
const root='render-backups/fluidite_live_20261031/';
const zones=JSON.parse(await readFile(root+'reference_full/zones.json','utf8'));
const roads=JSON.parse(await readFile(zones.roads,'utf8'));
// Reproduce Traffic.load's actual Float32 rounding and early-exit decisions.
const edges=roads.edges.map(e=>({width:e[2]/10,points:new Float32Array(e.slice(5).map(n=>n/10))}));
const run=contains=>{const start=performance.now();let points=0;const widths=new Float32Array(edges.length);for(let n=0;n<edges.length;n++){const e=edges[n];let w=e.width;for(let i=0;i<e.points.length&&w;i+=2){points++;if(contains(e.points[i],e.points[i+1]))w=0}widths[n]=w}return{ms:performance.now()-start,points,widths}};
const original=run((x,z)=>zones.closed.some(p=>insidePolygon(p,x,z)));
const start=performance.now(),index=new PolygonIndex(zones.closed),buildMs=performance.now()-start;
const indexed=run((x,z)=>index.contains(x,z));assert.deepEqual(indexed.widths,original.widths);
const hash=v=>createHash('sha256').update(new Uint8Array(v.buffer)).digest('hex');
const report={scope:'CPU only; actual roads.json and closed zones, no FPS claim',roads:roads.edges.length,polygons:zones.closed.length,original:{ms:original.ms,points:original.points,hash:hash(original.widths)},indexed:{ms:indexed.ms,buildMs,points:indexed.points,hash:hash(indexed.widths),index:index.stats},speedup:original.ms/(indexed.ms+buildMs),closedEdges:Array.from(indexed.widths).filter(w=>w===0).length,allDecisionsIdentical:true};
await writeFile(root+'polygon-benchmark.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));
