import {test} from 'node:test';
import assert from 'node:assert/strict';
import {realCar} from '../tools/vehicle_entry/model.mjs';

test('the taxi loader keeps the detailed body and four wheels without overlaying alternate LOD shells',async()=>{
 const {car,raw}=await realCar({path:new URL('../assets/traffic/petit_taxi_lite.glb',import.meta.url),length:4.29});
 const j=raw.json;let expected=0,total=0;
 for(const node of j.nodes){
  if(node.mesh===undefined)continue;
  for(const p of j.meshes[node.mesh].primitives){
   const count=j.accessors[p.indices??p.attributes.POSITION].count;total+=count/3;
   if(!/^LOD[1-9](?:_|\b)/i.test(node.name??''))expected+=count/3;
  }
 }
 let actual=0;car.group.traverse(o=>{if(o.isMesh)actual+=(o.geometry.index?.count??o.geometry.attributes.position.count)/3;});
 assert.ok(total>expected*1.2,'fixture must contain alternate LOD geometry');
 assert.equal(actual,expected,'coarse shells or baked stationary wheels were merged into LOD0');
 assert.equal(car.spinners.length,4);assert.equal(car.frontPivots.length,2);
 assert.ok(car.halfLength<2.3&&car.halfWidth<1.1);
});
