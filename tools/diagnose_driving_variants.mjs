import {mkdir,writeFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {spawn} from 'node:child_process';
import {gzipSync} from 'node:zlib';
import {launchGame,pause} from './diagnostics/gameSession.mjs';

const label=process.argv[2]??'variants',out=resolve('render-backups/diagnostic_zones_20261101',label);
await mkdir(out,{recursive:true});
const spot=JSON.parse(process.env.AUDIT_SPOT??'{"name":"mosquee_boulevard","x":-30,"z":-90,"yaw":-2.91}');
const configs=[
 {name:'baseline_A'}, {name:'no_shadows',off:{shadows:true}}, {name:'baseline_B'},
 {name:'no_ao',ao:false}, {name:'baseline_C'}, {name:'fsr_077',scale:.77}, {name:'baseline_D'},
 {name:'no_hud',hud:false}, {name:'baseline_E'},
 {name:'no_simulation_or_minimap',off:{crowd:true,traffic:true,trams:true,minimap:true}},
 {name:'baseline_F'}, {name:'no_landmarks',landmarks:false}, {name:'baseline_G'},
];
const report={started:new Date().toISOString(),spot,conditions:'Stationary in the car, same camera and warmed area; one option changed between interleaved baselines. Diagnostic overrides exist only in this process.',phases:[]};
const save=()=>writeFile(join(out,'report.json'),JSON.stringify(report,null,2)+'\n');
let session,sampler;
try {
 session=await launchGame(out,{spawnPoint:`${spot.x},${spot.z}`,gpu:process.env.AUDIT_GPU??'nvidia'});const {page,browser}=session;
 sampler=spawn('python3',['tools/diagnostics/sample_system.py',String(session.child.pid),join(out,'system.jsonl')],{stdio:'ignore'});
 report.settings=await page.eval("import('app://game/tools/diagnostics/drivingPage.mjs').then(m=>m.install(game))");
 report.gpuInfo=await browser.call('SystemInfo.getInfo');
 report.catalog=await page.eval('game.city.landmarks.map(l=>({url:l.def.url,far:l.def.far,always:!!l.always,bounds:l.bounds}))');
 await page.call('Input.dispatchKeyEvent',{type:'keyDown',key:'Shift',code:'ShiftLeft',windowsVirtualKeyCode:16});
 await page.call('Input.dispatchKeyEvent',{type:'keyUp',key:'Shift',code:'ShiftLeft',windowsVirtualKeyCode:16});
 const route=await page.eval(`drivingAudit.plan(${JSON.stringify(spot)})`);report.route=route;
 await page.eval(`drivingAudit.prepare(${JSON.stringify(route)})`,90000);
 await pause(10000);
 report.audio=await page.eval('({state:game.audio.ctx?.state,muted:game.audio.muted})');
 report.inventory=await page.eval('drivingAudit.inventory()');
 await page.eval(`window.auditVisibility=game.city.landmarks.filter(l=>l.root).map(l=>[l.root,l.root.visible]);window.auditHUD=[...document.body.children].filter(e=>e.tagName!=='CANVAS'&&e.tagName!=='SCRIPT').map(e=>[e,e.style.display]);`);
 const selected=process.env.AUDIT_CONFIGS?configs.filter(c=>process.env.AUDIT_CONFIGS.split(',').includes(c.name)):configs;
 for(const config of selected) {
   await page.eval(`game.graphics.setAA({upscale:${config.scale??1},ao:${config.ao??true}});auditHUD.forEach(([e,d])=>e.style.display=${config.hud===false?'"none"':'d'});auditVisibility.forEach(([r,v])=>r.visible=v);drivingAudit.hideLandmarks=${config.landmarks===false};`);
   const off={...config.off};
   await page.eval(`game.off=${JSON.stringify(off)}`);await pause(1800);
   const result=await page.eval(`drivingAudit.sample(${JSON.stringify(config.name)},${Number(process.env.AUDIT_DURATION??12000)},${JSON.stringify({move:false,off})})`,65000);
   const {rows,...summary}=result;report.phases.push({...summary,config});
   await writeFile(join(out,config.name+'.json'),JSON.stringify(result)+'\n');await save();
   console.log('VARIANT '+JSON.stringify({name:config.name,fps:result.fps,p95:result.p95Ms,worst:result.worstMs,render:result.sections.render}));
   if(config.name==='baseline_A')await session.screenshot('baseline.png');
 }
 if(process.env.AUDIT_TRACE==='1') {
   await page.eval('game.graphics.setAA({upscale:1,ao:true});auditHUD.forEach(([e,d])=>e.style.display=d);auditVisibility.forEach(([r,v])=>r.visible=v);drivingAudit.hideLandmarks=false;game.off={}');
   await pause(2000);
   await browser.call('Tracing.start',{categories:'devtools.timeline,v8,gpu,cc,blink,disabled-by-default-gpu.service',transferMode:'ReturnAsStream'});
   report.traceSample=await page.eval('drivingAudit.sample("native_trace",18000,{move:false})',65000);
   await browser.call('Tracing.end');
   let complete;for(let i=0;i<200;i++){complete=browser.events.find(e=>e.method==='Tracing.tracingComplete');if(complete)break;await pause(100)}
   if(!complete)throw Error('No trace completion');
   const chunks=[];for(;;){const r=await browser.call('IO.read',{handle:complete.params.stream,size:1024*1024});chunks.push(Buffer.from(r.data,r.base64Encoded?'base64':'utf8'));if(r.eof)break}
   await browser.call('IO.close',{handle:complete.params.stream});
   await writeFile(join(out,'trace.json.gz'),gzipSync(Buffer.concat(chunks)));
 }
 await page.eval('drivingAudit.stop()');
 report.runtimeErrors=page.events.filter(e=>e.method==='Runtime.exceptionThrown'||e.method==='Inspector.targetCrashed');
}catch(e){report.error=String(e);process.exitCode=1;console.log('ERROR '+String(e))}
finally{report.ended=new Date().toISOString();await save();await session?.close();sampler?.kill()}
