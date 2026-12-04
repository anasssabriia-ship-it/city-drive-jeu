import assert from 'node:assert/strict';
import { test } from 'node:test';
import { BufferAttribute } from 'three';
import { mergeStatic, mergeOptions } from '../src/meshUtils.js';
import { cpuModule } from './helpers/cpu-modules.mjs';
import { staticFixture } from './helpers/static-geometry.mjs';
mergeOptions.budget = Infinity;
const { mergeStatic: before } = await cpuModule('render-backups/streaming_20261029/src/meshUtils.js');

for (const [layout, indexed, segments] of [['plain', true, 12], ['plain', false, 12], ['interleaved', true, 12],
  ['quantized', true, 12], ['plain', true, 110]]) {
  test(`static merge preserves geometry, attributes, winding and exclusions (${layout}, indexed=${indexed}, segments=${segments})`, async () => {
    const source = staticFixture({ layout, indexed, segments });
    const old = source.clone(true), current = source.clone(true);
    assert.equal(await mergeStatic(current), await before(old));
    assert.equal(current.children.length, old.children.length);
    for (let i = 0; i < old.children.length; i++) {
      const a = old.children[i], b = current.children[i];
      assert.equal(a.name, b.name);
      assert.equal(a.castShadow, b.castShadow); assert.equal(a.receiveShadow, b.receiveShadow);
      assert.deepEqual(a.userData, b.userData);
      if (!a.geometry) continue;
      for (const name of Object.keys(a.geometry.attributes)) {
        assert.deepEqual(a.geometry.attributes[name].array, b.geometry.attributes[name].array, name);
      }
      assert.deepEqual(a.geometry.index?.array, b.geometry.index?.array);
      assert.deepEqual(a.geometry.boundingBox, b.geometry.boundingBox);
      assert.deepEqual(a.geometry.boundingSphere, b.geometry.boundingSphere);
    }
    assert.ok(current.children.some((o) => o.name === 'spin_radar'));
    assert.ok(current.children.some((o) => o.userData.noMerge));
    assert.equal(source.children.length, 5);
  });
}

test('static merge also preserves tangent handedness and normalized colours',async()=>{
  const source=staticFixture({layout:'plain',indexed:true,segments:12});
  source.traverse(o=>{
    if(!o.isMesh)return;
    const n=o.geometry.attributes.position.count;
    const tangent=new Float32Array(n*4),color=new Uint8Array(n*3);
    for(let i=0;i<n;i++){tangent.set([1,0,0,i%2?-1:1],i*4);color.set([i%256,80,190],i*3)}
    o.geometry.setAttribute('tangent',new BufferAttribute(tangent,4));
    o.geometry.setAttribute('color',new BufferAttribute(color,3,true));
  });
  const old=source.clone(true),current=source.clone(true);await before(old);await mergeStatic(current);
  for(let i=0;i<old.children.length;i++)if(old.children[i].geometry){
    assert.deepEqual(current.children[i].geometry.attributes.tangent.array,old.children[i].geometry.attributes.tangent.array);
    assert.deepEqual(current.children[i].geometry.attributes.color.array,old.children[i].geometry.attributes.color.array);
  }
});

test('a single large material group yields while being merged',async()=>{
  const previous=mergeOptions.budget;mergeOptions.budget=0;
  const source=staticFixture({layout:'plain',indexed:true,segments:40});
  let turns=0;const timer=setInterval(()=>turns++,0);
  try {await mergeStatic(source);assert.ok(turns>3,`Only ${turns} event-loop turns`)}
  finally {clearInterval(timer);mergeOptions.budget=previous}
});
