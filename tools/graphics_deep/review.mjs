import * as THREE from 'three';
import {writeFile} from 'node:fs/promises';
import {retexture} from '../../src/retexture.js';
import {buildFacadeRelief} from '../../src/facadeRelief.js';
import {PHOTO_FACADE_LAYOUTS} from '../../src/photoFacadeLayouts.js';
THREE.TextureLoader.prototype.load=url=>{const t=new THREE.Texture();t.name=url;return t;};
const report={scope:'Actual photograph and runtime surround geometry on standalone sample walls; simplified Blender material, no full-game/postprocessing.',samples:[]};
function serialize(mesh,matrix){const g=mesh.geometry,p=g.attributes.position,uv=g.attributes.uv;return {vertices:Array.from({length:p.count},(_,i)=>new THREE.Vector3().fromBufferAttribute(p,i).applyMatrix4(matrix).toArray()),uv:Array.from({length:uv.count},(_,i)=>[uv.getX(i),uv.getY(i)]),indices:Array.from(g.index?.array??Array.from({length:p.count},(_,i)=>i)),shadow:mesh.castShadow};}
for(const file of ['g_vitrines.jpg','g_volets_bleus.jpg','mixte_rose.jpg','cafe_beige.jpg']){
 const layout=PHOTO_FACADE_LAYOUTS[file],[w,h]=layout.size;
 const wall=new THREE.Mesh(new THREE.PlaneGeometry(w,h).translate(w/2,h/2,0),new THREE.MeshStandardMaterial());wall.name='buildings_photo';wall.updateMatrixWorld(true);
 retexture(wall,[{match:/buildings_photo/,texture:'assets/textures/v3/'+file,size:layout.size,photoRelief:layout,pbr:{normal:0}}]);wall.castShadow=true;
 const parent=new THREE.Group();await buildFacadeRelief(parent,[wall]);
 const objects=[serialize(wall,wall.matrixWorld)];
 for(const inst of parent.children){if(!inst.isInstancedMesh){objects.push(serialize(inst,inst.matrixWorld));continue;}for(let i=0;i<inst.count;i++){const m=new THREE.Matrix4();inst.getMatrixAt(i,m);objects.push(serialize(inst,m));}}
 report.samples.push({file,width:w,height:h,budget:parent.userData.facadeRelief,objects});
}
await writeFile('render-backups/graphics_deep_20261109/photo-review.json',JSON.stringify(report));console.log(report.samples.map(s=>({file:s.file,...s.budget})));
