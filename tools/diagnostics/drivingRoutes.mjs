const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
export const angleDifference=(a,b)=>Math.atan2(Math.sin(a-b),Math.cos(a-b));
function line(edge,dir) {
  const p=[];for(let i=0;i<edge.pts.length;i+=2)p.push([edge.pts[i],edge.pts[i+1]]);
  return dir===1?p:p.reverse();
}
function project(points,x,z) {
  let best={distance:Infinity};
  for(let i=0;i<points.length-1;i++) {
    const a=points[i],b=points[i+1],dx=b[0]-a[0],dz=b[1]-a[1],len=Math.hypot(dx,dz);if(len<.01)continue;
    const t=clamp(((x-a[0])*dx+(z-a[1])*dz)/(len*len),0,1);
    const px=a[0]+dx*t,pz=a[1]+dz*t,d=Math.hypot(x-px,z-pz);
    if(d<best.distance)best={distance:d,index:i,t,point:[px,pz],yaw:Math.atan2(dx,dz)};
  }
  return best;
}

export function planDrivingRoute(edges,nodes,spot,length=450) {
  let seed=null;
  for(const edge of edges) {
    if(edge.width<8||edge.length<10||!edge.major)continue;
    for(const dir of edge.oneway?[edge.oneway]:[1,-1]) {
      const points=line(edge,dir),p=project(points,spot.x,spot.z);
      // Leave enough road ahead when the requested landmark is at a junction.
      // A duplicate projected endpoint otherwise gives a fictitious heading.
      if(p.index===points.length-2&&p.t>.95) {
        const a=points[p.index],b=points[p.index+1],n=Math.hypot(b[0]-a[0],b[1]-a[1]);
        p.t=Math.max(0,1-40/n);p.point=[a[0]+(b[0]-a[0])*p.t,a[1]+(b[1]-a[1])*p.t];
        p.distance=Math.hypot(p.point[0]-spot.x,p.point[1]-spot.z);
      }
      const score=p.distance+Math.abs(angleDifference(p.yaw,spot.yaw))*40;
      if(!seed||score<seed.score)seed={edge,dir,points,p,score};
    }
  }
  if(!seed||seed.p.distance>300)throw Error('No major road near '+spot.name);
  let edge=seed.edge,dir=seed.dir,points=[seed.p.point,...seed.points.slice(seed.p.index+1)].filter((p,i,ps)=>i===0||Math.hypot(p[0]-ps[i-1][0],p[1]-ps[i-1][1])>.01),total=0;
  const used=new Set([edge.id]),edgeIds=[edge.id];
  for(let safety=0;safety<80;safety++) {
    total=points.slice(1).reduce((s,p,i)=>s+Math.hypot(p[0]-points[i][0],p[1]-points[i][1]),0);
    if(total>=length)break;
    const node=dir===1?edge.b:edge.a,last=points.at(-1),prior=points.at(-2);
    if(!prior)break;
    const heading=Math.atan2(last[0]-prior[0],last[1]-prior[1]);let next=null;
    for(const e of nodes[node].edges) {
      if(used.has(e.id)||e.width<8||!e.major)continue;
      const d=e.a===node?1:-1;if(e.oneway&&e.oneway!==d)continue;
      const ps=line(e,d);if(ps.length<2)continue;
      const yaw=Math.atan2(ps[1][0]-ps[0][0],ps[1][1]-ps[0][1]);
      const turn=Math.abs(angleDifference(yaw,heading));
      if(turn>1.3)continue;
      if(!next||turn<next.turn)next={e,d,ps,turn};
    }
    if(!next)break;edge=next.e;dir=next.d;used.add(edge.id);edgeIds.push(edge.id);points.push(...next.ps.slice(1));
  }
  points=points.filter((p,i)=>i===0||Math.hypot(p[0]-points[i-1][0],p[1]-points[i-1][1])>.01);
  if(points.length<2)throw Error('Empty road route near '+spot.name);
  // Same lane-side convention as Traffic.place. This is a test driver's
  // route, not new physics or new traffic decisions.
  const e=seed.edge,lane=e.lane??(e.oneway?Math.min(e.width/4,2.2):clamp(e.width/4,1.5,3.4));
  const lanePoints=points.map((p,i)=>{
    const a=points[Math.max(0,i-1)],b=points[Math.min(points.length-1,i+1)];
    const dx=b[0]-a[0],dz=b[1]-a[1],len=Math.hypot(dx,dz)||1;
    return [p[0]-dz/len*lane,p[1]+dx/len*lane];
  });
  const cum=[0];for(let i=1;i<lanePoints.length;i++)cum.push(cum.at(-1)+Math.hypot(lanePoints[i][0]-lanePoints[i-1][0],lanePoints[i][1]-lanePoints[i-1][1]));
  return {name:spot.name,points:lanePoints,cum,length:cum.at(-1),edgeIds,seedDistance:seed.p.distance,
    yaw:Math.atan2(lanePoints[1][0]-lanePoints[0][0],lanePoints[1][1]-lanePoints[0][1])};
}

export function routeTarget(route,x,z,lookAhead=16) {
  const p=project(route.points,x,z);let at=route.cum[p.index]+p.t*(route.cum[p.index+1]-route.cum[p.index]);
  const wanted=Math.min(route.length,at+lookAhead);let i=p.index;
  while(i+1<route.cum.length-1&&route.cum[i+1]<wanted)i++;
  const t=clamp((wanted-route.cum[i])/(route.cum[i+1]-route.cum[i]||1),0,1),a=route.points[i],b=route.points[i+1];
  return {point:[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t],progress:at,deviation:p.distance};
}
