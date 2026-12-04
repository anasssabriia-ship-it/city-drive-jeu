// User-requested vegetation replacement only along Megarama → Val d’Anfa.
// Centreline sampled from the current authored road plan, with a 110 m belt
// including the promenade and immediate gardens on both sides.
export const CORNICHE_PALM_URL = 'assets/plants/corniche_pack_tall.glb';
export const CORNICHE_PALM_HEIGHT = 19;
export const CORNICHE_LINE = [[-3287.018,942.916],[-3307.612,933.789],[-3328.303,922.121],[-3348.137,910.504],[-3368.196,897.945],[-3388.018,884.559],[-3408.065,871.634],[-3427.674,859.462],[-3447.874,846.855],[-3470.191,838.522],[-3493.086,833.634],[-3516.952,833.691],[-3539.727,837.824],[-3562.382,843.84],[-3584.998,849.846],[-3607.044,855.23],[-3629.128,860.517],[-3651.773,865.94],[-3674.612,872.032],[-3697.557,876.822],[-3720.364,881.901],[-3742.721,887.069],[-3765.27,892.169],[-3787.819,897.24],[-3810.697,902.553],[-3833.794,907.749],[-3856.162,912.992],[-3878.604,918.308],[-3901.776,922.705],[-3924.847,927.56],[-3947.936,932.392],[-3971.104,936.537],[-3994.249,936.53],[-4018.06,937.003],[-4041.165,941.079],[-4063.802,947.153],[-4084.923,957.149],[-4105.045,968.969],[-4122.415,981.866],[-4139.799,997.836],[-4154.579,1015.014],[-4166.969,1035.437],[-4178.186,1055.232],[-4186.332,1077.348],[-4193.319,1099.245],[-4197.909,1121.605],[-4199.5,1144.946],[-4199.411,1168.909],[-4195.923,1191.757],[-4189.317,1213.441],[-4179.642,1234.916],[-4169.423,1255.679],[-4160.44,1277.353],[-4149.523,1298.714],[-4139.145,1319.88],[-4130.57,1341.448],[-4119.166,1361.176],[-4108.376,1382.608],[-4095.791,1400.858],[-4076.164,1406.758],[-4075.602,1408.409]];
const radius = 110;
const xs=CORNICHE_LINE.map(p=>p[0]), zs=CORNICHE_LINE.map(p=>p[1]);
const bounds=[Math.min(...xs)-radius,Math.max(...xs)+radius,Math.min(...zs)-radius,Math.max(...zs)+radius];
export function inCornicheVegetationZone(x,z){
 if(x<bounds[0]||x>bounds[1]||z<bounds[2]||z>bounds[3])return false;
 for(let i=1;i<CORNICHE_LINE.length;i++){
  const a=CORNICHE_LINE[i-1],b=CORNICHE_LINE[i],dx=b[0]-a[0],dz=b[1]-a[1];
  const t=Math.max(0,Math.min(1,((x-a[0])*dx+(z-a[1])*dz)/(dx*dx+dz*dz||1)));
  if((x-a[0]-dx*t)**2+(z-a[1]-dz*t)**2<=radius*radius)return true;
 }
 return false;
}
const trees=new Set(['tree_0','tree_4','tree_5','tree_16']);
const palms=new Set(['tree_1','tree_2','tree_3','tree_6','tree_7','tree_8','tree_12','tree_13','tree_14','tree_15']);
// Resolved model kinds, after the original random selection. Outside plants
// retain the same random sequence, positions, models, size and yaw.
export function cornicheTreeKind(kind,x,z){
 if(!inCornicheVegetationZone(x,z))return kind;
 if(trees.has(kind))return null;
 if(palms.has(kind))return kind==='tree_7'?'tree_18':'tree_17';
 return kind;
}
export function cornicheScatteredKind(url,x,z){
 if(!inCornicheVegetationZone(x,z))return 'keep';
 if(/palm|canar/i.test(url))return 'palm';
 if(/urban_tree|ficus|norfolk|pine|tree/i.test(url))return 'remove';
 return 'keep';
}
