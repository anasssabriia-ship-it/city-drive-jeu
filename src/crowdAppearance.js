import * as THREE from 'three';

// Original, deterministic textures for the existing instanced pedestrians.
// Face pigments use alpha as a tint mask (not transparency): eye whites and
// pupils retain their colour while the skin still uses each person's colour.
const noise=(x,y)=>{
  let n=Math.imul(x+17,374761393)^Math.imul(y+53,668265263);
  n=Math.imul(n^(n>>>13),1274126177);return ((n^(n>>>16))>>>0)/4294967295;
};
let maps=null;
let viceMaps=null;
export async function loadPedestrianAppearance(){
  if(viceMaps)return viceMaps;
  const names=['head','torso','hips','leg','arm','hand','neck','hair','shoe'];
  try{
    const textures=await Promise.all(names.map(name=>new THREE.TextureLoader().loadAsync(`assets/pedestrians/vice_city/${name}_atlas.png`)));
    viceMaps=Object.fromEntries(names.map((name,i)=>{const t=textures[i];t.name='vice_city_'+name;t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;return [name,t];}));
    return viceMaps;
  }catch(error){console.warn('Vice City pedestrian textures unavailable',error);return null;}
}
function make(name,size,pixel) {
  const data=new Uint8Array(size*size*4);
  for(let y=0;y<size;y++)for(let x=0;x<size;x++) {
    const value=pixel((x+.5)/size,(y+.5)/size,x,y);
    for(let c=0;c<4;c++)data[(y*size+x)*4+c]=Math.round(Math.max(0,Math.min(255,value[c]??255)));
  }
  const texture=new THREE.DataTexture(data,size,size,THREE.RGBAFormat);
  texture.name='pedestrian_'+name;texture.colorSpace=THREE.SRGBColorSpace;
  texture.magFilter=THREE.LinearFilter;texture.minFilter=THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps=true;texture.anisotropy=4;texture.needsUpdate=true;
  return texture;
}
const ellipse=(u,v,cx,cy,rx,ry)=>((u-cx)/rx)**2+((v-cy)/ry)**2<1;

export function pedestrianTextures() {
  if(maps)return maps;
  maps={
    face:make('face',256,(u,v,x,y)=>{
      let level=247+(noise(x,y)-.5)*10;
      if(ellipse(u,v,.25,.40,.048,.16))level+=3;
      let rgb=[level,level*.985,level*.97,255];
      for(const eye of [.211,.289]) {
        const du=(u-eye)/.022;
        if(Math.abs(du)<1.05 && Math.abs(v-(.569-du*.002))<.0035*(1-du*du))rgb=[76,57,43,40];
        if(ellipse(u,v,eye,.529,.024,.015))rgb=[198,165,143,230];
        const lid=.010*Math.max(0,1-du*du);
        if(Math.abs(du)<1 && Math.abs(v-.529)<lid)rgb=[191,190,177,0];
        if(Math.abs(du)<1 && Math.abs(v-.529)<lid && ellipse(u,v,eye,.529,.006,.010))rgb=[66,52,36,0];
        if(ellipse(u,v,eye,.529,.0025,.006))rgb=[25,23,20,0];
        if(ellipse(u,v,eye-.002,.532,.0015,.002))rgb=[221,218,201,0];
      }
      if(ellipse(u,v,.25,.431,.009,.055))rgb=[level*.96,level*.92,level*.89,255];
      for(const nostril of [.242,.258])if(ellipse(u,v,nostril,.392,.003,.003))rgb=[145,111,88,210];
      if(ellipse(u,v,.25,.323,.023,.011))rgb=[186,142,125,215];
      if(Math.abs(v-.324)<.0025&&Math.abs(u-.25)<.020)rgb=[112,78,62,175];
      return rgb;
    }),
    skin:make('skin',64,(u,v,x,y)=>{const n=249+(noise(x,y)-.5)*10;return [n,n*.985,n*.97];}),
    cloth:make('cotton',128,(u,v,x,y)=>{
      const weave=(x%2?3:-3)+(y%2?2:-2),fold=6*Math.sin(u*Math.PI*12)*(1-v);
      let n=238+weave+fold+(noise(x,y)-.5)*7;
      const seam=Math.min(u,1-u)<.018||Math.abs(v-.18)<.008||Math.abs(v-.84)<.008;
      if(seam)n-=24;
      if((x%5)<2&&seam)n+=17;
      // Collar, placket/buttons and a small stitched chest pocket. These
      // details share the existing cotton map and each pedestrian's colour.
      const front=Math.abs(u-.25);
      if(v>.71&&v<.89&&Math.abs(front-(.89-v)*.46)<.012)n-=38;
      if(front<.009&&v>.25&&v<.82)n-=20;
      if(front<.012&&[.42,.55,.68].some(button=>Math.abs(v-button)<.012))n-=55;
      if(u>.31&&u<.42&&v>.52&&v<.68&&(Math.abs(v-.52)<.008||Math.min(u-.31,.42-u)<.007))n-=28;
      return [n,n,n];
    }),
    denim:make('denim',128,(u,v,x,y)=>{
      const weave=((x+y*2)%5<2?9:-5),fold=8*Math.sin(u*37+v*3);
      let n=230+weave+fold+(noise(x,y)-.5)*8;
      if(Math.min(u,1-u)<.02||Math.abs(u-.5)<.012)n-=26;
      if(v<.07||v>.94)n-=15;
      if(v>.73&&v<.91&&Math.abs(Math.abs(u-.25)-(.91-v)*.3)<.01)n-=32;
      if(v>.85&&v<.89)n-=22; // waistband
      return [n,n*.99,n];
    }),
    hair:make('hair',128,(u,v,x,y)=>{
      const n=201+Math.sin(u*240+Math.sin(v*14))*20+(noise(x,y)-.5)*20;
      return [n,n,n];
    }),
    shoe:make('leather',64,(u,v,x,y)=>{
      let n=229+(noise(x,y)-.5)*11;
      if(Math.abs(v-.1)<.025||Math.abs(v-.9)<.025)n=158;
      if(Math.abs(u-.5)<.035&&v>.3&&v<.8)n-=25;
      return [n,n,n];
    }),
  };
  return maps;
}

export function pedestrianMaterial(part) {
  const t=pedestrianTextures();
  const map=part==='head'?t.face:part==='neck'||part==='hand'?t.skin:
    part==='hair'?t.hair:part==='leg'||part==='hips'?t.denim:part==='shoe'?t.shoe:
      part==='gun'?null:t.cloth;
  const material=new THREE.MeshStandardMaterial({map,roughness:part==='head'||part==='hand' ? .65 : part==='shoe' ? .62 : .88});
  if(part==='head') {
    material.onBeforeCompile=(shader)=>{
      const chunk=THREE.ShaderChunk.map_fragment.replace('diffuseColor *= sampledDiffuseColor;',
        'diffuseColor.rgb = mix(sampledDiffuseColor.rgb, diffuseColor.rgb * sampledDiffuseColor.rgb, sampledDiffuseColor.a);');
      shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',chunk);
    };
    material.customProgramCacheKey=()=> 'pedestrian-face-tint-v1';
  }
  const vice=viceMaps?.[part];
  if(vice){
    const originalCompile=material.onBeforeCompile;
    material.onBeforeCompile=shader=>{
      originalCompile.call(material,shader);
      shader.uniforms.viceAtlas={value:vice};
      shader.vertexShader='attribute float pedestrianLook; varying float vPedestrianLook;\n'+shader.vertexShader;
      shader.vertexShader=shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvPedestrianLook=pedestrianLook;');
      shader.fragmentShader='uniform sampler2D viceAtlas; varying float vPedestrianLook;\n'+shader.fragmentShader;
      shader.fragmentShader=shader.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
        if(vPedestrianLook>=0.0){
          float look=floor(vPedestrianLook+0.5);
          vec2 tile=vec2(mod(look,4.0),1.0-floor(look/4.0));
          vec2 uv=(tile+clamp(vMapUv,vec2(0.004),vec2(0.996)))/vec2(4.0,2.0);
          diffuseColor.rgb=texture2D(viceAtlas,uv).rgb;
        }`);
    };
    material.customProgramCacheKey=()=> 'pedestrian-vice-city-v1-'+part;
    material.userData.viceCity=true;
  }
  return material;
}
