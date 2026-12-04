import * as THREE from 'three';
import {writeFile} from 'node:fs/promises';
import {naturalMaterial} from '../../src/naturalMaterials.js';
const m=naturalMaterial(new THREE.MeshStandardMaterial({name:'leaf',color:'#365d28'}));
const s={fragmentShader:THREE.ShaderLib.standard.fragmentShader};m.onBeforeCompile(s,{});
const a=s.fragmentShader.indexOf('void RE_Direct_Physical('),b=s.fragmentShader.indexOf('void RE_IndirectDiffuse_Physical(',a),body=s.fragmentShader.slice(a,b);
const fragment=`#define saturate(x) clamp(x,0.0,1.0)
struct IncidentLight {vec3 direction;vec3 color;};
struct PhysicalMaterial {vec3 diffuseColor;};
struct ReflectedLight {vec3 directDiffuse;vec3 directSpecular;};
vec3 BRDF_Lambert(vec3 color){return color/3.14159265;}
vec3 BRDF_GGX(vec3 l,vec3 v,vec3 n,PhysicalMaterial m){return vec3(.04);}
${body}
void main(){IncidentLight l; l.direction=normalize(vec3(.8,.1,0));l.color=vec3(1.0);PhysicalMaterial m;m.diffuseColor=vec3(.1,.3,.08);ReflectedLight r;r.directDiffuse=vec3(0);r.directSpecular=vec3(0);
RE_Direct_Physical(l,vec3(0),vec3(0,1,0),vec3(0,0,1),vec3(0,1,0),m,r);gl_FragColor=vec4(r.directDiffuse+r.directSpecular,1.0);}`;
await writeFile('render-backups/scene_quality_20261109/shader-check.json',JSON.stringify({foliage:{vertex:'attribute vec3 position;void main(){gl_Position=vec4(position,1.0);}',fragment}}));
