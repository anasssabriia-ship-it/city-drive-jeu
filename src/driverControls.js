// REDRIVER2 ProcessCarPad uses progressive digital steering and a quicker
// return to centre. SI-unit adaptation, keeping this game's four-wheel solver.
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
export function steeringStep(current,input,speed,dt,assist=0) {
 const limit=.54/(1+Math.abs(speed)/28),target=clamp(input,-1,1)*limit+assist;
 const rate=Math.abs(input)<.01?2.9:target*current<0?2.4:1.5;
 const change=Math.abs(input)>.01&&Math.abs(input)<.99?(target-current)*(1-Math.exp(-6*dt)):target-current;
 return clamp(current+clamp(change,-rate*dt,rate*dt),-limit,limit);
}
export function pedalTargets(ahead,gear,speed) {
 ahead=clamp(ahead,-1,1);
 // Brake the actual direction of travel, even after a collision or rollback.
 if(ahead*speed<-.35)return {gear,throttle:0,brake:Math.abs(ahead)};
 if(Math.abs(speed)<.45&&Math.abs(ahead)>.05)gear=ahead<0?-1:Math.max(1,gear);
 return {gear,throttle:ahead*gear>0?Math.abs(ahead):0,brake:0};
}
