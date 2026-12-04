// Long drive mosque -> Ain Diab corniche -> hotel Val d'Anfa with normal traffic and pedestrians.
// Logs every frame (sections from game.profile) and what loaded around frames > 50 ms.
// node tools/diagnostics/drive_route.mjs <label>   (env ROUTE_SPEED m/s, ROUTE_OFF=crowd,traffic to disable)
import {mkdir,writeFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {spawn} from 'node:child_process';
import {launchGame,pause} from './gameSession.mjs';

const label=process.argv[2]??'route';
const out=resolve('render-backups/trajet_valanfa_20261102',label);await mkdir(out,{recursive:true});
const report={label,started:new Date().toISOString(),off:process.env.ROUTE_OFF??''};
const save=()=>writeFile(join(out,'report.json'),JSON.stringify(report,null,1)+'\n');
let session,sampler;
try {
  session=await launchGame(out,{spawnPoint:'-30.5,-90'});const {page}=session;report.loadMs=session.loadMs;console.log('LOADED',session.loadMs);
  sampler=spawn('python3',['tools/diagnostics/sample_system.py',String(session.child.pid),join(out,'system.jsonl')],{stdio:'ignore'});
  if(process.env.ROUTE_STYLE)report.style=await page.eval(`(()=>{const g=game.graphics;g.setStyle('${process.env.ROUTE_STYLE}');g.setQuality(g.high);${process.env.ROUTE_JS??''};return g.style})()`);
  report.settings=await page.eval("import('app://game/tools/diagnostics/drivingPage.mjs').then(m=>m.install(game))");
  await page.eval(`drivingAudit.cruiseSpeed=${Number(process.env.ROUTE_SPEED??14)}`);
  // Route: Dijkstra on traffic graph, major roads preferred, via the Ain Diab corniche.
  report.route=await page.eval(`(()=>{
    const T=game.traffic,N=T.nodes,E=T.edges;
    const hotel=game.city.landmarks.find(l=>/hotel_val_anfa/.test(l.def.url));
    const hb=hotel?.bounds,hx=hb?(hb.min.x+hb.max.x)/2:-4070,hz=hb?(hb.min.z+hb.max.z)/2:1350;
    const near=(x,z)=>{let b=-1,d=1e18;N.forEach((n,i)=>{if(!n.edges.some(e=>e.width>=8))return;const q=(n.x-x)**2+(n.z-z)**2;if(q<d){d=q;b=i}});return b};
    const path=(s,t,free=false)=>{const dist=new Map([[s,0]]),prev=new Map(),done=new Set();const q=[[0,s]];
      while(q.length){q.sort((a,b)=>a[0]-b[0]);const [d,u]=q.shift();if(done.has(u))continue;done.add(u);if(u===t)break;
        for(const e of N[u].edges){if(e.width<6)continue;const dir=e.a===u?1:-1;if(!free&&e.oneway&&e.oneway!==dir)continue;const v=dir===1?e.b:e.a;
          const nd=d+e.length*(e.major?1:2.5);if(nd<(dist.get(v)??1e18)){dist.set(v,nd);prev.set(v,[u,e,dir]);q.push([nd,v])}}}
      const legs=[];let v=t;while(v!==s){const p=prev.get(v);if(!p)return null;legs.unshift(p);v=p[0]}return legs};
    const wp=[[-30.5,-90],[-1900,-250],[-3350,850],[-3900,1250],[hx,hz]].map(([x,z])=>near(x,z));
    let legs=[];for(let i=0;i<wp.length-1;i++){const l=path(wp[i],wp[i+1])??path(wp[i],wp[i+1],true);/* corniche à sens unique (2026-11-03) : le pilote sur rail l ignore */if(!l)throw Error('no path '+i);legs.push(...l)}
    const pts=[];for(const [u,e,dir] of legs){const p=[];for(let i=0;i<e.pts.length;i+=2)p.push([e.pts[i],e.pts[i+1]]);if(dir<0)p.reverse();for(const q of p)if(!pts.length||Math.hypot(q[0]-pts.at(-1)[0],q[1]-pts.at(-1)[1])>.5)pts.push(q)}
    const lane=2.2,lp=pts.map((p,i)=>{const a=pts[Math.max(0,i-1)],b=pts[Math.min(pts.length-1,i+1)];const dx=b[0]-a[0],dz=b[1]-a[1],L=Math.hypot(dx,dz)||1;return [p[0]-dz/L*lane,p[1]+dx/L*lane]});
    const cum=[0];for(let i=1;i<lp.length;i++)cum.push(cum.at(-1)+Math.hypot(lp[i][0]-lp[i-1][0],lp[i][1]-lp[i-1][1]));
    return {name:'mosquee_valanfa',points:lp,cum,length:cum.at(-1),hotel:[hx,hz],hotelUrl:hotel?.def.url,yaw:Math.atan2(lp[1][0]-lp[0][0],lp[1][1]-lp[0][1])};
  })()`,60000);
  console.log('ROUTE length',Math.round(report.route.length),'hotel',report.route.hotelUrl,report.route.hotel);await save();
  await page.eval(`import('three').then(T=>{const a=drivingAudit;a.compiles=[];const P=T.Material.prototype,orig=P.onBeforeCompile;
    P.onBeforeCompile=function(params,r){a.compiles.push({t:performance.now(),type:this.type,name:this.name,inst:params.instancing,skin:params.skinning,vc:params.vertexColors,shadowMap:params.shadowMapEnabled,alphaTest:params.alphaTest,map:params.map,custom:!!params.customProgramCacheKey&&params.customProgramCacheKey!=='',stack:new Error().stack.split('\\n').slice(2,9).map(x=>x.trim().replace(/^at /,'').replace(/app:\\/\\/game\\//,'')).join(' < ')});return orig.call(this,params,r)};return true})`);
  // per-frame section deltas + crowd/traffic counts
  await page.eval(`(()=>{const a=drivingAudit;a.frames=[];let prev={};const keys=['tiles','player+car','crowd','trams','traffic','daynight','gameplay','minimap','render','total'];
    const loop=()=>{const p=game.profile;if(p&&a.driving&&!a.hold){const row={t:performance.now()};for(const k of keys){row[k]=+((p[k]??0)-(prev[k]??0)).toFixed(2)}prev={...p};
      row.x=+game.car.position.x.toFixed(1);row.z=+game.car.position.z.toFixed(1);row.v=+game.car.speed.toFixed(1);row.calls=a.draw?.calls;row.tris=a.draw?.triangles;
      row.peds=game.crowd?.people?.length??game.crowd?.agents?.length;row.cars=game.traffic?.cars?.length;row.prog=game.renderer.info.programs?.length;if(row.prog>(a.lastProg??row.prog)){row.newProg=game.renderer.info.programs.slice(a.lastProg).map(p=>{const k=p.cacheKey||'';return p.name+(k.includes('isInstancedMesh')||/instancing[^,]*,true/i.test(k)?'+inst':'')+'|'+k.length+'|'+k.slice(0,60)})}a.lastProg=row.prog;row.tex=game.renderer.info.memory.textures;row.geo=game.renderer.info.memory.geometries;a.frames.push(row)}else prev=p?{...p}:{};requestAnimationFrame(loop)};requestAnimationFrame(loop)})()`);
  await page.eval(`drivingAudit.prepare(drivingAudit.route=${JSON.stringify(report.route)})`.replace('drivingAudit.prepare(drivingAudit.route=','drivingAudit.prepare('),120000);
  // Kinematic drive along the route (traffic can't block the test car); same streaming/crowd/traffic load.
  await page.eval(`(()=>{const a=drivingAudit,car=game.car,r=a.route,v=${Number(process.env.ROUTE_SPEED??14)};let s=0;const orig=car.update;
    car.update=function(dt,input,driving,world){if(!a.driving||a.hold||a.relocating)return orig.call(this,dt,input,driving,world);
      s=Math.min(r.length,s+v*dt);let i=0;while(i<r.cum.length-2&&r.cum[i+1]<s)i++;const t=(s-r.cum[i])/((r.cum[i+1]-r.cum[i])||1),A=r.points[i],B=r.points[i+1];
      const x=A[0]+(B[0]-A[0])*t,z=A[1]+(B[1]-A[1])*t,g=game.city.collider.groundHeight(x,this.position.y+3,z,0);
      const yaw=Math.atan2(B[0]-A[0],B[1]-A[1]);this.vel.set(Math.sin(yaw)*v,Math.cos(yaw)*v);this.position.set(x,Number.isFinite(g)?g+.15:this.position.y,z);this.yaw=yaw;this.speed=s<r.length?v:0;this.velY=0;this.yawRate=0;
      a.lastTarget={progress:s,deviation:0};if(s>=r.length)a.hold=true;this.updateVisuals(dt)};})()`);
  await pause(3000);
  const est=report.route.length/Number(process.env.ROUTE_SPEED??14)*1000*1.6+30000;
  const off=Object.fromEntries((process.env.ROUTE_OFF??'').split(',').filter(Boolean).map(k=>[k,true]));
  const prof=process.env.ROUTE_PROFILE;if(prof){await page.call('Profiler.enable');await page.call('Profiler.setSamplingInterval',{interval:500});await page.call('Profiler.start')}
  const shotT0=Date.now();
  const sampling=page.eval(`drivingAudit.sample('route',${Math.round(est)},{off:${JSON.stringify(off)}})`,est+60000);
  // ROUTE_SHOTS="40,90,150" : à ces secondes, capture sans flou de mouvement puis avec (test du flou en voiture)
  for(const t of (process.env.ROUTE_SHOTS??'').split(',').filter(Boolean).map(Number)){
    await pause(Math.max(0,t*1000-(Date.now()-shotT0)));
    for(const [n,mb] of [['sans',0],['avec',Number(process.env.ROUTE_BLUR??0.6)]]){
      await page.eval(`game.graphics.applyLook({motionBlur:${mb}});0`);await pause(250);
      const r=await page.call('Page.captureScreenshot',{format:'png'});await writeFile(join(out,`flou_${t}s_${n}.png`),Buffer.from(r.data,'base64'));
    }
  }
  const result=await sampling;
  if(prof){const {profile}=await page.call('Profiler.stop',{},120000);await writeFile(join(out,'cpu.cpuprofile'),JSON.stringify(profile));report.perfOrigin=await page.eval('performance.timeOrigin')}
  const frames=await page.eval('drivingAudit.frames');await writeFile(join(out,'compiles.json'),JSON.stringify(await page.eval('drivingAudit.compiles')));
  const {rows,...summary}=result;report.summary=summary;
  await writeFile(join(out,'frames.json'),JSON.stringify(frames));await writeFile(join(out,'rows.json'),JSON.stringify(rows));
  await session.screenshot('fin.png');
  console.log('DONE fps',result.fps,'p95',result.p95Ms,'worst',result.worstMs,'dist',Math.round(result.distance),'progress',rows.at(-1)?.[10]);
  report.runtimeErrors=page.events.filter(e=>e.method==='Runtime.exceptionThrown'||e.method==='Inspector.targetCrashed').slice(0,20);
}catch(e){report.fatal=String(e);console.log('FATAL',String(e));process.exitCode=1}
finally{report.ended=new Date().toISOString();await save();await session?.close();sampler?.kill()}
