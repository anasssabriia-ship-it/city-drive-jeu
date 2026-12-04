// Isolated live diagnosis: GPU/CPU trace, exact GL stalls and every frame interval.
// node tools/diagnostics/freeze_live.mjs LABEL
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {spawn} from 'node:child_process';
import {launchGame,pause} from './gameSession.mjs';

const label=process.argv[2]??'baseline';
if(!/^[a-zA-Z0-9_-]+$/.test(label))throw Error('Invalid label');
const out=resolve('render-backups/freeze_live_20261110',label);
const trace=process.env.FREEZE_TRACE==='1';
const full=process.argv[3]==='full';
const routeMeters=Number(process.env.FREEZE_ROUTE_METERS??650);
const driveMs=Number(process.env.FREEZE_DRIVE_MS??45000);
const spot=JSON.parse(process.env.FREEZE_SPOT??(full?'{"name":"mosquee","x":-30.5,"z":-90,"yaw":-2.91}':'{"name":"corniche_remaining_freeze","x":-2850,"z":710,"yaw":-1.5}'));
await mkdir(out,{recursive:true});
const report={label,started:new Date().toISOString(),phases:[],systemBefore:await readFile('/proc/meminfo','utf8')};
const save=()=>writeFile(join(out,'report.json'),JSON.stringify(report,null,2)+'\n');
let session,sampler;
try{
  session=await launchGame(out,{port:9263,spawnPoint:`${spot.x},${spot.z}`});
  const {page,browser}=session;
  sampler=spawn('python3',['tools/diagnostics/sample_system.py',String(session.child.pid),join(out,'system.jsonl')],{stdio:'ignore'});
  report.loadMs=session.loadMs;
  report.settings=await page.eval("import('app://game/tools/diagnostics/drivingPage.mjs').then(m=>m.install(game))");
  report.gpu=await browser.call('SystemInfo.getInfo');
  report.imageDecodeValidation=await page.eval(`(async()=>{
    const module=await import('app://game/src/imageDecode.js');
    if(!module.imageDecoder)return null;
    const buffer=await(await fetch('assets/textures/sidewalk/paving_grey.jpg')).arrayBuffer();
    const options={premultiplyAlpha:'none',colorSpaceConversion:'none'};
    const a=await createImageBitmap(new Blob([buffer],{type:'image/jpeg'}),options);
    const b=await module.imageDecoder.decode(buffer.slice(0),'image/jpeg',options);
    const pixels=image=>{const c=new OffscreenCanvas(image.width,image.height);const ctx=c.getContext('2d',{willReadFrequently:true});ctx.drawImage(image,0,0);return ctx.getImageData(0,0,c.width,c.height).data};
    const x=pixels(a),y=pixels(b);let maxDifference=0;
    for(let i=0;i<x.length;i++)maxDifference=Math.max(maxDifference,Math.abs(x[i]-y[i]));
    const result={width:a.width,height:a.height,maxDifference,decodedBytes:x.length};a.close();b.close();
    if(maxDifference)throw Error('Worker image pixels changed: '+maxDifference);return result;
  })()`,60000);
  report.compressedDecodeValidation=await page.eval(`(async()=>{
    const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');
    const loader=new GLTFLoader();await loader.parseAsync(JSON.stringify({asset:{version:'2.0'},scenes:[{nodes:[]}],scene:0,nodes:[]}),'');
    const decoder=loader.ktx2Loader;
    const data=await(await fetch('assets/corniche_elargie/route_0.k.glb')).arrayBuffer();
    const view=new DataView(data),length=view.getUint32(12,true),json=JSON.parse(new TextDecoder().decode(new Uint8Array(data,20,length)));
    const im=json.images.find(im=>im.mimeType==='image/ktx2'),bv=json.bufferViews[im.bufferView],start=28+length+(bv.byteOffset??0);
    const bytes=data.slice(start,start+bv.byteLength),url=URL.createObjectURL(new Blob([bytes],{type:'image/ktx2'}));
    let original;
    try{original=await new Promise((resolve,reject)=>decoder.load(url,resolve,undefined,reject))}finally{URL.revokeObjectURL(url)}
    const direct=await decoder._createTexture(bytes.slice(0));
    let maxDifference=0,total=0;
    if(original.format!==direct.format||original.colorSpace!==direct.colorSpace||original.mipmaps.length!==direct.mipmaps.length)throw Error('Compressed texture metadata changed');
    original.mipmaps.forEach((a,k)=>{const b=direct.mipmaps[k];if(a.width!==b.width||a.height!==b.height||a.data.length!==b.data.length)throw Error('Compressed mip shape changed');
      for(let i=0;i<a.data.length;i++)maxDifference=Math.max(maxDifference,Math.abs(a.data[i]-b.data[i]));total+=a.data.length});
    const result={maxDifference,mipmaps:original.mipmaps.length,bytes:total,width:original.image.width,height:original.image.height};original.dispose();direct.dispose();
    if(maxDifference)throw Error('Compressed mip bytes changed');return result;
  })()`,60000);
  await writeFile(join(out,'cut-zones.json'),JSON.stringify(await page.eval('game.city.options.cutZones')));
  console.log('READY',JSON.stringify(report.settings));await save();
  await page.eval(`(()=>{
    const gl=game.renderer.getContext();window.freezeProbe={slow:[],gl:{},programs:[],initialPrograms:game.renderer.info.programs.map(p=>p.cacheKey),timeOrigin:performance.timeOrigin};
    freezeProbe.traffic={steps:0,maxStep:0,maxHeadingStep:0,sharpTurns:[],jumps:[]};
    const drive=game.traffic.drive;
    game.traffic.drive=function(car,dt,obstacles){
      const x=car.pos.x,z=car.pos.z,yaw=car.yaw,result=drive.call(this,car,dt,obstacles),stats=freezeProbe.traffic;
      if(!car.parked&&car.edge){
        const distance=Math.hypot(car.pos.x-x,car.pos.z-z),angle=Math.abs(Math.atan2(Math.sin(car.yaw-yaw),Math.cos(car.yaw-yaw)));
        stats.steps++;stats.maxStep=Math.max(stats.maxStep,distance);stats.maxHeadingStep=Math.max(stats.maxHeadingStep,angle);
        if(angle>.25&&dt<.1&&stats.sharpTurns.length<30)stats.sharpTurns.push({x,z,angle,dt,edge:car.edge.id,s:car.s});
        if(distance>Math.max(2,car.speed*dt*1.7+.4)&&stats.jumps.length<30)stats.jumps.push({x,z,distance,dt});
      }
      return result;
    };
    for(const name of ['bufferData','bufferSubData','texImage2D','texSubImage2D','compressedTexImage2D','compressedTexSubImage2D','generateMipmap','linkProgram','getProgramParameter','getShaderParameter','getProgramInfoLog','getShaderInfoLog','getActiveUniform','getActiveAttrib','getUniformLocation','readPixels']){
      const original=gl[name];if(!original)continue;
      const s=freezeProbe.gl[name]={calls:0,total:0,max:0};
      gl[name]=function(...args){const start=performance.now();try{return original.apply(this,args)}finally{
        const ms=performance.now()-start;s.calls++;s.total+=ms;s.max=Math.max(s.max,ms);
        if(ms>8){
          const object=freezeProbe.currentObject;
          const mesh=object?{name:object.name,instanced:!!object.isInstancedMesh,count:object.count,
            bytes:Object.values(object.geometry?.attributes??{}).reduce((n,a)=>n+(a.array?.byteLength??a.data?.array?.byteLength??0),0)}:null;
          freezeProbe.slow.push({name,start,ms,mesh,stack:new Error().stack.split('\\n').slice(2,9).join(' < ')});
        }
      }};
    }
    const render=game.renderer.renderBufferDirect;
    game.renderer.renderBufferDirect=function(...args){const previous=freezeProbe.currentObject;freezeProbe.currentObject=args[4];try{return render.apply(this,args)}finally{freezeProbe.currentObject=previous}};
    for(const name of ['upload','precompile']){
      const original=game.city.options[name];
      game.city.options[name]=async function(root,...rest){const start=performance.now(),before=new Set(game.renderer.info.programs);try{return await original.call(this,root,...rest)}finally{
        if(name==='precompile')root.traverse(object=>{for(const material of [].concat(object.material??[])){
          const programs=game.renderer.properties.get(material).programs;
          for(const [key,program] of programs??[]){if(before.has(program)||freezeProbe.programs.some(p=>p.key===key))continue;
            const spec={};for(const field of ['type','name','side','vertexColors','flatShading','transparent','alphaTest','alphaHash','premultipliedAlpha','dithering','normalMapType','fog','toneMapped','depthPacking','metalness','roughness','transmission','clearcoat'])spec[field]=material[field];
            spec.maps={};for(const [field,value] of Object.entries(material))if(value?.isTexture)spec.maps[field]={channel:value.channel,colorSpace:value.colorSpace,mapping:value.mapping};
            freezeProbe.programs.push({key,spec,time:performance.now(),instanced:!!object.isInstancedMesh,attributes:Object.fromEntries(Object.entries(object.geometry?.attributes??{}).map(([k,v])=>[k,v.itemSize])),custom:material.customProgramCacheKey()});
          }
        }});
        freezeProbe.slow.push({name,root:root.name,start,ms:performance.now()-start,asynchronous:true});
      }};
    }
    drivingAudit.cruiseSpeed=14;drivingAudit.routeLength=${routeMeters};
    return true;
  })()`);
  report.route=full?await page.eval("import('app://game/tools/diagnostics/cornicheRoute.mjs').then(m=>m.cornicheRoute(game.traffic))"):await page.eval(`drivingAudit.plan(${JSON.stringify(spot)})`);
  if(trace)await browser.call('Tracing.start',{categories:'toplevel,devtools.timeline,v8,gpu',transferMode:'ReturnAsStream',streamCompression:'gzip'});
  await page.call('Performance.enable');report.clockMetrics=await page.call('Performance.getMetrics');
  await page.call('Profiler.enable');await page.call('Profiler.setSamplingInterval',{interval:1000});await page.call('Profiler.start');
  report.preparation=await page.eval(`drivingAudit.prepare(${JSON.stringify(report.route)})`,120000);
  if(full){
    await page.eval("import('app://game/tools/diagnostics/cornicheRoute.mjs').then(m=>m.railDriver(game,drivingAudit,35))");
    report.settings.conditions='Continuous streaming stress route at 35 m/s; car position controlled by the test, normal traffic/crowd, police disabled in this isolated session.';
  }
  report.shaderValidation=await page.eval(`(()=>{
    const gl=game.renderer.getContext(),programs=game.renderer.info.programs;
    const failed=programs.filter(p=>!gl.getProgramParameter(p.program,gl.LINK_STATUS)).map(p=>({name:p.name,log:gl.getProgramInfoLog(p.program)}));
    return {programs:programs.length,failed};
  })()`);
  if(report.shaderValidation.failed.length)throw Error('Shader link failed: '+JSON.stringify(report.shaderValidation.failed));
  console.log('PREPARED');await save();
  const movingDuration=full?Math.ceil(report.route.length/35*1000*1.3)+10000:driveMs;
  for(const [name,duration,move] of [['stationary_loading',12000,false],['moving_first',movingDuration,true],['stationary_after',12000,false]]){
    const result=await page.eval(`drivingAudit.sample(${JSON.stringify(name)},${duration},{move:${move}})`,duration+60000);
    const {rows,...summary}=result;report.phases.push(summary);
    if(full&&name==='moving_first')report.completedRouteM=rows.at(-1)?.[10]??0;
    await writeFile(join(out,name+'.json'),JSON.stringify(result)+'\n');await save();
    console.log('PHASE',JSON.stringify({name,fps:result.fps,p95:result.p95Ms,worst:result.worstMs,over100:result.over100ms,over500:result.over500ms,distance:result.distance,valid:result.validDriving}));
  }
  report.instrumentation=await page.eval('freezeProbe');
  report.finalProgramKeys=await page.eval('game.renderer.info.programs.map(p=>p.cacheKey)');
  report.imageDecodeStats=await page.eval("import('app://game/src/imageDecode.js').then(m=>({...m.imageDecoder.stats}))");
  const {profile}=await page.call('Profiler.stop',{},30000);
  await writeFile(join(out,'cpu.cpuprofile'),JSON.stringify(profile));
  if(trace){await browser.call('Tracing.end');let complete;
  for(let i=0;i<300;i++){complete=browser.events.find(e=>e.method==='Tracing.tracingComplete');if(complete)break;await pause(100)}
  if(complete){
    const chunks=[];
    for(;;){const r=await browser.call('IO.read',{handle:complete.params.stream,size:1048576});chunks.push(Buffer.from(r.data,r.base64Encoded?'base64':'utf8'));if(r.eof)break}
    await writeFile(join(out,'trace.json.gz'),Buffer.concat(chunks));await browser.call('IO.close',{handle:complete.params.stream});
  }else report.traceError='Trace completion timeout';}
  report.runtimeErrors=page.events.filter(e=>e.method==='Runtime.exceptionThrown'||e.method==='Inspector.targetCrashed');
  if(report.runtimeErrors.length)throw Error('Runtime exceptions during driving audit');
  if(full&&report.completedRouteM<report.route.length-50)throw Error('Incomplete streaming route: '+report.completedRouteM+' / '+report.route.length);
  await session.screenshot('final.png');
}catch(e){report.error=String(e);process.exitCode=1;console.log('ERROR',String(e))}
finally{report.ended=new Date().toISOString();await save();sampler?.kill();await session?.close()}
