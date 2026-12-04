// Authored base colours, textures, emissive lights and geometry are retained.
// Explicit names are used for the inspected BMW, not colour-based guessing.
export const BMW_M8_FINISH={paint:['Material'],glass:['Material.007'],rubber:['MA_tire_003'],smooth:['Material']};
export function vehicleFinish(material,profile={}) {
 if(!material.isMeshStandardMaterial)return material;
 const name=material.name??'';
 if(profile.paint?.includes(name)&&material.isMeshPhysicalMaterial&&material.clearcoat===0){
  material.clearcoat=.65;material.clearcoatRoughness=.14;
 }
 if(profile.glass?.includes(name)&&!material.metalnessMap){material.metalness=0;material.roughness=Math.max(material.roughness,.065);}
 if(profile.rubber?.includes(name)||/\btire\b|(?:^|_)tire(?:_|$)|(?:^|_)rubber(?:_|$)/i.test(name)){
  if(!material.metalnessMap)material.metalness=0;
  if(!material.roughnessMap)material.roughness=Math.max(material.roughness,.85);
 }
 return material;
}
