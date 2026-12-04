// Console: const daylight = await import('./tools/compare_daylight.mjs');
// daylight.apply('before'); daylight.apply('after');
// Compares lighting only; material changes require the saved source to compare.
const before = {
  skyZenith: '#1d5fbf', skyHorizon: '#9ec4e8', skyBrightness: 1.1, cloudCover: 0.3, cloudContrast: 0.45,
  sunPower: 5.0,                      // direct sun, crisp shadows
  ambient: 1.0, hemiSky: '#c8d6e4', hemiGround: '#8c7b62',
  envLight: 0.55,                     // the sky's light and reflections on the materials
  fogColor: '#a9c3dc', fogNear: 150, fogFar: 2200,
  exposure: 1.06,
  contrast: 1.15, saturation: 1.18, warm: [1.08, 1.0, 0.88], cool: [0.95, 0.99, 1.05],
  vignette: 0.2, grain: 0.012,
};
const after = {
  skyZenith: '#1d5fbf', skyHorizon: '#9ec4e8', skyBrightness: 1.1, cloudCover: 0.3, cloudContrast: 0.45,
  sunPower: 4.4,                      // direct sun, crisp shadows
  ambient: 1.25, hemiSky: '#c8d6e4', hemiGround: '#8c7b62',
  envLight: 0.65,                     // the sky's light and reflections on the materials
  fogColor: '#a9c3dc', fogNear: 150, fogFar: 2200,
  exposure: 1.06,
  contrast: 1.04, saturation: 1.04, warm: [1.03, 1.0, 0.97], cool: [0.99, 1.0, 1.02],
  vignette: 0.10, grain: 0.004,
};
export function apply(name, game = globalThis.game) {
  if (name !== 'before' && name !== 'after') throw new Error('Choose before or after');
  if (!game?.graphics) throw new Error('Run this inside City Drive');
  game.graphics.applyLook(name === 'before' ? before : after);
  return { profile: name, scope: 'lighting and grading only' };
}
