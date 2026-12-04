// Continuous map/asset-streaming stress route. Test-only camera/car positioning;
// it intentionally does not benchmark player collision or steering physics.
export function cornicheRoute(traffic) {
  const {nodes,edges}=traffic;
  const nearest=(x,z)=>{
    let best=-1,distance=Infinity;
    nodes.forEach((n,i)=>{
      if(!n.edges.some(e=>e.width>=8))return;
      const d=(n.x-x)**2+(n.z-z)**2;if(d<distance){best=i;distance=d}
    });return best;
  };
  const path=(start,end,free=false)=>{
    const costs=new Map([[start,0]]),previous=new Map(),done=new Set(),queue=[[0,start]];
    while(queue.length){
      queue.sort((a,b)=>a[0]-b[0]);const [cost,u]=queue.shift();if(done.has(u))continue;done.add(u);if(u===end)break;
      for(const edge of nodes[u].edges){
        if(edge.width<6)continue;const direction=edge.a===u?1:-1;
        if(!free&&edge.oneway&&edge.oneway!==direction)continue;
        const v=direction===1?edge.b:edge.a,next=cost+edge.length*(edge.major?1:2.5);
        if(next<(costs.get(v)??Infinity)){costs.set(v,next);previous.set(v,[u,edge,direction]);queue.push([next,v])}
      }
    }
    const legs=[];let v=end;
    while(v!==start){const leg=previous.get(v);if(!leg)return null;legs.unshift(leg);v=leg[0]}
    return legs;
  };
  const waypoints=[[-30.5,-90],[-1900,-250],[-3350,850],[-3900,1250],[-4070,1350]].map(([x,z])=>nearest(x,z));
  const legs=[];
  for(let i=0;i<waypoints.length-1;i++){
    const route=path(waypoints[i],waypoints[i+1])??path(waypoints[i],waypoints[i+1],true);
    if(!route)throw Error('No Corniche route at waypoint '+i);legs.push(...route);
  }
  const points=[];
  for(const [,e,direction] of legs){
    const line=[];for(let i=0;i<e.pts.length;i+=2)line.push([e.pts[i],e.pts[i+1]]);
    if(direction<0)line.reverse();
    for(const p of line)if(!points.length||Math.hypot(p[0]-points.at(-1)[0],p[1]-points.at(-1)[1])>.5)points.push(p);
  }
  const lane=points.map((p,i)=>{
    const a=points[Math.max(0,i-1)],b=points[Math.min(points.length-1,i+1)];
    const dx=b[0]-a[0],dz=b[1]-a[1],length=Math.hypot(dx,dz)||1;
    return [p[0]-dz/length*2.2,p[1]+dx/length*2.2];
  });
  const cum=[0];for(let i=1;i<lane.length;i++)cum.push(cum.at(-1)+Math.hypot(lane[i][0]-lane[i-1][0],lane[i][1]-lane[i-1][1]));
  return {name:'mosquee_corniche_valanfa_streaming',points:lane,cum,length:cum.at(-1),yaw:Math.atan2(lane[1][0]-lane[0][0],lane[1][1]-lane[0][1])};
}

export function railDriver(game,audit,speed=35) {
  const car=game.car,original=car.update,route=audit.route;
  let distance=0,index=0;
  game.police.setEnabled(false);
  car.update=function(dt,input,driving,world){
    if(!audit.driving||audit.hold||audit.relocating)return original.call(this,dt,input,driving,world);
    distance=Math.min(route.length,distance+speed*dt);
    while(index<route.cum.length-2&&route.cum[index+1]<distance)index++;
    const t=(distance-route.cum[index])/(route.cum[index+1]-route.cum[index]||1),a=route.points[index],b=route.points[index+1];
    const x=a[0]+(b[0]-a[0])*t,z=a[1]+(b[1]-a[1])*t;
    const ground=game.city.collider.groundHeight(x,this.position.y+3,z,0),yaw=Math.atan2(b[0]-a[0],b[1]-a[1]);
    this.position.set(x,Number.isFinite(ground)?ground+.15:this.position.y,z);
    this.vel.set(Math.sin(yaw)*speed,Math.cos(yaw)*speed);this.yaw=yaw;this.speed=distance<route.length?speed:0;
    this.velY=0;this.yawRate=0;this.hp=100;this.updateVisuals(dt);
    audit.lastTarget={progress:distance,deviation:0};if(distance>=route.length)audit.hold=true;
  };
}
