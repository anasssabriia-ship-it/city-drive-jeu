import assert from 'node:assert/strict';
import {test} from 'node:test';
import {Texture} from 'three';
import {backgroundImages,ImageDecodeQueue} from '../src/imageDecode.js';

test('image requests run in order with an animation opportunity between completions',async()=>{
  let worker;const frames=[],sent=[];
  const queue=new ImageDecodeQueue({createWorker:()=>worker={postMessage:message=>sent.push(message),terminate(){}},
    yieldFrame:()=>new Promise(resolve=>frames.push(resolve))});
  const first=queue.decode(new ArrayBuffer(2),'image/png',{}),second=queue.decode(new ArrayBuffer(3),'image/png',{});
  assert.equal(sent.length,1);const one={width:2};worker.onmessage({data:{id:sent[0].id,bitmap:one}});
  assert.equal(await first,one);await Promise.resolve();assert.equal(sent.length,1);
  frames.shift()();await Promise.resolve();await Promise.resolve();assert.equal(sent.length,2);
  const two={width:3};worker.onmessage({data:{id:sent[1].id,bitmap:two}});assert.equal(await second,two);
});

test('worker failure rejects both current and queued requests instead of hanging a model',async()=>{
  let worker;const queue=new ImageDecodeQueue({createWorker:()=>worker={postMessage(){},terminate(){}},yieldFrame:async()=>{}});
  const a=queue.decode(new ArrayBuffer(2),'image/png',{}),b=queue.decode(new ArrayBuffer(2),'image/png',{});
  const results=Promise.allSettled([a,b]);worker.onerror();assert.ok((await results).every(r=>r.status==='rejected'));
  await assert.rejects(queue.decode(new ArrayBuffer(1),'image/png',{}));
});

function parser(){
  const buffer=new Uint8Array([9,8,1,2,3,7]).buffer;
  let fallbacks=0;
  return {buffer,get fallbacks(){return fallbacks},json:{images:[{bufferView:0,mimeType:'image/png'}],bufferViews:[{buffer:0,byteOffset:2,byteLength:3}]},
    sourceCache:{},getDependency:async()=>buffer,
    loadImageSource(index){fallbacks++;const t=new Texture({width:1});this.sourceCache[index]=Promise.resolve(t);return this.sourceCache[index]}};
}

test('embedded images use an independent transferable slice and preserve cache cloning',async()=>{
  const p=parser(),bitmap={width:2,height:1};let calls=0;
  backgroundImages(p,{decode:async(buffer,mime,options)=>{
    calls++;assert.deepEqual([...new Uint8Array(buffer)],[1,2,3]);assert.equal(mime,'image/png');
    assert.deepEqual(options,{premultiplyAlpha:'none',colorSpaceConversion:'none'});
    structuredClone(buffer,{transfer:[buffer]});return bitmap;
  }});
  const loader={isImageBitmapLoader:true,options:{premultiplyAlpha:'none'}};
  const a=await p.loadImageSource(0,loader),b=await p.loadImageSource(0,loader);
  assert.equal(calls,1);assert.equal(p.fallbacks,0);assert.notEqual(a,b);assert.equal(a.image,bitmap);assert.equal(a.image,b.image);
  assert.equal(a.userData.mimeType,'image/png');assert.equal(p.buffer.byteLength,6);
  assert.deepEqual([...new Uint8Array(p.buffer)],[9,8,1,2,3,7]);
});

test('decode fallback clears its own cache entry before invoking the original loader',async()=>{
  const p=parser();backgroundImages(p,{decode:async()=>{throw Error('unsupported worker')}});
  const t=await p.loadImageSource(0,{isImageBitmapLoader:true,options:{}});
  assert.ok(t.isTexture);assert.equal(p.fallbacks,1);assert.equal(p.buffer.byteLength,6);
});

test('external images and unrecognised loaders keep their existing loading path',async()=>{
  const p=parser();backgroundImages(p,{decode:async()=>assert.fail('Worker should not be used')});
  await p.loadImageSource(0,{isKTX2Loader:true});assert.equal(p.fallbacks,1);
  p.json.images[0]={uri:'external.png'};await p.loadImageSource(0,{isImageBitmapLoader:true});assert.equal(p.fallbacks,2);
});

test('embedded KTX2 goes directly to the existing transcoder without detaching parser data',async()=>{
  const p=parser(),texture=new Texture();let calls=0;
  const loader={_createTexture:async buffer=>{
    calls++;assert.deepEqual([...new Uint8Array(buffer)],[1,2,3]);
    structuredClone(buffer,{transfer:[buffer]});return texture;
  }};
  p.options={ktx2Loader:loader};p.json.images[0].mimeType='image/ktx2';
  backgroundImages(p,{decode:async()=>assert.fail('KTX2 must use its own transcoder')});
  const a=await p.loadImageSource(0,loader),b=await p.loadImageSource(0,loader);
  assert.equal(a,texture);assert.notEqual(a,b);assert.equal(calls,1);assert.equal(p.fallbacks,0);
  assert.equal(a.userData.mimeType,'image/ktx2');assert.deepEqual([...new Uint8Array(p.buffer)],[9,8,1,2,3,7]);
});
