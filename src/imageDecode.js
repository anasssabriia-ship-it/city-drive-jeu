import {Texture} from 'three';

const afterFrame=()=>new Promise(resolve=>globalThis.document?.hidden||typeof requestAnimationFrame!=='function'
  ?setTimeout(resolve,0):requestAnimationFrame(()=>setTimeout(resolve,0)));

// Encoded inputs belong to this queue, never to a glTF parser's buffer cache.
// One decode at a time, with a painted frame before starting the next image.
export class ImageDecodeQueue {
  constructor({createWorker=()=>new Worker(new URL('./imageDecodeWorker.js',import.meta.url),{type:'module'}),yieldFrame=afterFrame}={}) {
    this.createWorker=createWorker;this.yieldFrame=yieldFrame;this.queue=[];this.active=null;this.worker=null;this.waiting=false;this.failed=false;this.serial=0;
    this.stats={decoded:0,failures:0,bytes:0,fallbacks:0,compressedDirect:0};
  }
  decode(buffer,mimeType,options) {
    if(this.failed)return Promise.reject(Error('Image decoder unavailable'));
    return new Promise((resolve,reject)=>{
      this.queue.push({id:++this.serial,buffer,mimeType,options,resolve,reject});this.pump();
    });
  }
  pump() {
    if(this.active||this.waiting||this.failed||!this.queue.length)return;
    try {
      if(!this.worker){
        this.worker=this.createWorker();
        this.worker.onmessage=event=>this.complete(event.data);
        this.worker.onerror=()=>this.fail(Error('Image decoder worker failed'));
        this.worker.onmessageerror=()=>this.fail(Error('Image decoder message failed'));
      }
      const job=this.queue.shift();this.active=job;
      this.stats.bytes+=job.buffer.byteLength;
      this.worker.postMessage({id:job.id,buffer:job.buffer,mimeType:job.mimeType,options:job.options},[job.buffer]);
    }catch(error){this.fail(error)}
  }
  complete(message) {
    const job=this.active;
    if(!job||message.id!==job.id){message.bitmap?.close?.();return}
    this.active=null;this.waiting=true;
    if(message.error){this.stats.failures++;job.reject(Error(message.error))}else{this.stats.decoded++;job.resolve(message.bitmap)}
    Promise.resolve().then(()=>this.yieldFrame()).then(()=>{this.waiting=false;this.pump()},error=>this.fail(error));
  }
  fail(error) {
    this.failed=true;this.worker?.terminate();this.worker=null;
    this.stats.failures++;
    this.active?.reject(error);this.active=null;
    for(const job of this.queue)job.reject(error);this.queue.length=0;
  }
}

export const imageDecoder=new ImageDecodeQueue();

// Keep glTF's source cache/texture cloning semantics. Embedded KTX2 data goes
// straight to the existing transcoder, avoiding Blob -> URL -> fetch copies.
// External/unsupported images retain Three.js's normal loader.
export function backgroundImages(parser,decoder=imageDecoder) {
  const original=parser.loadImageSource;
  parser.loadImageSource=function(index,loader) {
    const image=this.json.images[index],view=this.json.bufferViews?.[image.bufferView];
    const compressed=loader===this.options?.ktx2Loader&&typeof loader._createTexture==='function';
    if((!loader.isImageBitmapLoader&&!compressed)||image.bufferView===undefined||!view||view.extensions
      ||(!compressed&&!globalThis.Worker&&decoder===imageDecoder))return original.call(this,index,loader);
    if(this.sourceCache[index]!==undefined)return this.sourceCache[index].then(texture=>texture.clone());
    const options={...loader.options,colorSpaceConversion:'none'};
    const pending=this.getDependency('buffer',view.buffer).then(buffer=>{
      // Own a single slice; transferring it cannot detach source geometry or
      // a bufferView subsequently requested by another glTF extension.
      const start=view.byteOffset??0;
      const owned=buffer.slice(start,start+view.byteLength);
      if(compressed){
        // Three.js 0.160.0's guarded internal entry used by KTX2Loader.load.
        if(decoder.stats)decoder.stats.compressedDirect++;
        return loader._createTexture(owned);
      }
      return decoder.decode(owned,image.mimeType,options);
    }).then(image=>{
      if(compressed){image.userData.mimeType=this.json.images[index].mimeType;return image}
      const texture=new Texture(image);texture.needsUpdate=true;texture.userData.mimeType=this.json.images[index].mimeType;return texture;
    }).catch(error=>{
      if(decoder.stats)decoder.stats.fallbacks++;
      if(this.sourceCache[index]===pending)delete this.sourceCache[index];
      return original.call(this,index,loader);
    });
    this.sourceCache[index]=pending;return pending;
  };
  return {name:'GAME_background_images'};
}
