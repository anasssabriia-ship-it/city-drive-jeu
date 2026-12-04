import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {launchGame} from '../tools/diagnostics/gameSession.mjs';
import {frameStatistics} from '../tools/diagnostics/performanceStats.mjs';
import {planDrivingRoute,routeTarget,angleDifference} from '../tools/diagnostics/drivingRoutes.mjs';

test('frame statistics include a long freeze in FPS and expose its tail',()=>{
 const r=frameStatistics([...Array(99).fill(20),2020]);
 assert.equal(r.fps,25);assert.equal(r.p95Ms,20);assert.equal(r.p99Ms,20);
 assert.equal(r.worstMs,2020);assert.equal(r.over500ms,1);assert.equal(r.seconds,4);
});
test('frame statistics reject invalid timestamps without mutating the samples',()=>{
 const input=[NaN,0,-1,Infinity,40,20,60],copy=input.slice();
 const r=frameStatistics(input);assert.equal(r.frames,3);assert.equal(r.medianMs,40);
 assert.equal(r.p95Ms,60);assert.equal(r.over50ms,1);assert.deepEqual(input,copy);
 assert.equal(frameStatistics([]).fps,null);
});
function graph(specs){
 const nodes=Array.from({length:10},()=>({edges:[]}));
 const edges=specs.map((s,id)=>({id,width:12,major:true,oneway:0,length:100,...s}));
 for(const e of edges){nodes[e.a].edges.push(e);nodes[e.b].edges.push(e)}
 return {nodes,edges};
}
test('driver route crosses a junction and follows legal lanes, excluding closed roads',()=>{
 const {edges,nodes}=graph([
  {a:0,b:1,pts:[0,0,0,100],oneway:1},
  {a:1,b:2,pts:[0,100,0,500],oneway:1,length:400},
  {a:0,b:3,pts:[0,0,0,600],width:0,length:600},
 ]);
 const r=planDrivingRoute(edges,nodes,{name:'test',x:0,z:20,yaw:0});
 assert.deepEqual(r.edgeIds,[0,1]);assert.ok(r.length>=450);
 assert.ok(r.points.every(p=>p[0]===-2.2));
 for(let i=1;i<r.cum.length;i++)assert.ok(r.cum[i]>r.cum[i-1]);
 const target=routeTarget(r,-2.2,50,15);assert.equal(target.progress,30);
 assert.equal(target.deviation,0);assert.deepEqual(target.point,[-2.2,65]);
});
test('endpoint projections leave a finite drivable start instead of an empty route',()=>{
 const {edges,nodes}=graph([{a:0,b:1,pts:[0,0,0,100],oneway:1}]);
 const r=planDrivingRoute(edges,nodes,{name:'endpoint',x:0,z:100,yaw:0});
 assert.equal(r.length,40);assert.ok(Number.isFinite(r.yaw));
 assert.deepEqual(routeTarget(r,-2.2,100,20).point,[-2.2,100]);
});
test('reverse one-way streets are traversed only in their allowed direction',()=>{
 const {edges,nodes}=graph([{a:0,b:1,pts:[0,0,0,400],length:400,oneway:-1}]);
 const r=planDrivingRoute(edges,nodes,{name:'reverse',x:0,z:300,yaw:Math.PI});
 assert.ok(r.points[1][1]<r.points[0][1]);assert.equal(r.points[0][0],2.2);
 assert.ok(Math.abs(angleDifference(r.yaw,Math.PI))<1e-10);
});
test('disconnected and remote map positions fail explicitly, never fabricate a route',()=>{
 assert.throws(()=>planDrivingRoute([],[],{name:'empty',x:0,z:0,yaw:0}),/No major road/);
 const {edges,nodes}=graph([{a:0,b:1,pts:[0,0,0,100]}]);
 assert.throws(()=>planDrivingRoute(edges,nodes,{name:'far',x:1000,z:1000,yaw:0}),/No major road/);
});
test('audit launcher refuses an occupied debug port instead of controlling another game',async()=>{
 const server=createServer((request,response)=>response.end('{}'));
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 try {
   await assert.rejects(launchGame('/tmp',{port:server.address().port}),/already in use/);
 }finally{server.closeAllConnections();await new Promise(resolve=>server.close(resolve))}
});
