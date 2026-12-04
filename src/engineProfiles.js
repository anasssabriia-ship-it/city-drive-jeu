// (2026-11-11) Recorded loops from LaSonotheque.org (CC0, tools/sons_moteur/banques.py): 'diesel' (taxis),
// 'essence' (S600), 'sport' (the others); the Tesla stays synthesized. Before: short loops cut from videos.
// Recordings where available; model-specific synthesis otherwise. The two
// Dacia profiles share a Logan recording, with a quieter, lower Lodgy mix.
const profile=(id,name,cylinders,idle,redline,cutoff,volume,extra={})=>Object.freeze({id,name,cylinders,idle,redline,cutoff,volume,turbo:0,electric:false,sample:null,...extra});
export const ENGINE_PROFILES=Object.freeze([
 profile(0,'Mercedes CLS 55 AMG',8,800,6200,950,1,{turbo:.12,sample:'sport'}),
 profile(1,'BMW M8',8,800,7200,1050,.90,{turbo:.25,sample:'sport'}),
 profile(2,'Lamborghini Aventador',12,950,8500,1800,1.05,{sample:'sport'}),
 profile(3,'Dacia Logan',4,850,4500,820,.78,{turbo:.12,sample:'diesel'}),
 profile(4,'Dacia Lodgy',4,850,4500,660,.70,{turbo:.14,sample:'diesel'}),
 profile(5,'Mercedes S600 W140',12,650,6000,570,.63,{sample:'essence'}),
 profile(6,'Tesla Model S',0,0,16000,1800,.42,{electric:true}),
 profile(7,'Ferrari FF',12,900,8000,2050,1.02,{sample:'sport'}),
 profile(8,'Lamborghini Gallardo',10,950,8000,1600,.98,{sample:'sport'}),
]);
export const engineProfile=value=>typeof value==='object'&&value?.id!==undefined?ENGINE_PROFILES[value.id]??ENGINE_PROFILES[0]:ENGINE_PROFILES[value]??ENGINE_PROFILES[0];
export function soundProfileForUrl(url=''){
 const name=String(url).toLowerCase();
 const id=/bmw_m8/.test(name)?1:/aventador/.test(name)?2:/petit_taxi|logan/.test(name)?3:
  /grand_taxi|lodgy/.test(name)?4:/s600/.test(name)?5:/tesla/.test(name)?6:/ferrari_ff/.test(name)?7:/gallardo/.test(name)?8:0;
 return ENGINE_PROFILES[id];
}
export function soundRpm(profile,rpm){
 const p=engineProfile(profile);return p.id===0?rpm:p.idle+Math.max(0,Math.min(1,(rpm-800)/5400))*(p.redline-p.idle);
}
