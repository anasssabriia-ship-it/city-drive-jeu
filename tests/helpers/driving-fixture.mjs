import * as THREE from 'three';
import { KEYS } from '../../src/input.js';
import { cpuModule } from './cpu-modules.mjs';
export const blinkersStub=`export class Blinkers {
 constructor(){this.lit=false;} update(){return false;} toggle(){} toggleHazard(){}
}`;
export const { Car }=await cpuModule('src/car.js',{imports:{'./blinkers.js':blinkersStub}});
export const flatWorld={groundHeight:()=>0,pushSphere:()=>false,raycast:()=>null};
export function controls(ahead=0,steer=0,handbrake=false) {
  return {axis:(negative,positive)=>positive===KEYS.forward?ahead:positive===KEYS.left?steer:0,
    down:(code)=>code==='Space'&&handbrake,justPressed:()=>false};
}
export function carModel() {
  const body=new THREE.Group(),wheels=new THREE.Group(),spinners=[],frontPivots=[];
  for(const x of [-.84,.84])for(const z of [-1.4,1.4]) {
    const pivot=new THREE.Group(),spin=new THREE.Group();pivot.position.set(x,.36,z);
    pivot.add(spin);wheels.add(pivot);spinners.push(spin);if(z>0)frontPivots.push(pivot);
  }
  return {body,wheels,spinners,frontPivots,wheelRadius:.36,wheelBase:2.8,halfWidth:.98,halfLength:2.45};
}
export function makeCar(Type=Car){return new Type(new THREE.Scene(),carModel());}
export function simulate(car,seconds,input=controls(),fps=60,world=flatWorld,driving=true) {
  for(let frame=0;frame<Math.round(seconds*fps);frame++)car.update(1/fps,input,driving,world);
  return car;
}
