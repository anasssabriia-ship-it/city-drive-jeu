import * as THREE from 'three';
import { OvercastSky } from './overcastSky.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { SMAAPass } from 'three/addons/postprocessing/SMAAPass.js';
import { FSR } from './fsr.js';
import { LUT_GLSL, lutUniforms } from './colorLut.js';
import { FLAG_TIME } from './flagWave.js';
import { textureFreed } from './sceneResources.js';
import { SunShaftsPass } from './sunShafts.js';
import { FX } from './surfaceFx.js';
import { textureQuality } from './city.js';
import { SoftBloomPass, UberPass } from './gta4Look.js';

// Sunny look: blue sky with a few clouds lighting the scene (image-based
// lighting from it), a strong sun with crisp shadows, light haze, then
// ambient occlusion, bloom, color grading (warm highlights, light grain,
// vignette) and SMAA. Every setting is in LOOK, live from the console:
//   game.graphics.applyLook({ saturation: 0.6 })

const SUN_ELEVATION = 24; // degrees above the horizon (late afternoon)
const SUN_AZIMUTH = 235;  // degrees, from the north, clockwise
// Day / night (setTime): highest sun at noon in Casablanca (equinox)
const NOON_ELEVATION = 56;
const NIGHT_HAZE = '#141b26';
const ENV_REFRESH = 0.4;  // degrees of sun movement before the reflections are redone

// Sunny look (the overcast one fitted on the reference picture was:
// zenith #7f8a93, horizon #c3c8cb, sky 1.5, clouds 0.8 / 0.25, sun 0.35,
// ambient 3.2, haze #a9afb2 15-950 m, exposure 1.2, contrast 0.72,
// saturation 0.48, vignette 0.38, grain 0.035)
// 2026-10-23 (the user: "GTA-like, not a beginner's look"): less fill light
// (ambient, sky reflections: envLight) so the sun's shadows read, a deeper
// sky, bluer and farther haze, more contrast and saturation, teal shadows and
// orange highlights. The previous: ambient 1.8, sun 4.2, exposure 1.15,
// contrast 1.05, saturation 1.05, haze #c6d4e0 80-1600 m, sky #2f6fc4 / #b4cfe6.
export const LOOK = {
  skyZenith: '#1d5fbf', skyHorizon: '#9ec4e8', skyBrightness: 1.1, cloudCover: 0.3, cloudContrast: 0.45,
  sunPower: 5.0,                      // direct sun, crisp shadows
  ambient: 1.0, hemiSky: '#c8d6e4', hemiGround: '#8c7b62',
  envLight: 0.55,                     // the sky's light and reflections on the materials
  fogColor: '#a9c3dc', fogNear: 150, fogFar: 2200,
  exposure: 1.06,
  contrast: 1.15, saturation: 1.18, warm: [1.08, 1.0, 0.88], cool: [0.95, 0.99, 1.05],
  vignette: 0.2, grain: 0.012,
};

// Rendu « GTA IV » (2026-11-05, gta4Look.js) : mêmes couleurs que LOOK ; image douce, lointain flou, halo,
// flou de mouvement de la caméra, adaptation de l'œil.
// Réglage en direct : game.graphics.applyLook({ dofAmount: 0.8 }) ; style : game.graphics.setStyle('classique')
export const LOOK_GTA4 = {
  // (2026-11-05, l'utilisateur : garder les couleurs du rendu classique : seuls les effets changent)
  lift: [0, 0, 0], farDesat: 0,
  soft: 0.2, edgeSoft: 0.55,
  dofNear: 130, dofFar: 700, dofAmount: 0.5,
  bloom: 0.3, bloomThreshold: 1.4,
  motionBlur: 0.6, adaptStrength: 0.35, adaptRef: 0.09,   // (luminance adaptée mesurée de jour : 0,068 à 0,13)
};

// Color grading, applied on the final (tone-mapped, sRGB) image
const GradeShader = {
  uniforms: {
    tDiffuse: { value: null },
    contrast: { value: 1.05 },
    saturation: { value: 1.2 },
    warm: { value: new THREE.Vector3(1.04, 1.0, 0.95) },  // highlights
    cool: { value: new THREE.Vector3(1.0, 1.0, 1.0) }, // shadows
    vignette: { value: 0.32 },
    grain: { value: 0 },
    time: { value: 0 },
    ...lutUniforms(),
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform float contrast, saturation, vignette, grain, time;
    uniform vec3 warm, cool;
    varying vec2 vUv;
    ${LUT_GLSL}
    float rand(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
    void main() {
      vec3 c = texture2D(tDiffuse, vUv).rgb;
      float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
      // Split toning: cool shadows, warm highlights
      // (not on the brightest areas: keeps the sky blue)
      c *= mix(mix(cool, warm, smoothstep(0.15, 0.6, l)), vec3(1.0), smoothstep(0.7, 0.95, l));
      // Contrast around mid grey, then saturation
      c = (c - 0.5) * contrast + 0.5;
      l = dot(c, vec3(0.2126, 0.7152, 0.0722));
      c = mix(vec3(l), c, saturation);
      // Vignette
      vec2 d = vUv - 0.5;
      c *= 1.0 - vignette * smoothstep(0.25, 0.85, dot(d, d) * 2.2);
      // Film grain, stronger in the mid tones
      float g = rand(gl_FragCoord.xy + fract(time * 7.13) * 91.7) - 0.5;
      c += g * grain * (1.0 - abs(l * 2.0 - 1.0) * 0.6);
      gl_FragColor = vec4(applyLut(clamp(c, 0.0, 1.0)), 1.0);
    }`,
};

export class Graphics {
  constructor(renderer, scene, camera, { fogFar = 1400 } = {}) {
    this.renderer = renderer;
    this.scene = scene;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.0;
    // compteurs de dessins pour toute l'image (ombres et passes comprises), remis à zéro dans render()
    renderer.info.autoReset = false;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    // Shadows once per frame (not again for the ambient occlusion's own scene
    // render), and with the one-piece shadow copies of the city meshes: three
    // tests a caster's layers against the main camera, which sees that layer
    // only meanwhile (city.js SHADOW_LAYER)
    renderer.shadowMap.autoUpdate = false;
    const renderShadows = renderer.shadowMap.render.bind(renderer.shadowMap);
    renderer.shadowMap.render = (lights, scene, camera) => {
      camera.layers.enable(1);
      renderShadows(lights, scene, camera);
      camera.layers.disable(1);
    };

    // Sun direction
    const phi = THREE.MathUtils.degToRad(90 - SUN_ELEVATION);
    const theta = THREE.MathUtils.degToRad(SUN_AZIMUTH);
    // Game axes: x east, z south (north = -z)
    this.sunDir = new THREE.Vector3().setFromSphericalCoords(1, phi, Math.PI - theta);

    // Overcast sky
    const sky = new OvercastSky();
    sky.scale.setScalar(4000);
    sky.uniforms.sunDir.value.copy(this.sunDir);
    this.sky = sky;
    scene.add(sky);
    scene.background = null;

    // Image-based lighting and reflections from the sky
    const pmrem = new THREE.PMREMGenerator(renderer);
    const skyScene = new THREE.Scene();
    const skyCopy = new OvercastSky();
    skyCopy.scale.setScalar(4000);
    skyCopy.material.uniforms = sky.material.uniforms;
    skyScene.add(skyCopy);
    this.envTarget = pmrem.fromScene(skyScene, 0, 0.1, 5000);
    this.envMap = this.envTarget.texture;
    scene.environment = this.envMap;
    // Redone in place when the sun moves (setTime): the sky rendered into a
    // cube, then filtered into the same texture, so every material keeps it
    this.pmrem = pmrem;
    this.skyCopy = skyCopy;
    this.skyScene = skyScene;
    this.cubeTarget = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType });
    this.cubeCamera = new THREE.CubeCamera(1, 5000, this.cubeTarget);
    skyScene.add(this.cubeCamera);
    this.envSun = this.sunDir.clone();

    // Lights: a sun dimmed by the clouds, a grey sky fill (and the sky map)
    this.hemi = new THREE.HemisphereLight('#d8d4cc', '#8a7158', 0.5);
    scene.add(this.hemi);
    const sun = new THREE.DirectionalLight('#ffd6a0', 4.2);
    sun.castShadow = true;
    sun.shadow.mapSize.set(4096, 4096);
    const s = sun.shadow.camera;
    s.left = -70; s.right = 70; s.top = 70; s.bottom = -70;
    s.near = 1; s.far = 400;
    sun.shadow.bias = -0.0003;
    sun.shadow.normalBias = 0.04;
    sun.shadow.radius = 2;
    this.sun = sun;
    scene.add(sun, sun.target);

    // Atmospheric haze toward the horizon
    scene.fog = new THREE.Fog(LOOK.fogColor, LOOK.fogNear, fogFar);
    this.fogFar = fogFar;
    this.cloud = 0;      // 0 clear .. 1 overcast (weather.js)
    this.envCloud = 0;
    this.flash = 0;      // lightning, 0..1

    // Post-processing chain
    const size = renderer.getDrawingBufferSize(new THREE.Vector2());
    const target = new THREE.WebGLRenderTarget(size.x, size.y, { type: THREE.HalfFloatType });
    this.composer = new EffectComposer(renderer, target);
    this.renderPass = new RenderPass(scene, camera);
    this.composer.addPass(this.renderPass);
    // The ambient occlusion works from the depth of the main render (shared by
    // both buffers of the composer, either may be the one rendered into):
    // without it, it would draw the whole scene again for its normals
    const depth = new THREE.DepthTexture(size.x, size.y);
    this.composer.renderTarget1.depthTexture = depth;
    this.composer.renderTarget2.depthTexture = depth;
    // (set after: three 0.160 needs its own normal target at construction;
    // left unused, it is never allocated)
    this.ao = new GTAOPass(scene, camera, size.x, size.y);
    this.ao.setGBuffer(depth);
    this.ao.updateGtaoMaterial({ radius: 1.2, distanceExponent: 1.4, thickness: 1.5, scale: 1.1, samples: 16 });
    this.ao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 5, rings: 2, samples: 16 });
    this.ao.blendIntensity = 0.85;
    this.composer.addPass(this.ao);
    // sun shafts through the palms and buildings (sunShafts.js), before the bloom
    this.shafts = new SunShaftsPass(depth, size.x, size.y);
    this.composer.addPass(this.shafts);
    this.bloom = new UnrealBloomPass(new THREE.Vector2(size.x / 2, size.y / 2), 0.28, 0.5, 1.6);
    this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass());
    this.grade = new ShaderPass(GradeShader);
    this.composer.addPass(this.grade);
    this.smaa = new SMAAPass(size.x, size.y);
    this.composer.addPass(this.smaa);
    // rendu GTA IV : halo en petites images + une passe finale (remplacent bloom, sortie, étalonnage, SMAA)
    this.softBloom = new SoftBloomPass(size.x, size.y);
    this.composer.addPass(this.softBloom);
    this.uber = new UberPass(depth, this.softBloom);
    this.composer.addPass(this.uber);
    // occlusion ambiante à résolution réduite (aoScale) : 1/2 en rendu GTA IV
    this.aoScale = 1;
    const aoSetSize = this.ao.setSize.bind(this.ao);
    this.ao.setSize = (w, h) => aoSetSize(Math.max(1, Math.round(w * this.aoScale)), Math.max(1, Math.round(h * this.aoScale)));
    this.smaaWanted = true;
    this.style = 'classique';
    // FSR 1 (fsr.js): the chain drawn at upscale x the screen's size, brought up to it
    this.fsr = new FSR(renderer);
    this.upscale = 1;
    this.size = [size.x, size.y, 1];
    this.setStyle('gta4');
  }

  // Style d'image : 'gta4' (gta4Look.js, moins cher) ou 'classique' (rendu du 2026-10-23)
  setStyle(style) {
    this.style = style === 'classique' ? 'classique' : 'gta4';
    const gta = this.style === 'gta4';
    this.bloom.enabled = !gta;
    for (const p of this.composer.passes) if (p.constructor.name === 'OutputPass') p.enabled = !gta;
    this.grade.enabled = !gta;
    this.smaa.enabled = !gta && this.smaaWanted;
    this.softBloom.enabled = this.uber.enabled = gta;
    this.aoScale = gta ? 0.5 : 1;
    this.shadowEvery = gta ? 2 : 1;
    const samples = gta ? 8 : 16;
    this.ao.updateGtaoMaterial({ samples });
    this.ao.updatePdMaterial({ samples, radius: gta ? 4 : 5 });
    this.look = null;
    this.applyLook(gta ? LOOK_GTA4 : {});
    if (this.high !== undefined) this.setQuality(this.high);
    if (this.size) this.setSize(this.size[0], this.size[1], this.size[2]);
    this.envDirty = true;
  }

  // Table de couleurs de fin d'image (colorLut.js) : { texture, size } et dosage 0..1, sur les deux rendus
  setLut(lut, mix = 1) {
    for (const u of [this.grade.uniforms, this.uber.uniforms]) {
      if (lut) { u.lut.value = lut.texture; u.lutSize.value = lut.size; }
    }
    this.lutMix = mix;
  }

  // Look settings (LOOK, or some of them): colors, lights, haze, grading
  applyLook(changes = {}) {
    this.look = { ...(this.look ?? LOOK), ...changes };
    const L = this.look;
    const u = this.sky.uniforms;
    u.zenith.value.set(L.skyZenith);
    u.horizon.value.set(L.skyHorizon);
    u.contrast.value = L.cloudContrast;
    this.hemi.color.set(L.hemiSky);
    this.hemi.groundColor.set(L.hemiGround);
    const g = this.grade.uniforms;
    g.contrast.value = L.contrast;
    g.saturation.value = L.saturation;
    g.warm.value.fromArray(L.warm);
    g.cool.value.fromArray(L.cool);
    g.vignette.value = L.vignette;
    g.grain.value = L.grain;
    const U = this.uber?.uniforms;
    if (U) {
      for (const k of ['contrast', 'saturation', 'vignette', 'grain', 'soft', 'edgeSoft', 'dofNear', 'dofFar', 'dofAmount', 'farDesat', 'bloom', 'bloomThreshold', 'motionBlur', 'adaptStrength', 'adaptRef'])
        if (L[k] !== undefined) U[k].value = L[k];
      for (const k of ['warm', 'cool', 'lift']) if (L[k]) U[k].value.fromArray(L[k]);
    }
    if (this.scene.fog && L.fogColor) this.scene.fog.color.set(L.fogColor);
    this.envDirty = true;   // reflections redone at the next setTime
  }

  // Shadows follow the point of interest
  follow(focus) {
    this.sun.target.position.copy(focus);
    this.sun.position.copy(focus).addScaledVector(this.lightDir ?? this.sunDir, 200);
    this.sky.position.copy(focus);
  }

  // Time of day in hours (0-24): sun along its path (east at 6 h, south at
  // noon, west at 18 h), sky, light, haze and reflections; the moon lights
  // the night. Returns the sun elevation in degrees.
  setTime(hours) {
    const day = (hours - 6) / 12; // 0 sunrise .. 1 sunset
    const elevation = NOON_ELEVATION * Math.sin(Math.PI * day);
    const azimuth = 90 + 180 * day; // works through the night too (sun below)
    const phi = THREE.MathUtils.degToRad(90 - elevation);
    const theta = THREE.MathUtils.degToRad(azimuth);
    this.sunDir.setFromSphericalCoords(1, phi, Math.PI - theta);
    const L = this.look;
    // Rain: darker, thicker clouds
    const cloud = this.cloud;
    const u = this.sky.uniforms;
    u.sunDir.value.copy(this.sunDir);
    u.cover.value = Math.min(1, L.cloudCover + 0.3 * cloud);
    u.brightness.value = L.skyBrightness * (1 - 0.35 * cloud);

    // 1 in daylight, 0 at night, through dusk (sun from 8 to -6 degrees)
    const light = THREE.MathUtils.smoothstep(elevation, -6, 8);
    this.night = 1 - light;
    // Moon: opposite the sun, dim and blue
    const moon = this.sunDir.clone().negate();
    moon.y = Math.max(0.35, moon.y);
    this.lightDir = light > 0.15 ? this.sunDir : moon.normalize();
    const low = 1 - THREE.MathUtils.smoothstep(elevation, 5, 35); // warmer when low
    this.sun.color.setRGB(1, 0.92 - 0.12 * low, 0.85 - 0.26 * low);
    this.sun.intensity = (light > 0.15 ? L.sunPower * light : 0.35) * (1 - 0.7 * cloud);
    if (light <= 0.15) this.sun.color.set('#9fb4e0');
    this.hemi.intensity = (0.12 + 0.38 * light) * L.ambient * (1 + 0.3 * cloud) + 3 * this.flash;
    u.night.value = this.night;
    // the rooms behind the windows: dim by day, lit at night (some left dark)
    FX.uniforms.uRoomLight.value = 0.32 + 1.0 * this.night;
    FX.uniforms.uRoomNight.value = this.night;
    // (no haze in the straight-down view: game.freeCamera ortho)
    const fog = this.scene.fog;
    if (fog) {
      fog.color.set(L.fogColor).lerp(new THREE.Color('#8e959c'), cloud * 0.5).lerp(new THREE.Color(NIGHT_HAZE), this.night);
      fog.far = Math.min(this.fogFar, L.fogFar) * (1 - 0.4 * cloud);
      fog.near = L.fogNear;
    }
    this.renderer.toneMappingExposure = L.exposure * (1 + 0.5 * this.night) * (1 + 2 * this.flash);

    // Reflections, when the sun has moved enough
    if (this.envDirty || this.sunDir.angleTo(this.envSun) > THREE.MathUtils.degToRad(ENV_REFRESH) || Math.abs(cloud - this.envCloud) > 0.05) {
      this.envDirty = false;
      this.envSun.copy(this.sunDir);
      this.envCloud = cloud;
      // (the sky dimmed by envLight for the materials' light and reflections only)
      const shown = u.brightness.value;
      u.brightness.value = shown * (L.envLight ?? 1);
      this.cubeCamera.update(this.renderer, this.skyScene);
      u.brightness.value = shown;
      this.pmrem.fromCubemap(this.cubeTarget.texture, this.envTarget);
    }
    return elevation;
  }

  // Quality: high = ambient occlusion (draws the whole scene a second time)
  // and 4096 px shadows; fast = neither, about twice the frame rate
  setQuality(high) {
    this.high = high;
    this.ao.enabled = high;
    // (rendu GTA IV : ombres 2048, plus douces et moins chères)
    const size = this.style === 'gta4' ? (high ? 2048 : 1024) : (high ? 4096 : 2048);
    if (this.sun.shadow.mapSize.x !== size) {
      this.sun.shadow.mapSize.set(size, size);
      this.sun.shadow.map?.dispose();
      this.sun.shadow.map = null;
    }
  }

  render(camera) {
    this.renderer.info.reset();
    // (timeOverride: a fixed time, for comparing pictures)
    const t = this.timeOverride ?? performance.now() / 1000;
    this.sky.uniforms.time.value = t;
    this.grade.uniforms.time.value = t;
    this.uber.uniforms.time.value = t;
    FLAG_TIME.value = t;
    // (la table est ajustée sur une image de jour : elle s'efface la nuit et par temps couvert)
    const lm = (this.lutMix ?? 0) * (1 - (this.night ?? 0)) * (1 - 0.5 * (this.cloud ?? 0));
    this.grade.uniforms.lutMix.value = this.uber.uniforms.lutMix.value = lm;
    this.uber.camera = camera;
    // ombres refaites une image sur shadowEvery (2 en rendu GTA IV : ~40 % des dessins en moins une image
    // sur deux ; le soleil bouge à peine, seules les ombres des voitures / piétons ont une image de retard)
    this.frame = (this.frame ?? 0) + 1;
    this.renderer.shadowMap.needsUpdate = this.frame % (this.shadowEvery ?? 1) === 0;
    this.renderPass.camera = camera;
    this.ao.camera = camera;
    this.shafts.camera = camera;
    this.shafts.sunDir.copy(this.sunDir);
    this.shafts.daylight = (1 - this.night) * (1 - 0.8 * this.cloud);
    if (this.upscale < 1) {
      this.composer.renderToScreen = false;
      this.composer.render();
      this.fsr.render(((this.uber.enabled && this.uber.output) || this.composer.readBuffer).texture);
    } else {
      this.composer.renderToScreen = true;
      this.composer.render();
    }
  }

  setSize(w, h, pixelRatio) {
    this.size = [w, h, pixelRatio ?? this.size[2]];
    const pr = this.size[2];
    this.composer.setPixelRatio(pr * this.upscale);
    this.composer.setSize(w, h);
    this.fsr.setSize(Math.round(w * pr * this.upscale), Math.round(h * pr * this.upscale), Math.round(w * pr), Math.round(h * pr));
  }

  // Anti-aliasing and upscaling: smaa on / off; upscale 1 (native) or below
  // (FSR 1: 0.77 quality, 0.67 balanced, 0.59 performance)
  // anisotropy: of the landmarks' textures (1..16), applied to all those loaded
  setAA({ smaa = this.smaa.enabled, upscale = this.upscale, sharpness, anisotropy, ao } = {}) {
    this.smaaWanted = smaa;
    this.smaa.enabled = smaa && this.style !== 'gta4';
    this.upscale = upscale;
    if (sharpness !== undefined) this.fsr.rcas.uniforms.sharpness.value = sharpness;
    if (ao !== undefined) this.ao.enabled = ao;
    if (anisotropy !== undefined) {
      textureQuality.anisotropy = anisotropy;
      this.scene.traverse((o) => {
        if (!o.isMesh) return;
        for (const m of [].concat(o.material)) {
          for (const k of ['map', 'normalMap', 'roughnessMap']) {
            const t = m[k];
            if (!t || t.anisotropy === anisotropy || t.userData?.fixedAniso || textureFreed(t)) continue;
            t.anisotropy = anisotropy;
            // sent to the GPU again only if it was already (not yet: it goes with the value;
            // flagged anyway, every texture of the city went again at first sight)
            if (this.renderer.properties.get(t).__webglInit) t.needsUpdate = true;
          }
        }
      });
    }
    this.setSize(this.size[0], this.size[1], this.size[2]);
  }
}
