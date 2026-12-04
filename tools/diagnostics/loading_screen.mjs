import {launchGame,CDP,pause} from './gameSession.mjs';
import {mkdir,writeFile} from 'node:fs/promises';
const out='comparaisons/chargement_casastreets_20261111',port=9267;
await mkdir(out,{recursive:true});
const starting=launchGame(out,{port});starting.catch(()=>{});
let early,session;
try{
 for(let i=0;i<100;i++){
  try{
   const pages=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();
   const target=pages.find(p=>p.type==='page'&&p.url.startsWith('app://game/'));
   if(target){early=await CDP.connect(target.webSocketDebuggerUrl);break;}
  }catch{}
  await pause(200);
 }
 if(!early)throw Error('No loading-screen page');
 let before;
 for(let i=0;i<100;i++){
  before=await early.eval(`(()=>{const e=document.getElementById('loading-screen'),im=e?.querySelector('img');return {visible:!!e&&!e.hidden,imageReady:!!im?.complete&&im.naturalWidth>0,width:im?.naturalWidth,height:im?.naturalHeight,text:e?.innerText};})()`);
  if(before.visible&&before.imageReady)break;await pause(150);
 }
 if(!before.visible||!before.imageReady)throw Error('Loading poster did not appear');
 const shot=await early.call('Page.captureScreenshot',{format:'png'});await writeFile(out+'/chargement.png',Buffer.from(shot.data,'base64'));early.close();early=null;
 session=await starting;
 let after;
 for(let i=0;i<100;i++){
  after=await session.page.eval(`({hidden:document.getElementById('loading-screen').hidden,game:!!window.game,hint:document.getElementById('hint').textContent})`);
  if(after.hidden)break;await pause(200);
 }
 const report={before,after,loadMs:session.loadMs,errors:session.page.events.filter(e=>e.method==='Runtime.exceptionThrown').map(e=>e.params)};
 await writeFile(out+'/report.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));
 if(!after.hidden||!after.game||report.errors.length)throw Error('Loading screen did not finish cleanly');
}finally{
 early?.close();session??=await starting.catch(()=>null);await session?.close();
}
