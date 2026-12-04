import {mkdir,writeFile,readFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {spawn} from 'node:child_process';
import {launchGame,pause} from './diagnostics/gameSession.mjs';

const label=process.argv[2]??'survey';
const out=resolve('render-backups/diagnostic_zones_20261101',label);await mkdir(out,{recursive:true});
const spots=[
 {name:'mosquee_boulevard',x:-30,z:-90,yaw:-2.91},
 {name:'marina',x:850,z:-400,yaw:1.3},
 {name:'twin_zerktouni',x:180,z:2050,yaw:1.0},
 {name:'el_hank_cabestan',x:-1900,z:-250,yaw:-1.3},
 {name:'anfa_place',x:-2850,z:710,yaw:-1.5},
 {name:'megarama_ain_diab',x:-3350,z:850,yaw:-1.5},
 {name:'hotels_val_anfa',x:-4070,z:1350,yaw:2.9},
 {name:'villas_anfa',x:-2950,z:1600,yaw:1.2},
];
const selected=process.env.AUDIT_SPOT?[JSON.parse(process.env.AUDIT_SPOT)]:process.env.AUDIT_ZONES?spots.filter(s=>process.env.AUDIT_ZONES.split(',').includes(s.name)):spots;
const report={started:new Date().toISOString(),label,zones:[],errors:[],systemBefore:await readFile('/proc/meminfo','utf8')};
let session,sampler;
const save=()=>writeFile(join(out,'report.json'),JSON.stringify(report,null,2)+'\n');
try {
  const initialSpot=selected[0];
  session=await launchGame(out,{spawnPoint:`${initialSpot.x},${initialSpot.z}`});const {page}=session;report.loadMs=session.loadMs;
  sampler=spawn('python3',['tools/diagnostics/sample_system.py',String(session.child.pid),join(out,'system.jsonl')],{stdio:'ignore'});
  report.settings=await page.eval("import('app://game/tools/diagnostics/drivingPage.mjs').then(m=>m.install(game))");
  report.settings.testDriver={cruiseMps:Number(process.env.AUDIT_SPEED_MPS??13),routeMeters:Number(process.env.AUDIT_ROUTE_METERS??450)};
  await page.eval(`drivingAudit.cruiseSpeed=${report.settings.testDriver.cruiseMps};drivingAudit.routeLength=${report.settings.testDriver.routeMeters}`);
  await page.call('Input.dispatchKeyEvent',{type:'keyDown',key:'Shift',code:'ShiftLeft',windowsVirtualKeyCode:16});
  await page.call('Input.dispatchKeyEvent',{type:'keyUp',key:'Shift',code:'ShiftLeft',windowsVirtualKeyCode:16});
  await pause(2500);console.log('READY '+JSON.stringify(report.settings));await save();
  for(const spot of selected) {
    const zone={...spot,phases:[]};report.zones.push(zone);await save();
    try {
      zone.route=await page.eval(`drivingAudit.plan(${JSON.stringify(spot)})`);console.log('ROUTE '+JSON.stringify({name:spot.name,length:zone.route.length,seedDistance:zone.route.seedDistance}));
      for(const pass of (process.env.AUDIT_PASSES??'first,return').split(',')) {
        zone.relocation=await page.eval(`drivingAudit.prepare(${JSON.stringify(zone.route)})`,90000);
        const result=await page.eval(`drivingAudit.sample(${JSON.stringify(spot.name+'_'+pass)},${Number(process.env.AUDIT_DURATION??20000)})`,65000);
        const {rows,...summary}=result;zone.phases.push(summary);
        await writeFile(join(out,spot.name+'_'+pass+'.json'),JSON.stringify(result)+'\n');await save();
        console.log('PHASE '+JSON.stringify({zone:spot.name,pass,fps:result.fps,p95:result.p95Ms,worst:result.worstMs,distance:result.distance,valid:result.validDriving}));
        await session.screenshot(spot.name+'_'+pass+'.png');
      }
      zone.inventory=await page.eval('drivingAudit.inventory()');await save();
    }catch(e){zone.error=String(e);report.errors.push({zone:spot.name,error:String(e)});await save();console.log('ZONE_ERROR '+JSON.stringify(report.errors.at(-1)));if(String(e).includes('Timeout')||page.events.some(e=>e.method==='Inspector.targetCrashed'))break}
  }
  await page.eval('drivingAudit.stop()').catch(()=>{});
  if(!page.events.some(e=>e.method==='Inspector.targetCrashed')) {
    report.catalog=await page.eval('game.city.landmarks.map(l=>({url:l.def.url,far:l.def.far,always:!!l.always,bounds:l.bounds}))');
    report.memory=await page.eval("import('app://game/tools/diagnostics/memorySnapshot.mjs').then(m=>m.memorySnapshot(game))");
  }
  report.runtimeErrors=page.events.filter(e=>e.method==='Runtime.exceptionThrown'||e.method==='Inspector.targetCrashed');
}catch(e){report.errors.push({fatal:String(e)});process.exitCode=1;console.log('FATAL '+String(e))}
finally{report.ended=new Date().toISOString();report.systemAfter=await readFile('/proc/meminfo','utf8');await save();await session?.close();sampler?.kill()}
