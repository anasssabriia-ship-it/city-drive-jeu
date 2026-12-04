import * as THREE from 'three';
import {dampAngle} from './physics.js';
import {carPoint,carLocal,vehicleEntryLayout} from './vehicleEntryPath.js';
import {createVehicleDoor} from './vehicleDoor.js';

export const VEHICLE_ENTRY_TIMING=Object.freeze({open:1.50,enter:1.50,close:.65});
export const VEHICLE_EXIT_TIMING=Object.freeze({open:.80,stand:1.55,close:.65});

export function planVehicleExit(player,car,world,obstacles=[]){
 const base=vehicleEntryLayout(car);
 for(const side of [1,-1]){
  const layout={...base,side};
  for(const key of ['hinge','handle','stand','seat','wheel']){layout[key]=base[key].clone();layout[key].x*=side;}
  // Room for the actor and for the complete door sweep, not just one empty
  // endpoint. Sample both body heights so a low wall cannot trap the actor.
  const spot=carPoint(car,new THREE.Vector3(side*(base.width+.88),0,base.seat.z-.18));
  const y=world.groundHeight(spot.x,car.position.y,spot.z,.4);if(!Number.isFinite(y))continue;spot.y=y;
  const blocked=p=>{
   if(!Number.isFinite(world.groundHeight(p.x,y,p.z,.4)))return true;
   if([.6,1.35].some(h=>world.pushSphere(p.clone().setY(y+h),player.radius)))return true;
   return obstacles.some(other=>{if(other===car)return false;const q=carLocal(other,p);return Math.abs(q.y)<1.8&&Math.abs(q.x)<other.halfWidth+player.radius&&Math.abs(q.z)<other.halfLength+player.radius;});
  };
  let clear=true;
  for(let i=0;i<=8;i++){
   const p=carPoint(car,new THREE.Vector3(side*(base.width+.44+.44*i/8),0,base.seat.z-.18));p.y=y;
   const handle=base.handle.clone().sub(base.hinge).applyAxisAngle(new THREE.Vector3(0,1,0),-1.12*i/8).add(base.hinge);handle.x*=side;
   if(blocked(p)||blocked(carPoint(car,handle).setY(y))){clear=false;break;}
  }
  if(clear)return {layout,side,spot,obstacles};
 }
 return null;
}

// Monotone Hermite curves keep velocity continuous without overshooting contacts.
const curve=(t,keys)=>{
 const slopes=keys.slice(1).map(([x,y],i)=>(y-keys[i][1])/(x-keys[i][0]));
 const tangent=i=>{if(!i||i===keys.length-1)return 0;const a=slopes[i-1],b=slopes[i];if(a*b<=0)return 0;const h0=keys[i][0]-keys[i-1][0],h1=keys[i+1][0]-keys[i][0],w0=2*h1+h0,w1=h1+2*h0;return (w0+w1)/(w0/a+w1/b);};
 if(t<=keys[0][0])return keys[0][1];
 for(let i=0;i<slopes.length;i++){const [x,a]=keys[i],[end,b]=keys[i+1];if(t>end)continue;const h=end-x,u=(t-x)/h;return (2*u**3-3*u*u+1)*a+(u**3-2*u*u+u)*h*tangent(i)+(-2*u**3+3*u*u)*b+(u**3-u*u)*h*tangent(i+1);}
 return keys.at(-1)[1];
};
const smooth=u=>{u=THREE.MathUtils.clamp(u,0,1);return u*u*(3-2*u);};

export class VehicleEntry {
 constructor({player,world,onComplete=()=>{},onCancel=()=>{},audio={}}){Object.assign(this,{player,world,onComplete,onCancel,audio});this.active=null;}
 get animating(){return !!this.active&&this.active.stage!=='approach';}
 startExit(car,{obstacles=[],onComplete=()=>{},onCancel=()=>{}}={}){
  if(this.active||car.wrecked||car.entryReserved||Math.abs(car.speed)>5)return false;
  const plan=planVehicleExit(this.player,car,this.world,obstacles);if(!plan)return false;
  const door=createVehicleDoor(car,plan.layout,{deferred:true});car.entryReserved=true;
  this.active={direction:'exit',car,layout:plan.layout,plan,door,stage:'exitBrake',time:0,elapsed:0,opened:false,
   vehicleStart:car.position.clone(),onExitComplete:onComplete,onExitCancel:onCancel};
  car.entryCancel=reason=>this.cancel(true,reason);
  this.player.speed=0;this.player.aiming=false;this.player.gun.visible=false;
  return true;
 }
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
  if(a.direction==='exit'){
   // Cancellation goes back to the seat until both feet are safely outside.
   // Damage/respawn may immediately move the actor afterwards.
   const outside=a.stage==='exitClose',spot=outside?a.plan.spot:a.car.position;
   this.player.position.copy(spot);this.cleanup(a);this.player.group.visible=outside;
   this.player.speed=0;this.player.velY=0;this.player.onGround=true;
   if(a.opened)this.audio.doorClose?.();
   if(outside)a.onExitComplete(a.car);else a.onExitCancel({reason,silent});
   return true;
  }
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
  if(a.direction==='exit'){this.updateExit(a,dt);return;}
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
   const opening=smooth((a.time-.50)/.82);a.door.setOpen(opening);
   if(opening>0&&!a.latchPlayed){a.latchPlayed=true;this.audio.doorOpen?.();}
   player.yaw=dampAngle(player.yaw,a.car.yaw-Math.PI/2,18,dt);
   const handle=a.door.handleWorld(),desired=handle.clone().add(new THREE.Vector3(.22,0,-.32).applyAxisAngle(new THREE.Vector3(0,1,0),a.car.yaw));desired.y=a.baseY;
   const reach=carPoint(a.car,a.layout.handle.clone().add(new THREE.Vector3(.28,0,-.20))).setY(a.baseY);
   player.position.lerpVectors(a.openStart,reach,smooth(a.time/.43)).lerp(desired,smooth((a.time-.46)/.96));
   if(opening>.12&&!a.opened){a.opened=true;a.onDoorOpen();if(this.active!==a)return;}
   const finalHandle=a.layout.handle.clone().sub(a.layout.hinge).applyAxisAngle(new THREE.Vector3(0,1,0),-1.12).add(a.layout.hinge);
   const finalRoot=carPoint(a.car,finalHandle.add(new THREE.Vector3(.22,0,-.32))).setY(a.baseY);
   const feet=this.standingFeet(finalRoot,player.yaw,a.baseY),midFeet=this.standingFeet(a.openStart.clone().lerp(finalRoot,.55),player.yaw,a.baseY);
   const stageFeet={Right:this.step(a.feet.Right,midFeet.Right,smooth((a.time-.54)/.43),.07),Left:this.step(a.feet.Left,feet.Left,smooth((a.time-.96)/.48),.08)};
   a.handContact=a.time>=.50;
   this.pose(a,{hipsHeight:a.standingHips-a.reachDrop*smooth(a.time/.43)-.045*smooth(opening),lean:.12,feet:stageFeet,leftHand:a.hands.Left.clone().lerp(handle,smooth(a.time/.43)),rightHand:this.restHand(player.position,player.yaw,'Right',a.standingHips),elapsed:a.time});
   if(a.time>=VEHICLE_ENTRY_TIMING.open){a.stage='enter';a.time=0;a.enterStart=player.position.clone();a.enterYaw=player.yaw;a.feet=stageFeet;a.enterHand=handle.clone();}
  }else if(a.stage==='enter'){
   const t=Math.min(a.time/VEHICLE_ENTRY_TIMING.enter,1),start=carLocal(a.car,a.enterStart),seat=a.layout.seat,w=a.layout.width;
   // Stay outside while ducking. Sit on the cushion before lifting the support leg.
   const x=curve(t,[[0,start.x],[.28,w+.66],[.44,w+.38],[.62,seat.x+.28],[.80,seat.x+.18],[1,seat.x+.18]]);
   const z=curve(t,[[0,start.z],[.40,seat.z-.10],[.78,seat.z],[1,seat.z]]);
   player.position.copy(carPoint(a.car,new THREE.Vector3(x,0,z))).setY(a.baseY);
   player.yaw=a.enterYaw+Math.atan2(Math.sin(a.car.yaw-a.enterYaw),Math.cos(a.car.yaw-a.enterYaw))*smooth((t-.16)/.53);
   a.door.setOpen(1);a.handContact=false;
   const feet=this.seatedFeet(a.car,a.layout),outside=side=>carPoint(a.car,new THREE.Vector3(w+(side==='Left'?.24:.32),.14,seat.z+(side==='Left'?-.32:.10))).setY(a.baseY+.14);
   const rightOutside=outside('Right'),leftOutside=outside('Left'),sill=a.car.position.y+a.layout.bottom;
   const stageFeet={
    Right:t<.24?this.step(a.feet.Right,rightOutside,smooth(t/.18),.08):this.sillStep(a.car,rightOutside,feet.Right,(t-.24)/.43,sill),
    Left:t<.70?this.step(a.feet.Left,leftOutside,smooth((t-.13)/.21),.07):this.sillStep(a.car,leftOutside,feet.Left,(t-.70)/.30,sill)
   };
   const hipsHeight=curve(t,[[0,a.standingHips-a.reachDrop-.045],[.27,Math.min(.80,a.standingHips-a.reachDrop-.045)],[.44,seat.y+.09],[.64,seat.y],[1,seat.y]]);
   const lean=curve(t,[[0,.12],[.28,.60],[.48,.98],[.64,.96],[.82,.62],[1,.52]]),sideLean=-.58*smooth((t-.70)/.30);
   const wheel=carPoint(a.car,a.layout.wheel),frame=carPoint(a.car,new THREE.Vector3(w*.84,a.layout.roof*.88,a.layout.front*.65));
   const rightRest=this.restHand(player.position,player.yaw,'Right',hipsHeight),leftRest=this.restHand(player.position,player.yaw,'Left',hipsHeight);
   const shoulder=player.position.clone().add(new THREE.Vector3(-.19,hipsHeight+.46,.12).applyAxisAngle(new THREE.Vector3(0,1,0),player.yaw));
   const frameReach=(1-smooth((shoulder.distanceTo(frame)-.36)/.18))*smooth(t/.24)*(1-smooth((t-.58)/.22));
   const right=rightRest.lerp(frame,frameReach).lerp(wheel.clone().addScaledVector(a.car.left,-.12),smooth((t-.63)/.32));
   const left=a.enterHand.clone().lerp(leftRest,smooth(t/.22)).lerp(a.door.pullWorld(),smooth((t-.81)/.19));
   const turn=Math.atan2(Math.sin(a.car.yaw-a.enterYaw),Math.cos(a.car.yaw-a.enterYaw));
   const footYawOffsets=Object.fromEntries(['Left','Right'].map(side=>[side,a.enterYaw+turn*smooth(side==='Left'?(t-.70)/.28:(t-.24)/.43)-player.yaw]));
   this.pose(a,{hipsHeight,lean,sideLean,footYawOffsets,feet:stageFeet,leftHand:left,rightHand:right,elapsed:VEHICLE_ENTRY_TIMING.open+a.time});
   if(t===1){a.stage='close';a.time=0;}
  }else{
   const t=Math.min(a.time/VEHICLE_ENTRY_TIMING.close,1),closing=smooth((a.time-.10)/.55);a.door.setOpen(1-closing);a.handContact=true;
   player.position.copy(carPoint(a.car,a.layout.seat)).addScaledVector(a.car.left,.18*(1-closing));player.position.y=a.baseY;
   const wheel=carPoint(a.car,a.layout.wheel),handle=a.door.pullWorld();
   this.pose(a,{hipsHeight:a.layout.seat.y,lean:THREE.MathUtils.lerp(.52,.08,closing),sideLean:-.58*(1-closing),feet:this.seatedFeet(a.car,a.layout),leftHand:handle.lerp(wheel.clone().addScaledVector(a.car.left,.12),smooth((t-.80)/.20)),rightHand:wheel.addScaledVector(a.car.left,-.12),elapsed:VEHICLE_ENTRY_TIMING.open+VEHICLE_ENTRY_TIMING.enter+a.time});
   if(t===1){const car=a.car;this.cleanup(a);this.audio.doorClose?.();this.onComplete(car);}
  }
  player.group.rotation.y=player.yaw;
 }
 updateExit(a,dt){
  const player=this.player,car=a.car;
  if(car.wrecked){this.cancel(true,'wreck');return;}
  try{a.door.prepare(3);}catch(error){console.warn('Vehicle exit door preparation',error);this.cancel();return;}
  if(a.stage==='exitBrake'){
   a.time+=dt;
   if(a.time>4){this.cancel();return;}
   if(Math.abs(car.speed)>.15||!a.door.ready)return;
   const plan=planVehicleExit(player,car,this.world,a.plan.obstacles);
   if(!plan||plan.side!==a.plan.side){this.cancel();return;}
   a.plan=plan;a.layout=plan.layout;a.vehicleStart.copy(car.position);a.baseY=plan.spot.y;
   player.position.copy(carPoint(car,a.layout.seat)).setY(a.baseY);player.yaw=car.yaw;
   player.group.visible=true;player.group.rotation.y=player.yaw;
   // Seed the seated pose while hidden. Reuse the entry IK, including its
   // model-specific roof clearance and anatomical joint limits.
   player.rig.beginVehicleEntry?.();a.standingHips=.97;
   for(let i=1;i<=40;i++){a.poseElapsed=i*.05;this.exitPose(a,0);}
   player.rig.beginVehicleEntry?.();
   a.stage='exitOpen';a.time=0;a.poseElapsed=0;return;
  }
  if(Math.abs(car.speed)>1||car.position.distanceTo(a.vehicleStart)>.30){this.cancel();return;}
  if(a.stage!=='exitClose'){
   const safe=planVehicleExit(player,car,this.world,a.plan.obstacles);
   if(!safe||safe.side!==a.plan.side){this.cancel();return;}
  }
  a.time+=dt;a.poseElapsed+=dt;
  if(a.stage==='exitOpen'){
   const t=Math.min(1,a.time/VEHICLE_EXIT_TIMING.open),opening=smooth((t-.20)/.80);
   a.door.setOpen(opening);
   if(opening>0&&!a.opened){a.opened=true;this.audio.doorOpen?.();}
   this.exitPose(a,0);
   if(t===1){a.stage='exitStand';a.time=0;}
  }else if(a.stage==='exitStand'){
   const t=Math.min(1,a.time/VEHICLE_EXIT_TIMING.stand);a.door.setOpen(1);this.exitPose(a,t);
   if(t===1){a.stage='exitClose';a.time=0;}
  }else{
   const t=Math.min(1,a.time/VEHICLE_EXIT_TIMING.close);a.door.setOpen(1-smooth(t));
   this.exitPose(a,1,t);
   if(t===1){player.position.copy(a.plan.spot);player.yaw=car.yaw;player.group.rotation.y=player.yaw;
    this.cleanup(a);this.audio.doorClose?.();player.group.visible=true;a.onExitComplete(car);}
  }
 }
 exitPose(a,t,closing=0){
  const player=this.player,car=a.car,l=a.layout,side=l.side,w=l.width;
  const root=carPoint(car,l.seat).setY(a.baseY),stand=a.plan.spot;
  root.lerp(stand,smooth((t-.08)/.78));player.position.copy(root);
  player.yaw=car.yaw-side*Math.PI/2*smooth(t/.60)*(1-smooth(closing));
  const seatFeet=this.seatedFeet(car,l),groundFeet=this.standingFeet(stand,car.yaw-side*Math.PI/2,a.baseY);
  const first=side>0?'Left':'Right',second=side>0?'Right':'Left',feet={};
  // The outside foot clears the sill first, then takes the weight while the
  // other foot follows. The torso rises only after it clears the roof edge.
  feet[first]=this.sillStep(car,seatFeet[first],groundFeet[first],t/.56,car.position.y+l.bottom);
  feet[second]=this.sillStep(car,seatFeet[second],groundFeet[second],(t-.35)/.65,car.position.y+l.bottom);
  const hipsHeight=THREE.MathUtils.lerp(l.seat.y,.97,smooth((t-.43)/.53));
  const wheel=carPoint(car,l.wheel),pull=a.door.pullWorld(),handle=a.door.handleWorld();
  const left=this.restHand(root,player.yaw,'Left',hipsHeight),right=this.restHand(root,player.yaw,'Right',hipsHeight);
  const outer=side>0?left:right,inner=side>0?right:left;
  outer.lerp(pull,1-smooth((t-.45)/.35)).lerp(handle,smooth((t-.78)/.22)*(1-smooth((closing-.60)/.40)));
  inner.lerp(wheel,1-smooth(t/.45));
  this.pose(a,{hipsHeight,lean:(.50+.36*Math.sin(Math.PI*t))*(1-smooth((t-.58)/.42)),feet,leftHand:left,rightHand:right,elapsed:(a.poseElapsed??0)+1});
 }
 beginOpening(a){
  const player=this.player;player.speed=0;player.group.updateWorldMatrix(true,true);a.stage='open';a.time=0;a.baseY=player.position.y;a.openStart=player.position.clone();
  const hips=player.group.getObjectByName('Hips');a.standingHips=hips?hips.getWorldPosition(new THREE.Vector3()).y-a.car.position.y:.97;
  a.reachDrop=Math.max(0,1.32-a.layout.roof)*.55;
  a.hands=Object.fromEntries(['Left','Right'].map(side=>[side,player.group.getObjectByName(side+'Hand')?.getWorldPosition(new THREE.Vector3())??this.restHand(player.position,player.yaw,side,a.standingHips)]));
  a.feet={};
  for(const side of ['Left','Right']){
   const bone=player.group.getObjectByName(side+'Foot');a.feet[side]=bone?bone.getWorldPosition(new THREE.Vector3()):player.position.clone().add(new THREE.Vector3(side==='Left'?.12:-.12,.14,0));
  }
  player.rig.beginVehicleEntry?.();
 }
 blockedByCar(point,a){return (a.plan.obstacles??[]).some(other=>{if(other===a.car)return false;const local=carLocal(other,point);return Math.abs(local.y)<1.8&&Math.abs(local.x)<other.halfWidth+this.player.radius&&Math.abs(local.z)<other.halfLength+this.player.radius;});}
 standingFeet(root,yaw,ground){const side=new THREE.Vector3(Math.cos(yaw),0,-Math.sin(yaw));return {Left:root.clone().addScaledVector(side,.11).setY(ground+.14),Right:root.clone().addScaledVector(side,-.11).setY(ground+.14)};}
 seatedFeet(car,layout){const ankleY=Math.max(.14,Math.min(layout.seat.y-.28,layout.bottom*.55+.02));return Object.fromEntries(['Left','Right'].map((side,i)=>[side,carPoint(car,new THREE.Vector3(layout.seat.x+(i?-.11:.11),ankleY,layout.seat.z+.53))]));}
 step(a,b,t,height){const p=a.clone().lerp(b,t);p.y+=Math.sin(Math.PI*t)*height;return p;}
 sillStep(car,a,b,t,sill){a=carLocal(car,a);b=carLocal(car,b);sill-=car.position.y;t=THREE.MathUtils.clamp(t,0,1);const p=a.clone().lerp(b,smooth((t-.24)/.70)),apex=Math.max(a.y,b.y,sill+.20);p.z=THREE.MathUtils.lerp(a.z,b.z,smooth(t/.66));p.y=THREE.MathUtils.lerp(THREE.MathUtils.lerp(a.y,apex,smooth(t/.32)),b.y,smooth((t-.62)/.38));return carPoint(car,p);}
 restHand(root,yaw,side,hipsHeight){return root.clone().add(new THREE.Vector3(side==='Left'?.28:-.28,hipsHeight+.02,.12).applyAxisAngle(new THREE.Vector3(0,1,0),yaw));}
 pose(a,p){
  const player=this.player;player.speed=0;player.velY=0;player.onGround=true;player.group.rotation.y=player.yaw;
  a.leftHandTarget=p.leftHand.clone();
  const hips=player.position.clone();hips.y=a.car.position.y+p.hipsHeight;
  const side=a.layout.side??1;
  player.rig.applyVehicleEntry?.(0,{...p,hips,roof:{height:a.car.position.y+a.layout.roof,edge:carPoint(a.car,new THREE.Vector3(side*(a.layout.width+.25),0,0)),side:a.car.left.clone().multiplyScalar(side)},hands:{Left:p.leftHand,Right:p.rightHand}});
 }
}
