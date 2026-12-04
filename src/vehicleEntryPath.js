import * as THREE from 'three';

export function carPoint(car,point){
 const c=Math.cos(car.yaw),s=Math.sin(car.yaw);
 return new THREE.Vector3(car.position.x+c*point.x+s*point.z,car.position.y+point.y,car.position.z-s*point.x+c*point.z);
}
export function carLocal(car,point){
 const dx=point.x-car.position.x,dz=point.z-car.position.z,c=Math.cos(car.yaw),s=Math.sin(car.yaw);
 return new THREE.Vector3(c*dx-s*dz,point.y-car.position.y,s*dx+c*dz);
}

export function vehicleEntryLayout(car){
 car.body.updateWorldMatrix(true,true);
 // Body meshes are in car space. Wheels and decorative light bars do not
 // determine the roof/seat, which must fit the actor beneath the roof edge.
 const box=new THREE.Box3().setFromObject(car.body),paintBox=new THREE.Box3();
 car.body.traverse(o=>{if(o.isMesh&&[].concat(o.material).some(m=>/paint|carbody|^Material$/i.test(m.name??'')))paintBox.union(new THREE.Box3().setFromObject(o));});
 // Taxi signs/racks must not raise the doorway ceiling. The authored paint
 // shell includes the actual metal roof, even after material-based merging.
 if(!paintBox.isEmpty()&&paintBox.max.y-car.position.y>=1.1)box.max.y=Math.min(box.max.y,paintBox.max.y);
 const roof=Number.isFinite(box.max.y)?Math.max(1.1,Math.min(1.85,box.max.y-car.position.y)):1.4;
 const width=car.halfWidth,length=car.halfLength;
 return {width,length,roof,front:length*.29,rear:-length*.20,bottom:roof*.23,top:roof*.94,
  hinge:new THREE.Vector3(width*.93,roof*.47,length*.29),
  handle:new THREE.Vector3(width*.99,roof*.72,-length*.09),
  stand:new THREE.Vector3(width+.46,0,-length*.09-.20),
  seat:new THREE.Vector3(width*.43,THREE.MathUtils.clamp(roof-.90,.28,.60),-length*.08),
  wheel:new THREE.Vector3(width*.43,roof*.68,-length*.08+.42)};
}

function intersectsRect(a,b,hw,hl){
 let low=0,high=1;
 for(const [x,dx,half]of [[a.x,b.x-a.x,hw],[a.z,b.z-a.z,hl]]){
  if(Math.abs(dx)<1e-9){if(Math.abs(x)>=half-1e-6)return false;continue;}
  let t0=(-half-x)/dx,t1=(half-x)/dx;if(t0>t1)[t0,t1]=[t1,t0];low=Math.max(low,t0);high=Math.min(high,t1);
  if(high<=low+1e-7)return false;
 }
 return high>Math.max(low,1e-5)&&low<1-1e-5;
}

export function planVehicleEntry(player,car,world,obstacles=[],layout=vehicleEntryLayout(car)){
 if(!player.onGround||car.wrecked||car.entryReserved||Math.abs(car.speed??0)>1.2)return null;
 const start=carLocal(car,player.position),goal=layout.stand.clone(),clearance=player.radius+.02;
 const hw=layout.width+clearance,hl=layout.length+clearance;
 if(Math.abs(start.x)<layout.width+.08&&Math.abs(start.z)<layout.length+.08)return null;
 // A visibility graph around the expanded footprint chooses the shorter
 // clear route from either side of the vehicle, without cutting through it.
 const nodes=[start,goal,...[-1,1].flatMap(x=>[-1,1].map(z=>new THREE.Vector3(x*(hw+.06),0,z*(hl+.06))))];
 function clear(a,b){
  if(intersectsRect(a,b,hw,hl)){
   const nearEnd=[a,b].some(p=>Math.abs(p.x)<hw&&Math.abs(p.z)<hl);
   if(!nearEnd||intersectsRect(a,b,layout.width+.02,layout.length+.02))return false;
  }
  const wa=carPoint(car,a),wb=carPoint(car,b),distance=wa.distanceTo(wb),probe=new THREE.Vector3();
  const samples=Math.max(1,Math.ceil(distance/.20));let lastY=player.position.y;
  for(let i=0;i<=samples;i++){
   const p=wa.clone().lerp(wb,i/samples),y=world.groundHeight(p.x,lastY,p.z,.4);
   if(!Number.isFinite(y)||Math.abs(y-lastY)>.42)return false;
   for(const h of [.65,1.35]){probe.set(p.x,y+h,p.z);if(world.pushSphere(probe,player.radius))return false;}
   for(const other of obstacles){
    if(other===car||Math.abs(other.position.y-y)>1.8)continue;
    const local=carLocal(other,p);
    if(Math.abs(local.x)<other.halfWidth+player.radius&&Math.abs(local.z)<other.halfLength+player.radius)return false;
   }
   lastY=y;
  }
  return true;
 }
 const openedHandle=layout.handle.clone().sub(layout.hinge).applyAxisAngle(new THREE.Vector3(0,1,0),-1.12).add(layout.hinge);
 const openedStand=openedHandle.add(new THREE.Vector3(.22,0,-.32));openedStand.y=0;
 if(!clear(goal,openedStand))return null;
 const distances=nodes.map(()=>Infinity),previous=nodes.map(()=>-1),visited=new Set();distances[0]=0;
 for(let k=0;k<nodes.length;k++){
  let current=-1;for(let i=0;i<nodes.length;i++)if(!visited.has(i)&&(current<0||distances[i]<distances[current]))current=i;
  if(current<0||!Number.isFinite(distances[current]))break;if(current===1)break;visited.add(current);
  for(let next=0;next<nodes.length;next++)if(!visited.has(next)&&next!==current&&clear(nodes[current],nodes[next])){
   const d=distances[current]+nodes[current].distanceTo(nodes[next]);if(d<distances[next]){distances[next]=d;previous[next]=current;}
  }
 }
 if(!Number.isFinite(distances[1])||distances[1]>10)return null;
 const route=[];for(let i=1;i>=0;i=previous[i]){route.unshift(carPoint(car,nodes[i]));if(i===0)break;}
 return {points:route,layout,distance:distances[1],obstacles};
}
