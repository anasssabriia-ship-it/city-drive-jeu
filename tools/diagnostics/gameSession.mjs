import {readFileSync} from 'node:fs';
import {spawn} from 'node:child_process';
import {mkdir,writeFile,mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
export const pause=ms=>new Promise(r=>setTimeout(r,ms));
export class CDP {
  static async connect(url) {
    const c=new CDP();c.ws=new WebSocket(url);await new Promise((r,j)=>{c.ws.onopen=r;c.ws.onerror=j});
    c.id=0;c.pending=new Map();c.events=[];
    const rejectPending=message=>{for(const p of c.pending.values()){clearTimeout(p.timer);p.no(Error(message))}c.pending.clear()};
    c.ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id&&c.pending.has(m.id)){const p=c.pending.get(m.id);clearTimeout(p.timer);c.pending.delete(m.id);m.error?p.no(Error(JSON.stringify(m.error))):p.ok(m.result)}else c.events.push(m);if(m.method==='Inspector.targetCrashed')rejectPending('Inspector.targetCrashed')};
    c.ws.onclose=()=>rejectPending('Inspector connection closed');
    return c;
  }
  call(method,params={},timeout=15000) {return new Promise((ok,no)=>{const id=++this.id,timer=setTimeout(()=>{this.pending.delete(id);no(Error('Timeout '+method))},timeout);this.pending.set(id,{ok,no,timer});this.ws.send(JSON.stringify({id,method,params}))})}
  async eval(expression,timeout=15000) {const r=await this.call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true},timeout);if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value}
  close() {this.ws.close();for(const p of this.pending.values()){clearTimeout(p.timer);p.no(Error('Session closed'))}this.pending.clear()}
}

function primeNvidia(){try{return readFileSync('/etc/prime-discrete','utf8').trim()==='on'}catch{return false}}
export async function launchGame(out,{port=9251,spawnPoint='-30.5,-90',gpu='nvidia'}={}) {
  let occupied=false;
  try {await fetch(`http://127.0.0.1:${port}/json/version`,{signal:AbortSignal.timeout(500)});occupied=true}catch{}
  if(occupied)throw Error(`Audit port ${port} is already in use; refusing to attach to another session`);
  await mkdir(out,{recursive:true});const keepProfile=process.env.AUDIT_PROFILE_DIR;const profile=keepProfile??await mkdtemp(join(tmpdir(),'city-driving-audit-'));if(keepProfile)await mkdir(keepProfile,{recursive:true});
  const env={...process.env};for(const k of ['CITY_DRIVE_SCREENSHOT','CITY_DRIVE_GPUINFO','CITY_DRIVE_VIEW','CITY_DRIVE_EVAL','__NV_PRIME_RENDER_OFFLOAD','__GLX_VENDOR_LIBRARY_NAME','__EGL_VENDOR_LIBRARY_FILENAMES'])delete env[k];
  env.CITY_DRIVE_SPAWN=spawnPoint;
  env.CITY_DRIVE_QUERY=[env.CITY_DRIVE_QUERY,'bg=0'].filter(Boolean).join('&'); // (tests : pas de bridage à 30 i/s quand la fenêtre n'a pas le focus)
  if(gpu==='integrated')env.CITY_DRIVE_GPU='integrated';
  else if(primeNvidia())delete env.CITY_DRIVE_GPU; // prime-select nvidia: the whole display is on NVIDIA, offload vars break GPU init
  else {delete env.CITY_DRIVE_GPU;Object.assign(env,{__NV_PRIME_RENDER_OFFLOAD:'1',__GLX_VENDOR_LIBRARY_NAME:'nvidia',__EGL_VENDOR_LIBRARY_FILENAMES:'/usr/share/glvnd/egl_vendor.d/10_nvidia.json'})}
  const child=spawn(resolve('node_modules/.bin/electron'),['.',`--user-data-dir=${profile}`,`--remote-debugging-port=${port}`,'--remote-debugging-address=127.0.0.1','--enable-logging=stderr'],{cwd:resolve('.'),env,detached:true,stdio:['ignore','pipe','pipe']});
  let log='';child.stdout.on('data',b=>log+=b);child.stderr.on('data',b=>log+=b);
  let page,browser;const started=Date.now();
  const session={child,started,out,async close(){page?.close();browser?.close();try{process.kill(-child.pid,'SIGTERM')}catch{}await pause(700);try{process.kill(-child.pid,'SIGKILL')}catch{}await writeFile(join(out,'electron.log'),log);if(!keepProfile)await rm(profile,{recursive:true,force:true}).catch(()=>{})}};
  try {
    let pages;
    for(let i=0;i<120;i++){try{pages=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();if(pages.some(p=>p.type==='page'))break}catch{}await pause(200)}
    const target=pages?.find(p=>p.type==='page'&&p.url.startsWith('app://game/'));if(!target)throw Error('No game page');
    page=await CDP.connect(target.webSocketDebuggerUrl);const v=await(await fetch(`http://127.0.0.1:${port}/json/version`)).json();browser=await CDP.connect(v.webSocketDebuggerUrl);
    await page.call('Runtime.enable');await page.call('Log.enable');await page.call('Page.enable');
    let ready=false;
    while(Date.now()-started<180000){if(page.events.some(e=>e.method==='Inspector.targetCrashed'))throw Error('Renderer crashed');try{ready=await page.eval("!!window.game && document.getElementById('hint')?.textContent!=='Chargement de la ville…'",4000);if(ready)break}catch{}await pause(800)}
    if(!ready)throw Error('Game startup timeout');
    // missions coupées pendant les tests (elles interrompent les trajets) ; KEEP_MISSIONS=1 pour les garder
    if(!process.env.KEEP_MISSIONS)await page.eval('game.missions.disabled=true;0');
    Object.assign(session,{page,browser,loadMs:Date.now()-started,async screenshot(name){const r=await page.call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await writeFile(join(out,name),Buffer.from(r.data,'base64'))}});
    return session;
  }catch(e){await session.close();throw e}
}
