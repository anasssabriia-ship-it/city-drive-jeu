import * as THREE from 'three';
import {dampAngle} from './physics.js';
import {carPoint,carLocal,vehicleEntryLayout} from './vehicleEntryPath.js';
import {createVehicleDoor} from './vehicleDoor.js';

const smooth=u=>{u=THREE.MathUtils.clamp(u,0,1);return u*u*(3-2*u);};

export class VehicleEntry {
 constructor({player,world,onComplete=()=>{},onCancel=()=>{},audio={}}){Object.assign(this,{player,world,onComplete,onCancel,audio});this.active=null;}
 get animating(){return !!this.active&&this.active.stage!=='approach';}
 start(car,plan,{onDoorOpen=()=>{},onAbort=()=>{}}={}){
  if(this.active||!plan||car.wrecked||car.entryReserved||Math.abs(car.speed)>1.2)return false;
  const layout=vehicleEntryLayout(car),handle=layout.handle.clone().sub(layout.hinge).applyAxisAngle(new THREE.Vector3(0,1,0),-1.12).add(layout.hinge);
  const openStand=carPoint(car,handle.clone().add(new THREE.Vector3(.22,0,-.32)));openStand.y=this.world.groundHeight(openStand.x,car.position.y,openStand.z,.4);
  // Reserve enough space for the pull and the opened door, before touching it.
  if(!Number.isFinite(openStand.y))return false;
  for(let i=0;i<=6;i++){
   const p=plan.points.at(-1).clone().lerp(openStand,i/6);
   for(const h of [.6,1.3])if(this.world.pushSphere(p.clone().add(new THREE.Vector3(0,h,0)),this.player.radius))return false;
   for(const other of plan.obstacles??[]){const local=carLocal(other,p);if(other!==car&&Math.abs(local.y)<1.8&&Math.abs(local.x)<other.halfWidth+this.player.radius&&Math.abs(local.z)<other.halfLength+this.player.radius)return false;}
  }
  car.entryReserved=true;
  let door;
  try{door=createVehicleDoor(car,layout,{deferred:true});}catch(error){delete car.entryReserved;throw error;}
  this.active={car,layout,door,plan,index:1,stage:'approach',time:0,elapsed:0,opened:false,onDoorOpen,onAbort,
   original:this.player.position.clone(),safe:this.player.position.clone(),vehicleStart:car.position.clone()};
  car.entryCancel=reason=>this.cancel(true,reason);
  this.player.group.visible=true;this.player.aiming=false;this.player.punchT=0;this.player.gun.visible=false;
  return true;
 }
 cancel(silent=false,reason='cancel'){
  const a=this.active;if(!a)return false;
  if(a.stage!=='approach'){
   const outside=carPoint(a.car,a.layout.stand),y=this.world.groundHeight(outside.x,a.car.position.y,outside.z,.4);
   outside.y=Number.isFinite(y)?y:a.safe.y;
   const blocked=this.blockedByCar(outside,a)||[.65,1.35].some(h=>this.world.pushSphere(outside.clone().add(new THREE.Vector3(0,h,0)),this.player.radius));
   this.player.position.copy(blocked?a.safe:outside);
  }
  this.cleanup(a);this.player.speed=0;this.player.velY=0;this.player.onGround=true;this.player.group.visible=true;
  this.player.group.rotation.y=this.player.yaw;if(a.opened)this.audio.doorClose?.();a.onAbort({opened:a.opened,car:a.car,reason});if(!silent)this.onCancel();return true;
 }
 cleanup(a){a.door.dispose();delete a.car.entryReserved;delete a.car.entryCancel;if(a.stage!=='approach')this.player.rig.endVehicleEntry?.();this.active=null;}
 update(dt){
  const a=this.active;if(!a)return;
  dt=Math.max(0,Math.min(dt,.05));a.elapsed+=dt;
  if(a.car.wrecked||Math.abs(a.car.speed)>2||a.car.position.distanceTo(a.vehicleStart)>.65){this.cancel();return;}
  try{a.door.prepare(3);}catch(error){console.warn('Vehicle door preparation',error);this.cancel();return;}
  const player=this.player;
  if(a.stage==='approach'){
   const target=a.plan.points[a.index],delta=target.clone().sub(player.position);delta.y=0;const distance=delta.length();
   let remaining=distance;for(let i=a.index;i<a.plan.points.length-1;i++)remaining+=a.plan.points[i].distanceTo(a.plan.points[i+1]);
   const speed=Math.min(2.6,remaining/.16),step=Math.min(distance,speed*dt),before=player.position.clone();
   if(distance>.001)player.position.addScaledVector(delta,step/distance);
   const y=this.world.groundHeight(player.position.x,player.position.y,player.position.z,.4);
   if(!Number.isFinite(y)||this.blockedByCar(player.position,a)||[.65,1.35].some(h=>this.world.pushSphere(new THREE.Vector3(player.position.x,y+h,player.position.z),player.radius))){player.position.copy(before);this.cancel();return;}
   player.position.y=y;player.speed=dt?step/dt:0;player.velY=0;player.onGround=true;
   const direction=remaining<.40?a.car.yaw-Math.PI/2:Math.atan2(delta.x,delta.z);
   player.yaw=dampAngle(player.yaw,direction,14,dt);player.group.rotation.y=player.yaw;
   player.rig.apply?.(dt,THREE.MathUtils.clamp(1-player.speed/1.2,0,1),{speed:player.speed,onGround:true,travelDistance:step,groundWorld:this.world});
   a.safe.copy(player.position);
   if(distance-step<.018){
    if(a.index<a.plan.points.length-1)a.index++;
    else if(a.door.ready)this.beginOpening(a);
   }
   return;
  }
  a.time+=dt;
  if(a.stage==='open'){
   const opening=smooth((a.time-.14)/.48);a.door.setOpen(opening);
   if(opening>0&&!a.latchPlayed){a.latchPlayed=true;this.audio.doorOpen?.();}
   const handle=a.door.handleWorld(),local=carLocal(a.car,handle).add(new THREE.Vector3(.43-.21*opening,0,-.20-.12*opening)),desired=carPoint(a.car,local);desired.y=a.baseY;
   player.position.lerpVectors(a.openStart,desired,smooth(a.time/.18));player.yaw=dampAngle(player.yaw,a.car.yaw-Math.PI/2,18,dt);
   if(opening>.12&&!a.opened){a.opened=true;a.onDoorOpen();if(this.active!==a)return;}
   const finalHandle=a.layout.handle.clone().sub(a.layout.hinge).applyAxisAngle(new THREE.Vector3(0,1,0),-1.12).add(a.layout.hinge),finalRoot=carPoint(a.car,finalHandle.add(new THREE.Vector3(.22,0,-.32)));finalRoot.y=a.baseY;
   const feet=this.standingFeet(finalRoot,player.yaw,a.baseY);
   const midpoint=carLocal(a.car,a.openStart).lerp(carLocal(a.car,finalRoot),.62);midpoint.z=carLocal(a.car,finalRoot).z;
   const midFeet=this.standingFeet(carPoint(a.car,midpoint).setY(a.baseY),player.yaw,a.baseY);
   const stageFeet={Left:this.step(a.feet.Left,midFeet.Left,smooth((a.time-.10)/.27),.08),Right:this.step(a.feet.Right,feet.Right,smooth((a.time-.35)/.29),.09)};
   this.pose(a,{hipsHeight:.85,lean:.24,feet:stageFeet,leftHand:handle,rightHand:this.freeHand(player.position,player.yaw),elapsed:a.time});
   if(a.time>=.66){a.stage='enter';a.time=0;a.enterStart=player.position.clone();a.enterYaw=player.yaw;a.feet=stageFeet;}
  }else if(a.stage==='enter'){
   const t=THREE.MathUtils.clamp(a.time/.95,0,1),u=smooth(t),seat=carPoint(a.car,a.layout.seat),root=seat.clone().addScaledVector(a.car.left,.08);root.y=a.baseY;
   a.door.setOpen(1-.75*smooth((t-.28)/.72));
   player.position.lerpVectors(a.enterStart,root,u);player.yaw=a.enterYaw+Math.atan2(Math.sin(a.car.yaw-a.enterYaw),Math.cos(a.car.yaw-a.enterYaw))*smooth(t/.65);
   const feet=this.seatedFeet(a.car,a.layout);
   const stageFeet={Right:this.step(a.feet.Right,feet.Right,smooth(t/.85),.26),Left:this.step(a.feet.Left,feet.Left,smooth((t-.28)/.72),.27)};
   const wheel=carPoint(a.car,a.layout.wheel),frame=carPoint(a.car,new THREE.Vector3(a.layout.width*.84,a.layout.roof*.88,a.layout.front*.65));
   const hipsHeight=THREE.MathUtils.lerp(.85,a.layout.seat.y,smooth(t/.55));
   const localHand=(x,y,z)=>player.position.clone().add(new THREE.Vector3(x,y,z).applyAxisAngle(new THREE.Vector3(0,1,0),player.yaw));
   const rightRest=localHand(-.21,hipsHeight+.12,.16);
   const left=a.door.handleWorld();
   const shoulder=localHand(-.19,hipsHeight+.46,.12),frameReach=1-smooth((shoulder.distanceTo(frame)-.36)/.18);
   const right=rightRest.lerp(frame,frameReach*(1-smooth((t-.65)/.25))).lerp(wheel.clone().addScaledVector(a.car.left,-.12),smooth((t-.68)/.32));
   this.pose(a,{hipsHeight,lean:THREE.MathUtils.lerp(.24,.52,smooth(t/.35))*(1-smooth((t-.7)/.3))+.30*smooth((t-.7)/.3),sideLean:-.20*smooth((t-.65)/.35),feet:stageFeet,leftHand:left,rightHand:right,elapsed:.66+a.time});
   if(t===1){a.stage='close';a.time=0;}
  }else{
   const t=THREE.MathUtils.clamp(a.time/.35,0,1);a.door.setOpen(.25*(1-smooth(t)));
   player.position.copy(carPoint(a.car,a.layout.seat)).addScaledVector(a.car.left,.08*(1-smooth(t)));player.position.y=a.baseY;
   const wheel=carPoint(a.car,a.layout.wheel),handle=a.door.handleWorld();
   this.pose(a,{hipsHeight:a.layout.seat.y,lean:THREE.MathUtils.lerp(.30,.06,smooth(t)),sideLean:-.20*(1-smooth(t)),feet:this.seatedFeet(a.car,a.layout),leftHand:handle.lerp(wheel.clone().addScaledVector(a.car.left,.12),smooth((t-.5)/.5)),rightHand:wheel.addScaledVector(a.car.left,-.12),elapsed:1.61+a.time});
   if(t===1){const car=a.car;this.cleanup(a);this.audio.doorClose?.();this.onComplete(car);}
  }
  player.group.rotation.y=player.yaw;
 }
 beginOpening(a){
  const player=this.player;player.speed=0;player.group.updateWorldMatrix(true,true);a.stage='open';a.time=0;a.baseY=player.position.y;a.openStart=player.position.clone();
  a.feet={};
  for(const side of ['Left','Right']){
   const bone=player.group.getObjectByName(side+'Foot');a.feet[side]=bone?bone.getWorldPosition(new THREE.Vector3()):player.position.clone().add(new THREE.Vector3(side==='Left'?.12:-.12,.14,0));
  }
  player.rig.beginVehicleEntry?.();
 }
 blockedByCar(point,a){return (a.plan.obstacles??[]).some(other=>{if(other===a.car)return false;const local=carLocal(other,point);return Math.abs(local.y)<1.8&&Math.abs(local.x)<other.halfWidth+this.player.radius&&Math.abs(local.z)<other.halfLength+this.player.radius;});}
 standingFeet(root,yaw,ground){const side=new THREE.Vector3(Math.cos(yaw),0,-Math.sin(yaw));return {Left:root.clone().addScaledVector(side,.11).setY(ground+.14),Right:root.clone().addScaledVector(side,-.11).setY(ground+.14)};}
 seatedFeet(car,layout){const ankleY=Math.min(layout.seat.y-.12,layout.bottom*.65+.14);return Object.fromEntries(['Left','Right'].map((side,i)=>[side,carPoint(car,new THREE.Vector3(layout.seat.x+(i?-.11:.11),ankleY,layout.seat.z+.53))]));}
 step(a,b,t,height){const p=a.clone().lerp(b,t);p.y+=Math.sin(Math.PI*t)*height;return p;}
 freeHand(root,yaw){return root.clone().add(new THREE.Vector3(-.23,.92,.05).applyAxisAngle(new THREE.Vector3(0,1,0),yaw));}
 pose(a,p){
  const player=this.player;player.speed=0;player.velY=0;player.onGround=true;player.group.rotation.y=player.yaw;
  const hips=player.position.clone();hips.y=a.car.position.y+p.hipsHeight;
  player.rig.applyVehicleEntry?.(0,{...p,hips,hands:{Left:p.leftHand,Right:p.rightHand}});
 }
}
