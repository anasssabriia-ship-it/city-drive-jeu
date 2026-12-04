import {writeFile} from 'node:fs/promises';
import {farTrafficMaterial} from '../../src/trafficFinish.js';
const s={vertexShader:`attribute vec3 position;uniform mat4 projectionMatrix,modelViewMatrix;
#include <common>
void main(){
#include <begin_vertex>
gl_Position=projectionMatrix*modelViewMatrix*vec4(transformed,1.0);}`,
fragmentShader:`#include <common>
void main(){
#include <roughnessmap_fragment>
#include <metalnessmap_fragment>
gl_FragColor=vec4(roughnessFactor,metalnessFactor,0.0,1.0);}`};
farTrafficMaterial().onBeforeCompile(s);
s.vertexShader=s.vertexShader.replace('#include <common>','').replace('#include <begin_vertex>','vec3 transformed=position;');
s.fragmentShader=s.fragmentShader.replace('#include <common>','').replace('#include <roughnessmap_fragment>','float roughnessFactor=1.0;').replace('#include <metalnessmap_fragment>','float metalnessFactor=1.0;');
await writeFile('render-backups/graphics_deep_20261109/shader-check.json',JSON.stringify({traffic:{vertex:s.vertexShader,fragment:s.fragmentShader}}));
