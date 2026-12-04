// Lane centres and junction guidance, in metres. Inspired by REDRIVER2's
// GetNodePos/CivSteerAngle (SoapyMan, MIT); original implementation for this map.
import {CatmullRomCurve3,Vector3} from 'three';
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const centers=new WeakMap(),lanes=new WeakMap();
const recent=new Map(),CACHE_LIMIT=512;
function remember(edge){
 recent.delete(edge);recent.set(edge,true);
 if(recent.size>CACHE_LIMIT){const oldest=recent.keys().next().value;recent.delete(oldest);centers.delete(oldest);lanes.delete(oldest)}
}
function simplify(points,tolerance){
 const keep=new Set([0,points.length-1]),stack=[[0,points.length-1]];
 while(stack.length){
  const [start,end]=stack.pop(),a=points[start],b=points[end],dx=b.x-a.x,dz=b.z-a.z,length=dx*dx+dz*dz;
  let distance=tolerance*tolerance,index=-1;
  for(let i=start+1;i<end;i++){
   const p=points[i],t=length?clamp(((p.x-a.x)*dx+(p.z-a.z)*dz)/length,0,1):0;
   const d=(p.x-a.x-dx*t)**2+(p.z-a.z-dz*t)**2;
   if(d>distance){distance=d;index=i}
  }
  if(index>=0){keep.add(index);stack.push([start,index],[index,end])}
 }
 return [...keep].sort((a,b)=>a-b).map(i=>points[i]);
}
function curveData(points,nominal){
 if(points.length<2)throw Error('A road curve needs two distinct positions');
 const closed=points.length>3&&points[0].distanceTo(points.at(-1))<.05;
 if(closed)points=points.slice(0,-1);
 const curve=new CatmullRomCurve3(points,closed,'centripetal');
 curve.arcLengthDivisions=clamp(Math.ceil(nominal*1.5),64,2048);curve.updateArcLengths();
 const length=curve.getLength(),count=clamp(Math.ceil(length),16,512),samples=[];
 for(let i=0;i<=count;i++)samples.push(curve.getPointAt(i/count));
 const curvature=new Float64Array(count+1);let maxCurvature=0;
 for(let i=1;i<count;i++){
  const a=samples[i-1],b=samples[i],c=samples[i+1],ab=a.distanceTo(b),bc=b.distanceTo(c),ac=a.distanceTo(c);
  curvature[i]=2*Math.abs((b.x-a.x)*(c.z-a.z)-(b.z-a.z)*(c.x-a.x))/Math.max(1e-9,ab*bc*ac);
  maxCurvature=Math.max(maxCurvature,curvature[i]);
 }
 curvature[0]=curvature[1];curvature[count]=curvature[count-1];
 return {curve,length,count,samples,curvature,maxCurvature};
}
function centerData(edge){
 remember(edge);
 if(centers.has(edge))return centers.get(edge);
 const points=[];
 for(let i=0;i<edge.pts.length;i+=2){const p=new Vector3(edge.pts[i],0,edge.pts[i+1]);if(!points.length||p.distanceTo(points.at(-1))>.01)points.push(p)}
 const reduced=simplify(points,clamp(edge.width/8,.65,2));
 const data=curveData(reduced,edge.length);centers.set(edge,data);return data;
}
export function laneOffset(edge) {
 if(Number.isFinite(edge.lane))return edge.lane;
 const carriageway=edge.width/(edge.oneway?1:2);
 const lanes=Math.max(1,Math.floor((carriageway+.15)/3));
 const laneWidth=carriageway/lanes;
 // Lane centre, leaving the curb lane for parked cars on wide boulevards.
 // A single one-way lane stays centred, away from the pavement.
 let offset=edge.width/2-laneWidth/2-(lanes>=3?laneWidth:0);
 const curvature=centerData(edge).maxCurvature,safe=curvature>0?.55/curvature:Infinity;
 // Wide widths near tight bends must not offset the path past its centre
 // of curvature, which reverses its tangent. Prefer a legal inner lane.
 while(offset>safe&&offset-laneWidth>=-(edge.oneway?edge.width/2:0)+laneWidth/2-.01)offset-=laneWidth;
 if(Math.abs(offset)>safe)offset=Math.sign(offset)*safe;
 return offset;
}
function laneData(edge,dir){
 remember(edge);
 let cache=lanes.get(edge);if(!cache||cache.override!==edge.lane){cache={override:edge.lane};lanes.set(edge,cache)}
 if(cache[dir])return cache[dir];
 const center=centerData(edge),offset=laneOffset(edge),points=[];
 for(let i=0;i<=center.count;i++){
  const p=center.samples[i].clone(),t=center.curve.getTangentAt(i/center.count);
  p.x-=t.z*offset*dir;p.z+=t.x*offset*dir;points.push(p);
 }
 const data=curveData(points,center.length);cache[dir]=data;return data;
}
export function lanePoint(edge,dir,s) {
 const path=laneData(edge,dir),fraction=clamp(s/edge.length,0,1),t=dir>0?fraction:1-fraction;
 const p=path.curve.getPointAt(t),tangent=path.curve.getTangentAt(t);
 return {x:p.x,z:p.z,fx:tangent.x*dir,fz:tangent.z*dir};
}
export const laneScale=(edge,dir)=>laneData(edge,dir).length/edge.length;
export function laneSpeedLimit(edge,dir,s,speed){
 const data=laneData(edge,dir),at=s/edge.length*data.length,ahead=Math.max(14,speed*speed/5+speed*.6+4);
 const start=Math.floor(at/data.length*data.count),end=Math.min(data.count,Math.ceil((at+ahead)/data.length*data.count));let limit=Infinity;
 for(let i=start;i<=end;i++){
  const index=dir>0?i:data.count-i,distance=Math.max(0,i/data.count*data.length-at-4);
  limit=Math.min(limit,Math.sqrt(2.5/Math.max(.001,data.curvature[index])+5*distance));
 }
 return limit;
}
function bezier(points,t) {
 const u=1-t,[a,b,c,d]=points;
 return {x:u*u*u*a.x+3*u*u*t*b.x+3*u*t*t*c.x+t*t*t*d.x,z:u*u*u*a.z+3*u*u*t*b.z+3*u*t*t*c.z+t*t*t*d.z};
}
export function junctionPath(edge,dir,next,minimumStart=0) {
 const incoming=Math.min(10/laneScale(edge,dir),edge.length*.9,Math.max(0,edge.length-minimumStart)),outgoing=Math.min(10/laneScale(next.edge,next.dir),next.edge.length*.35);
 const startS=edge.length-incoming,endS=outgoing,a=lanePoint(edge,dir,startS),d=lanePoint(next.edge,next.dir,endS);
 const distance=Math.hypot(d.x-a.x,d.z-a.z),handle=Math.max(.05,distance*.48);
 const points=[a,{x:a.x+a.fx*handle,z:a.z+a.fz*handle},{x:d.x-d.fx*handle,z:d.z-d.fz*handle},d];
 const samples=[bezier(points,0)],cum=[0];let curvature=0;
 for(let i=1;i<=40;i++){const p=bezier(points,i/40),q=samples.at(-1);cum.push(cum.at(-1)+Math.hypot(p.x-q.x,p.z-q.z));samples.push(p)}
 for(let i=1;i<samples.length-1;i++){
  const a=samples[i-1],b=samples[i],c=samples[i+1],ab=Math.hypot(b.x-a.x,b.z-a.z),bc=Math.hypot(c.x-b.x,c.z-b.z),ac=Math.hypot(c.x-a.x,c.z-a.z);
  curvature=Math.max(curvature,2*Math.abs((b.x-a.x)*(c.z-a.z)-(b.z-a.z)*(c.x-a.x))/Math.max(1e-6,ab*bc*ac));
 }
 const speed=Math.min(clamp(Math.sqrt(2.5/Math.max(.001,curvature)),.6,18),laneSpeedLimit(next.edge,next.dir,endS,18));
 return {points,cum,length:cum.at(-1),startS,endS,speed};
}
export function junctionPoint(path,distance) {
 distance=clamp(distance,0,path.length);let i=0;while(i<39&&path.cum[i+1]<distance)i++;
 const t=(i+(distance-path.cum[i])/(path.cum[i+1]-path.cum[i]||1))/40,p=bezier(path.points,t),[a,b,c,d]=path.points,u=1-t;
 const dx=3*u*u*(b.x-a.x)+6*u*t*(c.x-b.x)+3*t*t*(d.x-c.x),dz=3*u*u*(b.z-a.z)+6*u*t*(c.z-b.z)+3*t*t*(d.z-c.z),n=Math.hypot(dx,dz)||1;
 return {...p,fx:dx/n,fz:dz/n};
}
