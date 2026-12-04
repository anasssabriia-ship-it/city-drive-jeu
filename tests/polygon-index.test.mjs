import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import * as THREE from 'three';
import {PolygonIndex} from '../src/polygonIndex.js';
import {insidePolygon} from '../src/retexture.js';
import {cpuModule} from './helpers/cpu-modules.mjs';

test('spatial queries match exact even/odd tests for boundaries, concave shapes, negative cells and large polygons',()=>{
  const polygons=[[[0,0],[128,0],[128,128],[0,128]],
    [[-100,-100],[-10,-100],[-10,-70],[-50,-70],[-50,-10],[-100,-10]],
    [[800,-250],[950,-120],[760,50]],
    [[-2000,-2000],[2500,-2000],[2500,2500],[-2000,2500]],
    [[0,0],[120,120],[120,0],[0,120]],[],[[1,1]]];
  const index=new PolygonIndex(polygons,64,32);assert.equal(index.stats.large,1);
  let state=42;const random=()=>((state=Math.imul(state,1664525)+1013904223|0)>>>0)/4294967296;
  const points=polygons.flat().concat([[64,64],[-64,-64],[0,128],[128,64],[2500,0],[-2000,0],[1e6,-1e6]]);
  for(let i=0;i<15000;i++)points.push([random()*8000-4000,random()*8000-4000]);
  for(const [x,z] of points)assert.equal(index.contains(x,z),polygons.some(p=>insidePolygon(p,x,z)),`${x},${z}`);
  assert.equal(new PolygonIndex().contains(1,2),false);
});

test('traffic load preserves the exact closed-road decisions, points and cumulative lengths',async()=>{
  const {Traffic}=await cpuModule('src/traffic.js',{imports:{'./props.js':'export const trafficLightState=()=>0;','./carGltf.js':'export const loadCarModel=()=>{throw Error("No model expected")};'}});
  const nodes=[[-2000,0],[2000,0],[0,4000],[0,-4000]];
  const edges=[[0,1,80,1,0,-2000,0,0,0,2000,0],
    [0,2,90,0,0,-2000,0,-1600,2000,0,4000],
    [0,3,70,1,0,-2000,0,-1600,-2000,0,-4000]];
  const closed=[[[0,-1],[20,-1],[20,1],[0,1]],[[-170,190],[-150,190],[-150,210],[-170,210]]];
  const oldFetch=globalThis.fetch;
  globalThis.fetch=async()=>({json:async()=>({nodes,edges})});
  try {
    const traffic=new Traffic(new THREE.Scene(),{},null);await traffic.load('/roads',[],closed);
    const widths=edges.map(([, ,w,,, ...flat])=>{
      const p=new Float32Array(flat.map(v=>v/10));let width=w/10;
      for(let i=0;i<p.length&&width;i+=2)if(closed.some(poly=>insidePolygon(poly,p[i],p[i+1])))width=0;
      return width;
    });
    assert.deepEqual(traffic.edges.map(e=>e.width),widths);
    for(let i=0;i<edges.length;i++)assert.deepEqual(Array.from(traffic.edges[i].pts),Array.from(new Float32Array(edges[i].slice(5).map(v=>v/10))));
    assert.deepEqual(traffic.edges.map(e=>[e.major,e.oneway]),[[true,0],[false,0],[true,0]]);
  } finally {globalThis.fetch=oldFetch}
});

test('the real esplanade outline retains its classification throughout its boundary grid',async()=>{
  const {polygon}=JSON.parse(await readFile(new URL('../assets/textures/esplanade_hassan2/layout.json',import.meta.url),'utf8'));
  const index=new PolygonIndex([polygon]);
  for(let x=-130;x<=330;x+=3)for(let z=-570;z<=0;z+=3)assert.equal(index.contains(x,z),insidePolygon(polygon,x,z));
});
