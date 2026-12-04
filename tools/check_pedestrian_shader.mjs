import { writeFile } from 'node:fs/promises';
import { pedestrianMaterial } from '../src/crowdAppearance.js';
const shader={vertexShader:`attribute vec3 position;attribute vec2 uv;varying vec2 vMapUv;
void main(){vMapUv=uv;gl_Position=vec4(position,1.0);}`,
fragmentShader:`#define USE_MAP
uniform sampler2D map;varying vec2 vMapUv;
void main(){vec4 diffuseColor=vec4(.6,.3,.15,1.0);
#include <map_fragment>
gl_FragColor=diffuseColor;}`};
pedestrianMaterial('head').onBeforeCompile(shader);
await writeFile('render-backups/gameplay_20261029/pedestrian-shader.json',JSON.stringify(shader));
