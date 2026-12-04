// Predict the swept vehicle corridor, as in REDRIVER2's BuildCarCollisionBox
// and SetupCivJump. Evade across its motion, not directly ahead of its bumper.
export function vehicleThreat(person,vehicles) {
 let best=null;
 for(const car of vehicles){
  const p=car.position??car.pos;if(!p||car.wrecked)continue;
  if(Math.abs((p.y??0)-person.pos.y)>2)continue;
  const speed=car.speed??0,yaw=car.yaw??0;
  const vx=car.vel?.x??Math.sin(yaw)*speed,vz=car.vel?.y??Math.cos(yaw)*speed,v=Math.hypot(vx,vz);
  if(v<1.5)continue;
  const fx=vx/v,fz=vz/v;
  const dx=person.pos.x-p.x,dz=person.pos.z-p.z,along=dx*fx+dz*fz,side=dx*fz-dz*fx;
  const dot=Math.abs(fx*Math.sin(yaw)+fz*Math.cos(yaw)),cross=Math.abs(fx*Math.cos(yaw)-fz*Math.sin(yaw));
  const halfLength=dot*(car.halfLength??2.3)+cross*(car.halfWidth??1),halfWidth=dot*(car.halfWidth??1)+cross*(car.halfLength??2.3)+.65;
  const pedSide=(person.speed??0)*Math.sin((person.yaw??0)-Math.atan2(fx,fz));
  const t=Math.max(0,(along-halfLength)/v),futureSide=side+pedSide*t;
  if(along< -halfLength-.5||t>1.35||Math.abs(futureSide)>halfWidth||Math.hypot(dx,dz)>v*1.35+halfLength+2)continue;
  if(best&&t>=best.time)continue;
  const sign=Math.sign(side||futureSide||1);
  best={car,time:t,yaw:Math.atan2(fz*sign,-fx*sign),otherYaw:Math.atan2(-fz*sign,fx*sign),urgent:t<.65};
 }
 return best;
}
