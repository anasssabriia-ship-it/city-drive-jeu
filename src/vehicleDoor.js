import * as THREE from 'three';

// Temporary geometric partition of the existing driver door. All attributes
// are interpolated along cuts; closing restores the exact original geometry.
export function createVehicleDoor(car,layout,{deferred=false}={}){
 const {width:w,roof:h,front,rear,bottom,top}=layout,side=layout.side??1;
 const topFront=front*.44;
 const planes=[p=>side*p.x-(w*.89-w*.24*p.y/h),p=>p.y-bottom,p=>top-p.y,p=>p.z-rear,p=>front-p.z,
  p=>(front-topFront)*(top-p.y)-(top-h*.64)*(p.z-topFront)];
 const pivot=new THREE.Group();pivot.name='EntryDriverDoor';pivot.position.copy(layout.hinge);car.body.add(pivot);
 const records=[],generated=[];let triangles=0;
 const meshes=[];car.body.traverse(o=>{if(o.isMesh&&o.parent!==pivot&&!o.userData.entryDoor)meshes.push(o);});
 const bodyInverse=car.body.matrixWorld.clone().invert();
 const builder=(function*(){for(const mesh of meshes){
  yield;
  const source=mesh.geometry;if(!source.attributes.position||Array.isArray(mesh.material))continue;
  mesh.updateWorldMatrix(true,false);
  const matrix=bodyInverse.clone().multiply(mesh.matrixWorld);
  const bounds=new THREE.Box3().setFromBufferAttribute(source.attributes.position).applyMatrix4(matrix);
  if((side>0?bounds.max.x:-bounds.min.x)<w*.60||bounds.max.y<bottom||bounds.min.y>top||bounds.max.z<rear||bounds.min.z>front)continue;
  const keys=Object.keys(source.attributes).filter(k=>!source.attributes[k].isInstancedBufferAttribute),attributes=Object.fromEntries(keys.map(k=>[k,[]]));
  const body=[],door=[],position=source.attributes.position,cache=new Map();
  for(const k of keys){const a=source.attributes[k];for(let i=0;i<a.count;i++){if(i%512===0)yield;for(let c=0;c<a.itemSize;c++)attributes[k].push(a.getComponent(i,c));}}
  let vertexCount=position.count;
  const vertex=i=>{if(!cache.has(i))cache.set(i,{id:i,p:new THREE.Vector3().fromBufferAttribute(position,i).applyMatrix4(matrix)});return cache.get(i);};
  const lerp=(a,b,t)=>{
   const id=vertexCount++;
   for(const k of keys){const size=source.attributes[k].itemSize,values=attributes[k];for(let i=0;i<size;i++)values.push(THREE.MathUtils.lerp(values[a.id*size+i],values[b.id*size+i],t));}
   return {id,p:a.p.clone().lerp(b.p,t)};
  };
  const cut=(poly,plane,inside)=>{
   const result=[];
   for(let i=0;i<poly.length;i++){
    const a=poly[i],b=poly[(i+1)%poly.length],da=plane(a.p)*(inside?1:-1),db=plane(b.p)*(inside?1:-1),aa=da>=-1e-7,bb=db>=-1e-7;
    if(aa)result.push(a);if(aa!==bb)result.push(lerp(a,b,da/(da-db)));
   }
   return result;
  };
  const emit=(polygon,list)=>{for(let i=1;i<polygon.length-1;i++)list.push(polygon[0].id,polygon[i].id,polygon[i+1].id);};
  const index=source.index,count=index?index.count:position.count;
  // The source surface remains exactly the same when the door is closed.
  for(let t=0;t<count;t+=3){
   if(t%768===0)yield;
   let polygon=[0,1,2].map(k=>vertex(index?index.getX(t+k):t+k));
   // Most triangles need neither clipping nor new vertices.
   let outside=false,inside=true;
   for(const plane of planes){const d=polygon.map(v=>plane(v.p));if(d.every(x=>x<1e-7)){outside=true;break;}if(d.some(x=>x< -1e-7))inside=false;}
   if(outside){emit(polygon,body);continue;}if(inside){emit(polygon,door);continue;}
   for(const plane of planes){
    const distances=polygon.map(v=>plane(v.p));
    if(distances.every(d=>d>=-1e-7))continue;
    if(distances.every(d=>d<1e-7)){emit(polygon,body);polygon=[];break;}
    emit(cut(polygon,plane,false),body);polygon=cut(polygon,plane,true);if(polygon.length<3)break;
   }
   if(polygon.length>=3)emit(polygon,door);
  }
  if(!door.length)continue;
  const staticGeometry=new THREE.BufferGeometry(),moving=new THREE.BufferGeometry();
  const used=[...new Set(door)],remap=new Map(used.map((id,i)=>[id,i]));
  for(const k of keys){
   const size=source.attributes[k].itemSize;staticGeometry.setAttribute(k,new THREE.Float32BufferAttribute(attributes[k],size));
   moving.setAttribute(k,new THREE.Float32BufferAttribute(used.flatMap(id=>attributes[k].slice(id*size,id*size+size)),size));
  }
  staticGeometry.setIndex(body);moving.setIndex(door.map(id=>remap.get(id)));
  moving.applyMatrix4(matrix);moving.translate(-pivot.position.x,-pivot.position.y,-pivot.position.z);
  const object=new THREE.Mesh(moving,mesh.material);object.castShadow=mesh.castShadow;object.receiveShadow=mesh.receiveShadow;object.userData.entryDoor=true;pivot.add(object);
  records.push({mesh,geometry:source});generated.push(staticGeometry,moving);mesh.geometry=staticGeometry;triangles+=door.length/3;
 }})();
 const handle=layout.handle.clone().sub(layout.hinge),worldPoint=new THREE.Vector3();
 const pull=new THREE.Vector3(side*w*.77,h*.51+.0325,(rear+front)/2+.15).sub(layout.hinge);
 // A few low-poly inner surfaces keep an exterior-only source model from
 // opening onto an empty shell. They exist only for this interaction.
 const cabin=new THREE.Group();cabin.name='EntryCabin';car.body.add(cabin);
 const trim=new THREE.MeshStandardMaterial({name:'EntryInterior',color:0x24282b,roughness:.88});
 const add=(parent,geometry,position)=>{const m=new THREE.Mesh(geometry,trim);m.position.copy(position);m.userData.entryInterior=true;m.castShadow=true;m.receiveShadow=true;parent.add(m);generated.push(geometry);return m;};
 const panel=new THREE.Vector3(side*w*.80,(bottom+h*.61)/2,(rear+front)/2).sub(layout.hinge);
 add(pivot,new THREE.BoxGeometry(.035,h*.61-bottom,front-rear-.08),panel);
 add(pivot,new THREE.BoxGeometry(.09,.065,.40),new THREE.Vector3(side*w*.77,h*.51,(front+rear)/2).sub(layout.hinge));
 add(cabin,new THREE.BoxGeometry(.48,.12,.52),new THREE.Vector3(layout.seat.x,layout.seat.y-.07,layout.seat.z));
 const back=add(cabin,new THREE.BoxGeometry(.48,.48,.10),new THREE.Vector3(layout.seat.x,layout.seat.y+.20,layout.seat.z-.20));back.rotation.x=-.1;
 add(cabin,new THREE.BoxGeometry(w*1.55,.17,.28),new THREE.Vector3(0,h*.57,layout.wheel.z+.25));
 const wheel=add(cabin,new THREE.TorusGeometry(.15,.017,5,16),layout.wheel);wheel.rotation.x=.35;
 const column=add(cabin,new THREE.CylinderGeometry(.025,.025,.18,6),layout.wheel.clone().add(new THREE.Vector3(0,-.03,.08)));column.rotation.x=Math.PI/2;
 let disposed=false,ready=false;
 const prepare=(budget=Infinity)=>{const start=performance.now();while(!ready&&!disposed){const next=builder.next();ready=next.done;if(performance.now()-start>=budget)break;}return ready;};
 if(!deferred)prepare();
 return {get available(){return triangles>0;},get triangles(){return triangles;},get ready(){return ready;},prepare,pivot,
  setOpen:amount=>{if(!disposed){pivot.rotation.y=-side*THREE.MathUtils.clamp(amount,0,1)*1.12;pivot.updateWorldMatrix(true,true);}},
  handleWorld:()=>pivot.localToWorld(worldPoint.copy(handle)).clone(),
  pullWorld:()=>pivot.localToWorld(worldPoint.copy(pull)).clone(),
  dispose:()=>{if(disposed)return;disposed=true;builder.return();for(const {mesh,geometry}of records)mesh.geometry=geometry;pivot.removeFromParent();cabin.removeFromParent();for(const geo of generated)geo.dispose();trim.dispose();},
 };
}
