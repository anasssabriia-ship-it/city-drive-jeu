import * as THREE from 'three';
import {KEYS} from '../../src/input.js';
import {frameStatistics} from './performanceStats.mjs';
import {planDrivingRoute,routeTarget,angleDifference} from './drivingRoutes.mjs';

export function install(game) {
  if(window.drivingAudit)return window.drivingAudit.settings();
  const a={events:[],longTasks:[],route:null,driving:false,relocating:false,hold:true,carMs:0,uploads:new WeakMap()};
  const stamp=()=>performance.now();
  const record=(kind,details)=>a.events.push({kind,time:stamp(),...details});
  new PerformanceObserver(list=>{for(const e of list.getEntries())a.longTasks.push({start:e.startTime,duration:e.duration})}).observe({type:'longtask',buffered:true});
  game.setTime(13);game.weather.set('clear');game.weather.spellT=1e9;
  const gl=game.renderer.getContext(),ext=gl.getExtension('WEBGL_debug_renderer_info');
  const car=game.car,originalCar=car.update;
  const controls={ahead:0,steer:0,axis(negative,positive){return positive===KEYS.forward?this.ahead:positive===KEYS.left?this.steer:0},down(code){return code==='Space'&&a.hold}};
  car.update=function(dt,input,driving,world) {
    if(a.relocating)return;
    if(a.driving&&driving&&a.route) {
      const target=routeTarget(a.route,this.position.x,this.position.z,Math.max(8,Math.abs(this.speed)*.8));
      const desired=Math.atan2(target.point[0]-this.position.x,target.point[1]-this.position.z);
      const error=angleDifference(desired,this.yaw);
      let limit=Math.abs(error)>.25?6:(a.cruiseSpeed??13);
      // This diagnostic driver obeys the traffic ahead instead of driving
      // into its queue while trying to maintain the requested cruise speed.
      const fx=Math.sin(this.yaw),fz=Math.cos(this.yaw);
      for(const c of game.traffic?.cars??[]){
        if(Math.abs(c.pos.y-this.position.y)>2)continue;
        const dx=c.pos.x-this.position.x,dz=c.pos.z-this.position.z,along=dx*fx+dz*fz;
        if(along<=0||along>55||Math.abs(dx*fz-dz*fx)>this.halfWidth+c.halfWidth+.25)continue;
        const gap=along-this.halfLength-c.halfLength-3,leader=Math.max(0,c.speed*Math.cos(c.yaw-this.yaw));
        limit=Math.min(limit,Math.sqrt(leader*leader+7*Math.max(0,gap)));
      }
      controls.ahead=a.hold?0:Math.abs(this.speed)<limit-.4?1:Math.abs(this.speed)>limit+.7?-1:0;
      controls.steer=THREE.MathUtils.clamp(error*1.05-this.yawRate*.7,-1,1);
      if(a.route.length-target.progress<10){a.hold=true;controls.ahead=-1}
      input=controls;a.lastTarget=target;
    }
    const start=stamp();const result=originalCar.call(this,dt,input,driving,world);a.carMs=stamp()-start;return result;
  };
  const render=game.graphics.render.bind(game.graphics);
  game.graphics.render=function(...args){if(a.hideLandmarks)for(const l of game.city.landmarks)if(l.root)l.root.visible=false;game.renderer.info.autoReset=false;game.renderer.info.reset();const r=render(...args);a.draw={...game.renderer.info.render};return r};
  const city=game.city;
  for(const [name,kind] of [['fetchTile','tile'],['showLandmark','landmark']]) {
    const original=city[name];if(!original)continue;
    city[name]=function(info,...args){
      if(kind==='landmark'&&(info.root||info.loading))return original.call(this,info,...args);
      const start=stamp(),hits=this.memoryCache.stats.hits,id=kind==='tile'?info.file:info.def.url;
      const promise=original.call(this,info,...args),cached=this.memoryCache.stats.hits>hits;
      record(kind+'-start',{id,cached});
      return Promise.resolve(promise).then(value=>{record(kind+'-end',{id,cached,start,duration:stamp()-start});return value},error=>{record(kind+'-error',{id,start,error:String(error)});throw error});
    };
  }
  const upload=city.options.upload;
  city.options.upload=async root=>{
    const l=city.landmarks.find(l=>l.loadingRoot===root||l.root===root),id=l?.def.url??root.name;
    root.traverse(o=>{if(o.isMesh)for(const m of [].concat(o.material))for(const t of Object.values(m))if(t?.isTexture)a.uploads.set(t,id)});
    const start=stamp();await upload(root);record('upload-end',{id,start,duration:stamp()-start});
  };
  const initTexture=game.renderer.initTexture.bind(game.renderer);
  game.renderer.initTexture=function(texture){const start=stamp();const r=initTexture(texture);const ms=stamp()-start;if(ms>3)record('texture',{id:a.uploads.get(texture),start,duration:ms,width:texture.image?.width,height:texture.image?.height});return r};

  a.settings=()=>({url:location.href,gpu:ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):null,
    canvas:[gl.drawingBufferWidth,gl.drawingBufferHeight],quality:{ao:game.graphics.ao.enabled,shadows:game.renderer.shadowMap.enabled,upscale:game.graphics.upscale},
    landmarks:city.landmarks.length,conditions:'13h, dry weather, real car physics, automatic test inputs; normal traffic/pedestrians/police'});
  a.state=()=>({position:car.position.toArray(),speed:car.speed,mode:game.mode(),hp:car.hp,stars:game.police.stars,
    loadedTiles:city.loaded.size,landmarks:city.landmarks.filter(l=>l.root).length,
    pendingTiles:city.pending.size,landmarkLoading:!!city.landmarkLoading,loadingTile:!!city.loading,
    textures:game.renderer.info.memory.textures,geometries:game.renderer.info.memory.geometries,
    heap:performance.memory?{used:performance.memory.usedJSHeapSize,total:performance.memory.totalJSHeapSize}:null,
    cache:city.memoryCache.report(),collision:{...game.collisionBuild},preparation:{...game.prepStats}});
  a.plan=spot=>planDrivingRoute(game.traffic.edges,game.traffic.nodes,spot,a.routeLength??450);
  a.prepare=async(route)=>{
    const start=stamp();a.route=route;a.relocating=true;a.driving=false;a.hold=true;game.off={};
    car.repair();const [x,z]=route.points[0];car.position.set(x,30,z);game.player.position.copy(car.position);
    car.vel.set(0,0);car.speed=0;car.velY=0;car.yawRate=0;car.yaw=route.yaw;car.pitch=0;car.roll=0;car.pitchRate=0;car.rollRate=0;
    await city.loadAround(car.position,120);
    const ground=city.collider.groundHeight(x,20,z,0);if(!Number.isFinite(ground))throw Error('No drivable ground at route start');
    car.position.y=ground+.15;game.player.onGround=true;
    // (entrée animée, 2026-11-09 : on attend la fin du geste ; plusieurs places autour de la voiture si la porte est bloquée)
    for(const [ox,oz] of [[2.2,0],[-2.2,0],[0,2.2],[0,-2.2],[1.6,1.6],[-1.6,-1.6]]){
      if(game.mode()==='car')break;
      game.player.position.copy(car.position);game.player.position.x+=ox;game.player.position.z+=oz;
      game.enterCar();for(let i=0;i<120&&game.mode()!=='car'&&(i<10||game.vehicleEntry?.active);i++)await new Promise(r=>setTimeout(r,50));
    }
    if(game.mode()!=='car')throw Error('Could not enter car');
    game.followCam.initialized=false;game.followCam.yaw=route.yaw;game.followCam.pitch=.2;
    car.velY=0;for(const w of car.wheels)w.omega=0;
    car.gear=1;car.rpm=800;car.throttle=0;car.brake=0;car.steer=0;car.shiftTimer=0;
    for(const w of car.wheels){w.transient.set(0,0);w.slipRatio=0}
    a.relocating=false;a.driving=true;a.hold=true;
    record('relocation',{id:route.name,start,duration:stamp()-start});return {ms:stamp()-start,state:a.state()};
  };
  a.sample=async(name,duration=20000,{move=true,off={}}={})=>{
    game.off=off;a.hold=!move;a.driving=true;game.profile={};game.performance.reset();
    const start=stamp(),initial=a.state(),eventStart=a.events.length,rows=[],intervals=[];
    let last=null,previousTotal=0,previousRender=0;
    await new Promise(resolve=>{const tick=now=>{
      if(last!==null){const dt=now-last;intervals.push(dt);const p=game.profile;
        rows.push([now-start,dt,car.position.x,car.position.z,car.speed,a.draw?.calls??0,a.draw?.triangles??0,
          p.total-previousTotal,p.render-previousRender,a.carMs,a.lastTarget?.progress??0,a.lastTarget?.deviation??0,
          city.pending.size,Number(!!city.landmarkLoading)]);
      }
      last=now;previousTotal=game.profile.total??0;previousRender=game.profile.render??0;
      if(now-start<duration&&game.mode()==='car')requestAnimationFrame(tick);else resolve();
    };requestAnimationFrame(tick)});
    a.hold=true;const ended=stamp(),p=game.profile,sections=Object.fromEntries(Object.entries(p).filter(([k])=>k!=='frames').map(([k,v])=>[k,v/(p.frames||1)]));game.profile=null;
    const moving=rows.filter(r=>Math.abs(r[4])>3),distance=rows.slice(1).reduce((sum,r,i)=>sum+Math.hypot(r[2]-rows[i][2],r[3]-rows[i][3]),0);
    const result={name,start,end:ended,requestedMs:duration,...frameStatistics(intervals),initial,final:a.state(),sections,
      movingFraction:rows.length?moving.length/rows.length:0,distance,maxDeviation:Math.max(0,...rows.map(r=>r[11])),
      events:a.events.slice(eventStart),longTasks:a.longTasks.filter(t=>t.start>=start&&t.start<ended),rows,
      rowColumns:['timeMs','intervalMs','x','z','speedMps','drawCalls','triangles','callbackMs','renderCallbackMs','carPhysicsMs','routeProgressM','routeDeviationM','pendingTiles','landmarkLoading']};
    result.validDriving=move?result.distance>50&&result.movingFraction>.3&&result.final.mode==='car':true;
    return result;
  };
  a.inventory=()=>{
    const camera=game.graphics.renderPass.camera;camera.updateMatrixWorld();const frustum=new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse));
    const items=[];
    for(const l of city.landmarks){if(!l.root)continue;let meshes=0,triangles=0,visibleTriangles=0;
      l.root.traverseVisible(o=>{if(!o.isMesh)return;meshes++;const t=(o.geometry.index?.count??o.geometry.attributes.position.count)/3*(o.isInstancedMesh?o.count:1);triangles+=t;if(frustum.intersectsObject(o))visibleTriangles+=t});
      if(meshes)items.push({url:l.def.url,meshes,triangles,visibleTriangles,always:l.always});
    }
    return items.sort((a,b)=>b.visibleTriangles-a.visibleTriangles).slice(0,18);
  };
  a.stop=()=>{a.hold=true;a.driving=false;game.off={};game.profile=null};
  window.drivingAudit=a;return a.settings();
}
