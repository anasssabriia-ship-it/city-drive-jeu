// Live Electron/CDP measurements. No gameplay/quality edits; isolated user data.
// node tools/profile_game.mjs LABEL [city] [GPU=auto|integrated] [load timeout s]
import {spawn} from 'node:child_process';
import {mkdir,readFile,writeFile,mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';

const [label='baseline',city='casablancaFull',gpu='auto',timeoutArg='90',source='current']=process.argv.slice(2);
const out=resolve('render-backups/fluidite_live_20261031',label);
await mkdir(out,{recursive:true});
const profile=await mkdtemp(join(tmpdir(),'city-perf-'));
const port=9241;
const pause=ms=>new Promise(r=>setTimeout(r,ms));
class CDP {
  static async connect(url){const c=new CDP();c.ws=new WebSocket(url);await new Promise((r,j)=>{c.ws.onopen=r;c.ws.onerror=j});c.id=0;c.pending=new Map();c.events=[];c.ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id&&c.pending.has(m.id)){const p=c.pending.get(m.id);clearTimeout(p.timer);c.pending.delete(m.id);m.error?p.no(Error(JSON.stringify(m.error))):p.ok(m.result)}else c.events.push(m)};return c}
  call(method,params={},timeout=10000){return new Promise((ok,no)=>{const id=++this.id,timer=setTimeout(()=>{this.pending.delete(id);no(Error('Timeout '+method))},timeout);this.pending.set(id,{ok,no,timer});this.ws.send(JSON.stringify({id,method,params}))})}
  async eval(expression,timeout=10000){const r=await this.call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true},timeout);if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value}
  close(){this.ws.close();for(const p of this.pending.values()){clearTimeout(p.timer);p.no(Error('CDP closed'))}this.pending.clear()}
}
const env={...process.env};
for(const k of ['CITY_DRIVE_SCREENSHOT','CITY_DRIVE_GPUINFO','CITY_DRIVE_VIEW','CITY_DRIVE_EVAL','__NV_PRIME_RENDER_OFFLOAD','__GLX_VENDOR_LIBRARY_NAME','__EGL_VENDOR_LIBRARY_FILENAMES']) delete env[k];
env.CITY_DRIVE_SPAWN='100,-280';
if(gpu==='integrated') env.CITY_DRIVE_GPU='integrated';
else {delete env.CITY_DRIVE_GPU;Object.assign(env,{__NV_PRIME_RENDER_OFFLOAD:'1',__GLX_VENDOR_LIBRARY_NAME:'nvidia',__EGL_VENDOR_LIBRARY_FILENAMES:'/usr/share/glvnd/egl_vendor.d/10_nvidia.json'})}
let entry='.';
if(source==='before'||gpu==='vulkan') {
  // Serve the saved JS at its original app:// URLs. Assets and Electron settings
  // remain identical; do not overwrite the working checkout for A/B runs.
  let code=await readFile(source==='before'?'render-backups/fluidite_live_20261031/before/electron/main.cjs':'electron/main.cjs','utf8');
  code=code.replace("const ROOT = path.join(__dirname, '..');",`const ROOT = ${JSON.stringify(resolve('.'))};`);
  code=code.replace('const file = path.normalize(path.join(ROOT, decodeURIComponent(pathname)));','let file = path.normalize(path.join(ROOT, decodeURIComponent(pathname)));');
  if(source==='before')code=code.replace("if (!fs.existsSync(file)) return new Response('Not found', { status: 404 });",`if (pathname.startsWith('/src/')) { const saved=path.join(ROOT,'render-backups/fluidite_live_20261031/before',decodeURIComponent(pathname).slice(1));if(fs.existsSync(saved))file=saved; }\n    if (!fs.existsSync(file)) return new Response('Not found', { status: 404 });`);
  if(gpu==='vulkan')code=code.replace("app.commandLine.appendSwitch('use-angle', 'gl-egl');","app.commandLine.appendSwitch('use-angle', 'vulkan');");
  entry=join(out,'reference-launcher.cjs');await writeFile(entry,code);
}
const child=spawn(resolve('node_modules/.bin/electron'),[entry,`--user-data-dir=${profile}`,`--remote-debugging-port=${port}`,'--remote-debugging-address=127.0.0.1','--enable-logging=stderr'],{cwd:resolve('.'),env,detached:true,stdio:['ignore','pipe','pipe']});
let log='';child.stdout.on('data',b=>log+=b);child.stderr.on('data',b=>log+=b);
let c,browser,timer;
const started=Date.now(),report={label,city,gpu,source,frameCpuSampling:process.env.PROFILE_FRAMES==='1',started:new Date().toISOString(),memory:[],events:[]};
report.systemMemoryBefore=await readFile('/proc/meminfo','utf8');
try {
 let pages;
 for(let i=0;i<100;i++){try{pages=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();if(pages.some(p=>p.type==='page'))break}catch{}await pause(150)}
 const page=pages?.find(p=>p.type==='page');if(!page)throw Error('No Electron page');
 c=await CDP.connect(page.webSocketDebuggerUrl);
 const version=await(await fetch(`http://127.0.0.1:${port}/json/version`)).json();browser=await CDP.connect(version.webSocketDebuggerUrl);
 await c.call('Runtime.enable');await c.call('Log.enable');await c.call('Network.enable');
 await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`window.__perfTasks=[];new PerformanceObserver(l=>{for(const e of l.getEntries())__perfTasks.push({start:e.startTime,duration:e.duration})}).observe({type:'longtask',buffered:true});`});
 await c.call('Profiler.enable');await c.call('Profiler.setSamplingInterval',{interval:1000});await c.call('Profiler.start');
 await c.call('Page.navigate',{url:`app://game/index.html?city=${city}&spawn=100,-280`});
 let sampling=false;
 if(process.env.PROFILE_MEMORY!=='0')timer=setInterval(async()=>{if(sampling)return;sampling=true;try{const p=await browser.call('SystemInfo.getProcessInfo',{},2000);let total=0;const entries=[];for(const x of p.processInfo){try{const status=await readFile(`/proc/${x.id}/status`,'utf8');const rss=Number(status.match(/^VmRSS:\s+(\d+)/m)?.[1]??0);total+=rss;entries.push({type:x.type,pid:x.id,rssKiB:rss})}catch{}}report.memory.push({ms:Date.now()-started,rssMiB:total/1024,processes:entries})}catch{}finally{sampling=false}},1000);
 const deadline=started+Number(timeoutArg)*1000;
 let ready=false;
 while(Date.now()<deadline){
  if(c.events.some(e=>e.method==='Inspector.targetCrashed'))throw Error('Renderer crashed during startup');
  try{ready=await c.eval(`!!window.game && document.getElementById('hint')?.textContent !== 'Chargement de la ville…'`,3000);if(ready)break}catch(e){if(!String(e).includes('Timeout'))report.events.push(String(e))}
  await pause(700);
 }
 report.loadMs=Date.now()-started;report.ready=ready;
 const initProfile=await c.call('Profiler.stop',{},5000).catch(()=>null);if(initProfile)await writeFile(join(out,'startup.cpuprofile'),JSON.stringify(initProfile.profile));
 if(!ready)throw Error('Startup timeout');
 await c.eval(`game.setTime(13);game.followCam.yaw=3.0;game.followCam.pitch=.2;game.player.group.visible=true;`);
 await pause(4000);
 await c.eval(`window.__perfTasks=[];new PerformanceObserver(l=>{for(const e of l.getEntries())__perfTasks.push({start:e.startTime,duration:e.duration})}).observe({type:'longtask',buffered:true});
   const originalRender=game.graphics.render.bind(game.graphics);game.graphics.render=function(...args){game.renderer.info.autoReset=false;game.renderer.info.reset();const result=originalRender(...args);game.__drawStats={...game.renderer.info.render};return result;};`);
 report.settings=await c.eval(`(()=>{const gl=game.renderer.getContext(),e=gl.getExtension('WEBGL_debug_renderer_info');return{gpu:e?gl.getParameter(e.UNMASKED_RENDERER_WEBGL):null,canvas:[gl.drawingBufferWidth,gl.drawingBufferHeight],graphics:{upscale:game.graphics.upscale,ao:game.graphics.ao.enabled},mode:game.mode(),landmarks:game.city.landmarks?.map(l=>({url:l.def.url,loaded:!!l.root,always:l.always})),textures:game.renderer.info.memory.textures,geometries:game.renderer.info.memory.geometries,memory:performance.memory&&{used:performance.memory.usedJSHeapSize,total:performance.memory.totalJSHeapSize},longTasks:window.__perfTasks}})()`);
 // Browser process enumeration can block its compositor. Never poll it while
 // measuring animation intervals; peak RSS here describes startup only.
 clearInterval(timer);
 await c.eval(`window.__loadEvents=[];const upload=game.city.options.upload;game.city.options.upload=async root=>{const start=performance.now(),landmark=game.city.landmarks?.find(l=>l.loadingRoot===root||l.root===root);await upload(root);__loadEvents.push({start,duration:performance.now()-start,url:landmark?.def.url??root.name})};`);
 const zones=await c.eval('({closed:game.city.options.closedRoads,clear:game.city.options.clearZones,roads:game.city.options.roads})');await writeFile(join(out,'zones.json'),JSON.stringify(zones));
 if(await c.eval('!!game.landmarkVisibility')) {
   const check=await c.eval(`(()=>{const g=game.graphics,camera=g.renderPass.camera,v=game.landmarkVisibility,saved=g.timeOverride;g.timeOverride=1234;v.reset();g.render(camera);const before=game.renderer.domElement.toDataURL('image/png');v.update(camera,g.sun,game.renderer.shadowMap.enabled);g.render(camera);const after=game.renderer.domElement.toDataURL('image/png');g.timeOverride=saved;return{before,after,stats:{...v.stats}}})()`);
   for(const key of ['before','after'])await writeFile(join(out,'visibility-'+key+'.png'),Buffer.from(check[key].split(',')[1],'base64'));
   report.visibility=check.stats;
 }
 const measure=async(name,setup='')=>{await c.eval(setup||'void 0');await pause(1200);if(report.frameCpuSampling)await c.call('Profiler.start');const data=await c.eval(`new Promise(done=>{game.profile={};game.performance.reset();const values=[];let last=performance.now(),start=last;function f(){const now=performance.now();values.push(now-last);last=now;if(now-start<6500)requestAnimationFrame(f);else{values.shift();const s=values.slice().sort((a,b)=>a-b),q=p=>s[Math.floor((s.length-1)*p)]??0;const sections=Object.fromEntries(Object.entries(game.profile).map(([k,v])=>[k,k==='frames'?v:v/game.profile.frames]));game.profile=null;done({frames:values.length,fps:values.length*1000/(now-start),medianMs:q(.5),p95Ms:q(.95),p99Ms:q(.99),over50ms:values.filter(x=>x>50).length,worstMs:s.at(-1),sections,draw:game.__drawStats,cache:game.city.memoryCache?.report(),timings:game.performance.report(),longTasks:window.__perfTasks.slice(-6),position:game.player.position,carSpeed:game.car.speed,carPosition:game.car.position})}}requestAnimationFrame(f)})`,18000);if(report.frameCpuSampling){const p=await c.call('Profiler.stop');await writeFile(join(out,name+'.cpuprofile'),JSON.stringify(p.profile))}return{name,...data}};
 report.scenarios=[];
 if(process.env.PROFILE_TRACE==='1')await browser.call('Tracing.start',{categories:'toplevel,devtools.timeline,v8',transferMode:'ReturnAsStream',streamCompression:'gzip'});
 for(const [name,setup] of [['still','game.off={}'],['no_minimap','game.off={minimap:1}'],['no_landmark_culling','game.off={landmarkCulling:1}'],['still_again','game.off={}'],['no_shadows','game.off={shadows:1}'],['no_crowd','game.off={crowd:1}'],['no_ocean','game.off={ocean:1}'],
 ['cpu_minimap',`(async()=>{game.off={};const {MapUI}=await import('app://game/src/minimap.js');const draw=MapUI.prototype.drawMini;MapUI.prototype.drawMini=function(state){if(!this.__cpuCanvas){const canvas=document.createElement('canvas');canvas.id=this.mini.id;canvas.width=this.mini.width;canvas.height=this.mini.height;canvas.getContext('2d',{willReadFrequently:true});this.mini.replaceWith(canvas);this.mini=canvas;this.__cpuCanvas=true}return draw.call(this,state)}})()`],
 ['cpu_minimap_again','game.off={}'],
 ['walking',`game.off={};dispatchEvent(new KeyboardEvent('keydown',{code:'KeyW',key:'w'}))`],
 ['driving',`dispatchEvent(new KeyboardEvent('keyup',{code:'KeyW',key:'w'}));game.off={};const car=game.car;car.position.set(-30.5,0,-90);car.position.y=game.city.collider.groundHeight(-30.5,300,-90,0);car.yaw=-2.91;car.speed=0;car.vel.set(0,0,0);game.player.position.copy(car.position);game.player.position.x+=2.3;game.player.onGround=true;game.enterCar();dispatchEvent(new KeyboardEvent('keydown',{code:'KeyW',key:'w'}))`]]){if(process.env.PROFILE_CASES&&!process.env.PROFILE_CASES.split(',').includes(name))continue;const data=await measure(name,setup);report.scenarios.push(data);console.log(JSON.stringify({label,...data}));await writeFile(join(out,'report.json'),JSON.stringify(report,null,2)+'\n')}
 await c.eval(`dispatchEvent(new KeyboardEvent('keyup',{code:'KeyW',key:'w'}))`);
 report.loadEvents=await c.eval('window.__loadEvents');
 if(process.env.PROFILE_TRACE==='1') {
   await browser.call('Tracing.end');let complete;
   for(let i=0;i<300;i++){complete=browser.events.find(e=>e.method==='Tracing.tracingComplete');if(complete)break;await pause(100)}
   if(complete){const chunks=[];for(;;){const r=await browser.call('IO.read',{handle:complete.params.stream,size:1048576});chunks.push(Buffer.from(r.data,r.base64Encoded?'base64':'utf8'));if(r.eof)break}await writeFile(join(out,'trace.json.gz'),Buffer.concat(chunks));await browser.call('IO.close',{handle:complete.params.stream})}
   else report.traceError='Tracing.tracingComplete did not arrive within 30 s';
 }
 await c.eval('game.off={}');
 const shot=await c.call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await writeFile(join(out,'game.png'),Buffer.from(shot.data,'base64'));
 report.ready=true;
}catch(e){report.error=String(e);console.log(JSON.stringify({label,error:report.error,loadMs:Date.now()-started}));process.exitCode=1}
finally{clearInterval(timer);report.peakRssMiB=report.memory.length?Math.max(...report.memory.map(x=>x.rssMiB)):null;report.elapsedMs=Date.now()-started;report.events.push(...(c?.events??[]).filter(e=>['Runtime.exceptionThrown','Inspector.targetCrashed','Log.entryAdded'].includes(e.method)));await writeFile(join(out,'report.json'),JSON.stringify(report,null,2)+'\n');await writeFile(join(out,'electron.log'),log);c?.close();browser?.close();try{process.kill(-child.pid,'SIGTERM')}catch{}await pause(700);try{process.kill(-child.pid,'SIGKILL')}catch{}await rm(profile,{recursive:true,force:true}).catch(()=>{});console.log(JSON.stringify({label,ready:report.ready,error:report.error,peakRssMiB:report.peakRssMiB,elapsedMs:report.elapsedMs}))}
