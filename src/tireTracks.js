import * as THREE from 'three';

// Bounded quad buffer, following REDRIVER2 AddTyreTrack's continuous wheel
// strips. One draw call, no per-frame meshes/textures and no trail in the air.
export class TireTracks {
 constructor(scene,capacity=1536,lifetime=55){
  this.capacity=capacity;this.lifetime=lifetime;this.time=0;this.head=0;this.count=0;this.anchors=new WeakMap();
  this.position=new Float32Array(capacity*18);this.color=new Float32Array(capacity*24);
  this.born=new Float64Array(capacity);this.strength=new Float32Array(capacity);
  const geometry=new THREE.BufferGeometry();
  geometry.setAttribute('position',new THREE.BufferAttribute(this.position,3).setUsage(THREE.DynamicDrawUsage));
  geometry.setAttribute('color',new THREE.BufferAttribute(this.color,4).setUsage(THREE.DynamicDrawUsage));geometry.setDrawRange(0,0);
  const material=new THREE.MeshBasicMaterial({vertexColors:true,transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1});
  this.mesh=new THREE.Mesh(geometry,material);this.mesh.name='continuous_tire_tracks';this.mesh.frustumCulled=false;this.mesh.renderOrder=3;scene.add(this.mesh);
 }
 track(id,x,y,z,width=.23,intensity=.7,active=true){
  if(!active||![x,y,z].every(Number.isFinite)){this.anchors.delete(id);return}
  const last=this.anchors.get(id),next={x,y:y+.012,z};
  if(!last){this.anchors.set(id,next);return}
  const dx=x-last.x,dz=z-last.z,length=Math.hypot(dx,dz);
  if(length<.08)return;
  this.anchors.set(id,next);
  if(length>3||Math.abs(next.y-last.y)>.6)return;
  const nx=-dz/length*width/2,nz=dx/length*width/2;
  const corners=[[last.x+nx,last.y,last.z+nz],[last.x-nx,last.y,last.z-nz],[x+nx,next.y,z+nz],[x-nx,next.y,z-nz]];
  const slot=this.head;this.head=(slot+1)%this.capacity;this.count=Math.min(this.capacity,this.count+1);
  [0,1,2,2,1,3].forEach((k,i)=>this.position.set(corners[k],slot*18+i*3));
  this.born[slot]=this.time;this.strength[slot]=Math.min(.72,Math.max(.1,intensity));
  this.mesh.geometry.attributes.position.needsUpdate=true;this.mesh.geometry.setDrawRange(0,this.count*6);
 }
 vehicle(car){
  const p=car.position??car.pos;if(!p)return;
  const fx=Math.sin(car.yaw),fz=Math.cos(car.yaw),speed=Math.abs(car.speed??0);
  if(car.wheels){
   for(const wheel of car.wheels){
    const slip=Math.max(Math.abs(wheel.slipRatio??0),Math.abs(Math.atan(wheel.transient?.y??0)));
    const sliding=wheel.onGround&&speed>2&&(Math.abs(wheel.slipRatio??0)>.28||Math.abs(Math.atan(wheel.transient?.y??0))>.18||(!wheel.front&&car.handbrake&&speed>4));
    const z=wheel.z+(car.cgZ??0);
    this.track(wheel,p.x+fz*wheel.x+fx*z,wheel.ground,p.z-fx*wheel.x+fz*z,.23,Math.min(.7,slip*1.4+.12),sliding);
   }
  }else{
   car.trackAnchors??=[{},{}];
   for(let i=0;i<2;i++){
    const side=(i?1:-1)*(car.halfWidth??1)*.8,rear=-(car.model?.wheelBase??2.7)*.5;
    this.track(car.trackAnchors[i],p.x+fz*side+fx*rear,p.y,p.z-fx*side+fz*rear,.22,.5,speed>5&&(car.acceleration??0)<-6);
   }
  }
 }
 update(dt){
  this.time+=dt;
  for(let i=0;i<this.count;i++){
   const age=this.time-this.born[i],alpha=this.strength[i]*Math.min(1,Math.max(0,(this.lifetime-age)/8));
   for(let v=0;v<6;v++){const k=i*24+v*4;this.color[k]=this.color[k+1]=this.color[k+2]=.025;this.color[k+3]=alpha}
  }
  if(this.count)this.mesh.geometry.attributes.color.needsUpdate=true;
 }
 dispose(){this.mesh.removeFromParent();this.mesh.geometry.dispose();this.mesh.material.dispose()}
}
