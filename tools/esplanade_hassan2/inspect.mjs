import { readFile,writeFile } from 'node:fs/promises';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const output={bounds:[-260,500,-650,420],meshes:[]};
for(const file of ['tile_-1_0.glb','tile_0_0.glb','tile_-1_-1.glb','tile_0_-1.glb']) {
  const loader=new GLTFLoader().register(()=>({name:'cpu-images',loadTexture:()=>Promise.resolve(new THREE.Texture())}));
  const bytes=await readFile('assets/casablanca_tiles/'+file);
  const gltf=await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
  gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse(mesh=>{
    if(!mesh.isMesh)return;
    const g=mesh.geometry,p=g.attributes.position,idx=g.index;
    const groups=g.groups.length?g.groups:[{start:0,count:idx?.count??p.count,materialIndex:0}];
    const mats=[].concat(mesh.material);
    const v=[new THREE.Vector3(),new THREE.Vector3(),new THREE.Vector3()];
    for(const group of groups) {
      const name=mesh.name+' '+(mats[group.materialIndex]?.name??'');
      const triangles=[];
      for(let i=group.start;i<group.start+group.count;i+=3) {
        for(let k=0;k<3;k++)v[k].fromBufferAttribute(p,idx?idx.getX(i+k):i+k).applyMatrix4(mesh.matrixWorld);
        const x=(v[0].x+v[1].x+v[2].x)/3,z=(v[0].z+v[1].z+v[2].z)/3;
        if(x < -300||x>550||z < -700||z>450)continue;
        triangles.push(...v.flatMap(q=>q.toArray()));
      }
      if(triangles.length)output.meshes.push({file,name,triangles});
    }
  });
}
await writeFile('render-backups/esplanade_hassan2_20261030/ground.json',JSON.stringify(output));
console.log(output.meshes.map(m=>[m.name,m.triangles.length/9]));
