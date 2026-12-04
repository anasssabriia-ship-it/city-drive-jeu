import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Input } from '../src/input.js';

test('pointer capture does not fire; right-button aim and left-button fire reset on focus loss',()=>{
  const oldAdd=globalThis.addEventListener,oldDocument=globalThis.document;
  const handlers=new Map(),domHandlers=new Map();
  const add=(map,name,handler)=>{if(!map.has(name))map.set(name,[]);map.get(name).push(handler);};
  const dispatch=(map,name,event={})=>{for(const h of map.get(name)??[])h(event);};
  globalThis.addEventListener=(name,handler)=>add(handlers,name,handler);
  globalThis.document={pointerLockElement:null,addEventListener:(name,handler)=>add(handlers,name,handler)};
  const dom={addEventListener:(name,handler)=>add(domHandlers,name,handler),requestPointerLock(){document.pointerLockElement=dom;}};
  try {
    const input=new Input(dom);
    dispatch(handlers,'mousedown',{button:0});dispatch(domHandlers,'click');assert.equal(input.fireHeld,false);
    dispatch(handlers,'mousedown',{button:2});assert.equal(input.aimHeld,true);assert.equal(input.fireHeld,false);
    dispatch(handlers,'mousedown',{button:0});assert.equal(input.firePressed,true);assert.equal(input.fireHeld,true);
    input.endFrame();assert.equal(input.firePressed,false);assert.equal(input.aimHeld,true);
    dispatch(handlers,'keydown',{code:'KeyW',key:'z',repeat:false,preventDefault(){}});
    dispatch(handlers,'blur');assert.equal(input.keys.size,0);assert.equal(input.pressed.size,0);
    assert.equal(input.fireHeld,false);assert.equal(input.aimHeld,false);
    document.pointerLockElement=null;dispatch(handlers,'pointerlockchange');assert.equal(input.firePressed,false);
  } finally {globalThis.addEventListener=oldAdd;globalThis.document=oldDocument;}
});
