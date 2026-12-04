import { PHOTO_FACADE_LAYOUTS } from './photoFacadeLayouts.js';
import { BMW_M8_FINISH } from './vehicleFinish.js';
import { loadLut } from './colorLut.js';
import { applyBuildingLods } from './buildingLods.js';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { backgroundImages } from './imageDecode.js';
import { streamingShaderGroup } from './streamingShaders.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { Input } from './input.js';
import { Graphics } from './graphics.js';
import { loadCity, prepStats, getLandmarkSources } from './city.js';
import { textureFreed, textureSize, rememberTextureSize } from './sceneResources.js';
import { makeGroundWarp, setGroundWarp } from './groundWarp.js';
import { facadeWarmMeshes } from './nearbyFacadeDetails.js';
import { TiledCity } from './tiles.js';
import { Player } from './player.js';
import { VehicleEntry } from './vehicleEntry.js';
import { planVehicleEntry } from './vehicleEntryPath.js';
import {loadPedestrianAppearance} from './crowdAppearance.js';
import { Car, AIDriver } from './car.js';
import { buildCarModel } from './carModel.js';
import { loadCarModel } from './carGltf.js';
import { loadCharacterModel } from './characterModel.js';
import { ViggleSplatPlayer, createViggleDummyRig } from './viggleSplat.js';
import * as THREE_VIGGLE_DUMMY from 'three';
import { FollowCamera } from './camera.js';
import { animateWater, setStreets } from './retexture.js';
import { updateTrafficLights, setStreetLights, smashables } from './props.js';
import { MapUI } from './minimap.js';
import { Ocean } from './ocean.js';
import { Crowd } from './crowd.js';
import { DetailedBuildings } from './detailedBuildings.js';
import { GrassField } from './grass.js';
import { Traffic, obbOverlap, modelHeight } from './traffic.js';
import { Underpass, Underpasses } from './underpass.js';
import { FX } from './surfaceFx.js';
import { Railings } from './railings.js';
import { Median } from './median.js';
import { KitLayout } from './kitLayout.js';
import { Trams } from './tram.js';
import { resolveCircleOBB } from './physics.js';
import { Effects } from './effects.js';
import { AudioSys } from './audio.js';
import { HUD } from './hud.js';
import { Police, addLightBar, POLICE_WHITE } from './police.js';
import { Felony, FELONY } from './felony.js';
import { Smashables } from './smashables.js';
import { Weather } from './weather.js';
import { Missions } from './missions.js';
import { Weapons } from './weapons.js';
import { FrameTimings } from './frameTimings.js';
import { collisionBuilder } from './collisionBuilder.js';
import { vegetationBuild } from './vegetation.js';
import { GAMEPLAY } from './gameplayTuning.js';
import { PolygonIndex } from './polygonIndex.js';
import { LandmarkVisibility } from './landmarkVisibility.js';

const ENTER_DISTANCE = 3.5;
const MAX_EXIT_SPEED = 5;
// Look for the Casablanca map: textures and plants taken from the "city"
// model (Sketchfab, golukumar), applied by layer.
const T = 'assets/textures/';
const V2 = 'assets/textures/v2/';
// Facade pieces cut from the reference models by tools/build_textures.py
const KIT = await (await fetch(V2 + 'kit.json')).json();
// Moroccan facades cut from the Hi3D scans (tools/build_facade_kit.py),
// in place of v2's Korean shops and upper floors (v2 keeps the towers)
const V3 = 'assets/textures/v3/';
const KIT3 = await (await fetch(V3 + 'kit.json')).json();
const GROUND_FLOOR = 4.2; // walls are cut at this height by tools/city_processing.py
// (pbr: their relief and gloss maps, the windows made glass: tools/make_pbr_maps.py --facade)
// (the scans' windows have their shutters and curtains, not black panes: no glass)
const piece = (p, v0 = 0, dir = V2) => ({ texture: dir + p.file, size: p.size, v0,
  ...(dir === V3 && PHOTO_FACADE_LAYOUTS[p.file] ? {photoRelief: PHOTO_FACADE_LAYOUTS[p.file]} : {}),
  pbr: { normal: 0, glass: dir === V2 } });
// Generated facades (proceduralTextures.js facade(): 12 m x 12 m, 4 floors)
// mixed with the photo facades. family: 'paint' (smooth painted plaster),
// 'crepi' (rough render), 'aged' (weathered paint), 'concrete' (board-marked),
// 'glass' (curtain wall)
const facadeOf = (family, wall, trim, shutter, seed, glass = '#3b4a57') => ({
  facade: { family, wall, trim, glass, shutter, balcony: '#5a5550' }, seed, size: [12, 12], v0: GROUND_FLOOR,
});
const roof = (color) => ({ texture: V2 + 'roof.jpg', size: [8, 8], color, pbr: { normal: 0.4 } });
// Trees as on the aerial photo and the promenade's photos (game x, z):
// boulevard from the corniche roundabout south to the next roundabout, bare
// but for small palms on its median (southern half); corniche lawns west of
// the mosque, open with a few palms
const MOSQUE_BOULEVARD = [[-78.8, -179.9], [58.6, 577.7], [113.7, 567.7], [-23.7, -189.9]];
const MOSQUE_BOULEVARD_MEDIAN = [[-3.2, 116.3], [69.1, 514.8], [80.9, 512.7], [8.6, 114.2]];
const CORNICHE_LAWN = [
  [-639.6, -41.8], [-581.5, -53.4], [-523.5, -66.1], [-465.5, -77.8], [-419.1, -92.3], [-378.4, -106.8],
  [-349.4, -121.3], [-314.6, -143.9], [-279.8, -170.0], [-233.4, -213.5], [-186.9, -247.2], [-140.5, -258.8],
  [-134.7, -207.7], [-175.3, -171.8], [-233.4, -142.7], [-291.4, -113.7], [-349.4, -84.7], [-407.4, -55.7],
  [-465.5, -32.5], [-523.5, -12.8], [-581.5, 7.0], [-639.6, 22.1],
];

// Zones corrected with real-world data (tools/reality_compare.py): their
// trees come from the canopy map (tile props), not scattered at random
const REALITY_ZONES = [[[-1000, -1000], [1000, -1000], [1000, 1000], [-1000, 1000]]];

const ROAD = 'assets/textures/road/';
// Literal paving/friezes extracted from the user's two aerial screenshots.
// One world UV field across the forecourt's tiles and mosque terrace.
const MOSQUE_PAVING = await (await fetch('assets/textures/esplanade_hassan2/layout.json')).json();
const CASABLANCA_LOOK = {
  textures: [
    {
      match: /buildings/,
      groundFloor: GROUND_FLOOR,
      towerHeight: 30,
      roofs: [roof('#ffffff'), roof('#e9d9cc'), roof('#d9c7b0'), roof('#f2efe8')],
      shops: KIT3.ground.map((p) => piece(p, 0, V3)),
      uppers: [
        ...KIT3.upper.map((p) => piece(p, GROUND_FLOOR, V3)),
        // The three Moroccan plasters (same buildings as before), each now a
        // few variants of its color: painted, render, weathered, concrete
        [
          facadeOf('paint', '#f4f1ea', '#e2ddd2', '#3d6b4f', 1),
          facadeOf('crepi', '#f1eee6', '#ddd8cd', '#3d6b4f', 4),
          facadeOf('concrete', '#c9c5bc', '#b3afa6', null, 7, '#2f3a42'),
        ],
        [
          facadeOf('crepi', '#efe4cf', '#dccfb4', '#2f5d8a', 2),
          facadeOf('paint', '#f2e8d4', '#ded2b9', '#2f5d8a', 5),
          facadeOf('aged', '#e8dcc2', '#d4c6a8', '#6b5a3d', 6),
        ],
        [
          facadeOf('aged', '#f2ddd0', '#e0c6b6', null, 3),
          facadeOf('paint', '#f4e2d6', '#e2cabb', '#4f6e86', 8),
        ],
      ],
      // Office towers: the photo facades, some of them curtain walls instead
      // (the photo twice: two thirds of its towers keep it)
      towers: KIT.tower.map((p, i) => [
        ...Array(2).fill(piece(p, GROUND_FLOOR)),
        [
          facadeOf('glass', null, '#8c9298', null, 9, '#3e5560'),
          facadeOf('glass', null, '#5f656b', null, 10, '#48525c'),
          facadeOf('concrete', '#c4c0b7', '#aaa69d', null, 11, '#33404a'),
        ][i],
      ]).concat(KIT3.tower.map((p) => piece(p, GROUND_FLOOR, V3))),
      parapet: { texture: V2 + 'plaster.jpg', size: [3, 3], color: '#dcd8d0', pbr: { normal: 0.3 } },
    },
    // layer: drawn over the terrain (higher wins) where they nearly touch
    { match: /markings_white/, upward: true, color: '#f0f0ea', roughness: 0.7, layer: 5, wear: 'paint' },
    // Center lines are white in Morocco (video of the boulevard)
    { match: /markings_yellow/, upward: true, color: '#f0f0ea', roughness: 0.7, layer: 5, wear: 'paint' },
    // Generated along the roads, 15 cm above them with a curb
    // Streets, sidewalks, curbs and lawns: the textures of the road model
    // (assets/textures/road/, as they were in it), smooth (no cracks); the
    // asphalt uses one world-space mapping across streets and intersections.
    // Only its neutral centre is sampled: painted-in gutters/lane wear must
    // not turn into diagonal bands when the road triangulation changes.
    {
      // the grey concrete sidewalk and curb of « Sidewalk Curb FREE 3D Scan Project A3 »
      // (assets/textures/sidewalk/paving_grey.jpg, seen from above, mirrored once: no
      // curb band in it, which repeated as light lines on wide sidewalks; curb_grey.jpg:
      // the curb's concrete). One shared world-space grid joins sidewalks,
      // pedestrian areas and the ground behind them without per-triangle turns.
      // Slightly lighter warm grey, matching the user's 2026-11-10_14-20 crop.
      match: /sidewalks/, texture: 'assets/textures/sidewalk/paving_grey.jpg', size: [3.0, 3.09], color: '#fffaf2', brightness: 1.38, worldSpace: true, upward: true, fx: 'wet', ground: 'plain', pbr: { normal: 0.7, detail: 'concrete034', repeat: [1.5, 3] }, zones: [MOSQUE_PAVING],
      wall: { texture: 'assets/textures/sidewalk/curb_grey.jpg', size: [3.0, 0.15], pbr: { normal: 0.4 }, wear: 'curb' },
    },
    { match: /roads_(?!pedestrian)/, texture: ROAD + 'asphalt.jpg', size: [16.2, 8.1], along: true, worldSpace: true, textureBand: [0.3, 0.7], roughness: 0.85, layer: 2, fx: 'wet', ground: 'street', pbr: { normal: 0.8, detail: 'asphalt026c', repeat: [8, 4] } },
    // Footways and pedestrian areas: the sidewalks' grey concrete (assets/textures/sidewalk/paving_grey.jpg; they were brown),
    // under the roads (layer 1 < 2) so that footway crossings don't cover the asphalt
    { match: /roads_pedestrian|areas_pedestrian|paths/, upward: true, texture: 'assets/textures/sidewalk/paving_grey.jpg', size: [3.0, 3.09], color: '#fffaf2', brightness: 1.38, layer: 1, fx: 'wet', ground: 'plain', pbr: { normal: 0.7, detail: 'concrete034', repeat: [1.5, 3] }, zones: [MOSQUE_PAVING] },
    { match: /vegetation|forest/, texture: ROAD + 'grass.jpg', size: [4, 4], layer: 1, pbr: { normal: 1, detail: 'grass004', repeat: [2, 2] } },
    // The sea is drawn by the animated ocean (ocean.js)
    { match: /Natural/, hide: true },
    // the open ground between the sidewalks and the buildings: the same grey concrete (it was brown earth)
    { match: /Terrain.*Terrain/, upward: true, texture: 'assets/textures/sidewalk/paving_grey.jpg', size: [3.0, 3.09], color: '#fffaf2', brightness: 1.38, fx: 'wet', ground: 'plain', pbr: { normal: 0.7, detail: 'concrete034', repeat: [1.5, 3] }, zones: [MOSQUE_PAVING] },
  ],
  roofProps: true,
  // grass tufts on the lawns, around the camera only (grass.js; tools/prepare_grass.py:
  // « Grass Patches - Squares » by brandon_grey, dense 30 cm tufts some 70 cm wide)
  grass: {
    match: /vegetation/, density: 1.2, max: 150000, height: 0.3, radius: 16, step: 2,
    kinds: [0, 1, 2, 3].map((i) => `assets/plants/grass_patch_${i}.glb`),
  },
  plants: [
    {
      match: /vegetation|forest/,
      density: 1 / 120,
      max: 1200,
      outside: [MOSQUE_BOULEVARD, CORNICHE_LAWN, ...REALITY_ZONES],
      plants: [
        { url: 'assets/plants/palm_tree_tall.glb', height: 13, weight: 3 },
        { url: 'assets/plants/palm_tree_tall.glb', height: 5.5, weight: 2 },
        { url: 'assets/plants/urban_tree.glb', height: 10, weight: 2 },
      ],
    },
    {
      match: /vegetation/,
      density: 1 / 1500,
      inside: [CORNICHE_LAWN],
      outside: REALITY_ZONES,
      plants: [
        { url: 'assets/plants/palm_tree_tall.glb', height: 13, weight: 3 },
        { url: 'assets/plants/palm_tree_tall.glb', height: 5.5, weight: 1 },
      ],
    },
  ],
  treeZones: [
    { zone: MOSQUE_BOULEVARD_MEDIAN, trees: 'palm_small' },
    { zone: MOSQUE_BOULEVARD, trees: null },
  ],
};

// Available cities. Spawn points are (x, z); heights come from the ground.
// Map of the whole city drawn by tools/build_map.py (same coordinates as the tiles)
const CASABLANCA_MAP = {
  url: 'assets/map/',
  labels: [{ name: 'Mosquée Hassan II', x: 35.9, z: -396 }, { name: 'Twin Center', x: 86, z: 1975 }, { name: 'Préfecture de Police', x: 420, z: 2215 }],
};
// Hassan II mosque: Codex's ocean-front model with Claude's minaret after the
// user's AI model (tools/touche_claude/mosquee_ocean_v3/build.py, 2026-10-30;
// before: tools/build_mosquee_hassan2*.py, the Sketchfab scan assets/mosque.glb).
// Turned 180 deg in the game (user's choice): the decorated facade and the
// free-standing minaret toward the land (south, +z), the hall's centre where
// the previous hall stood; the sea-front railing is cut under the terrace.
const MOSQUE = {
  url: 'assets/mosquee_hassan2.glb',
  scale: 1,
  rotationY: Math.PI,
  anchor: { model: [0.5, 0, 46.5], world: [35.4, 0, -477.0] },
  keepDebris: true,
  retexture: [{ ...MOSQUE_PAVING, match: /Terrasse_dalle/, upward: true,
    wall: { color: new THREE.Color(0.59061885, 0.48514995, 0.32777810), roughness: 0.8 } }],
};
// Casablanca Twin Center, modeled by tools/build_twin_center.py on the
// towers' footprints (model origin = this ground point)
const TWIN_CENTER = {
  url: 'assets/twin_center.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [86, -0.02, 1990] },
  keepDebris: true, // window slabs and frieze float on the facades
};
// Office building south-west of the roundabout by the mosque, modeled by
// tools/build_roundabout_building.py from a photo, on its tile footprint
const ROUNDABOUT_BUILDING = {
  url: 'assets/roundabout_building.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [-78.95, -0.02, -133.45] },
  keepDebris: true, // moucharabieh panels and crowns stand off the walls
};
// Préfecture de Police, boulevard Zerktouni (tools/build_prefecture.py, from
// photos, on its OpenStreetMap footprint), with the fences of its block
const PREFECTURE = {
  url: 'assets/prefecture.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [426.0, -0.02, 2214.1] },
  keepDebris: true, // rosettes, crest, signs and railings stand off the walls
};
// Generated (Hi3D) models: their near white textures wash out under the full
// sky reflections; at 0.3 they look as in a neutral render of the model
const HI3D_REFLECTIONS = { materials: /^pbr_material$/, intensity: 0.3 };
// Corner building at boulevard Zerktouni / rue Brahim Roudani: the generated
// model (Hi3D) as delivered, full mesh and textures. Uniform scale; its
// corner on the party wall goes on the tile footprint's corner on the
// boulevard (the footprint is kept free in tools/zerktouni_blocks.json)
const CORNER_BUILDING = {
  url: 'assets/corner_building.glb',
  scale: 43,
  rotationY: 1.0263,
  anchor: { model: [-0.4392, -0.429, 0.274], world: [298.2, -0.05, 2114.2] },
  keepDebris: true, // awnings, signs and street lamps stand off the walls
  reflections: HI3D_REFLECTIONS,
};
// Melliber Appart Hotel, rue de Tiznit / boulevard Moulay Youssef, south-east
// of the mosque: the generated model (Hi3D) as delivered, full mesh and
// textures, on the block of its OpenStreetMap footprint (tools/osm/melliber.osm)
const HOTEL_MELLIBER = {
  url: 'assets/hotel_melliber.glb',
  scale: 55,
  rotationY: 3.5168,
  anchor: { model: [0, -0.2677, 0], world: [24.85, -0.05, -0.9] },
  keepDebris: true, // balcony rails and cornices stand off the walls
  reflections: HI3D_REFLECTIONS,
};
// Lycée Chaouki, boulevard Zerktouni (tools/build_lycee_chaouki.py, from
// photos and the aerial view; its entrance and gate from a generated model),
// on the tile footprint (kept free in tools/zerktouni_blocks.json)
const LYCEE_CHAOUKI = {
  url: 'assets/lycee_chaouki.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [522.5, -0.02, 2184.85] },
  keepDebris: true, // palms, railings, sills stand off the ground and walls
  reflections: HI3D_REFLECTIONS,
};
// Préfecture d'arrondissements de Casablanca-Anfa, against the north side of
// the Melliber hotel: the generated model (Hi3D) as delivered, less its side
// wall hidden by the hotel (tools/prepare_prefecture_anfa.py). In the hotel's
// frame: its corner (front, hotel side) on the hotel's north-west corner
const PREFECTURE_ANFA = {
  url: 'assets/prefecture_anfa.glb',
  scale: 36,
  rotationY: -1.1956,
  anchor: { model: [0.393, -0.298, 0.485], world: [-7.24, -0.05, -8.42] },
  keepDebris: true, // flag, signs, arcade pillars
  reflections: HI3D_REFLECTIONS,
};
// Building at the corner of rue de Regraga, south of boulevard Sidi Mohammed
// Ben Abdellah: the generated model (Hi3D) as delivered, full mesh and
// textures. Its street corner (balconies, arched door) on the city tiles'
// building corner, its long side along rue de Regraga
const IMMEUBLE_REGRAGA = {
  url: 'assets/immeuble_regraga.glb',
  // Keep the full original nearby; 12% hysteresis avoids flickering at the boundary.
  far: 'assets/immeuble_regraga_lod.glb',
  farDistance: 180,
  farHysteresis: 0.12,
  scale: 30,
  rotationY: -2.90,
  anchor: { model: [-0.3558, -0.3048, 0.4257], world: [-404.4, -0.05, 24.4] },
  keepDebris: true, // balcony rails, window frames
  reflections: HI3D_REFLECTIONS,
};
// Centre Hospitalier Régional Moulay Youssef, on its whole block south-east
// of the mosque (tools/build_hospital_moulay_youssef.py, after a picture of
// it): its block's city buildings and ground are replaced (replaceZoneFiles)
const HOSPITAL = {
  url: 'assets/hospital_moulay_youssef.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [48.0, 0.0, 282.5] },
  keepDebris: true, // dome ribs, flag, letters, railings
};
// Collège Idrissi, boulevard Moulay Youssef / rue de Tiznit, north of the
// hospital (tools/build_college_idrissi.py, after a picture of it): its
// block's city buildings and ground are replaced (replaceZoneFiles)
const COLLEGE_IDRISSI = {
  url: 'assets/college_idrissi.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [19.0, 0.0, 117.8] },
  keepDebris: true, // gate board, sign post, roof tanks
};
// Collège Ibno Hazm (El Hank, rue de Granville, south of the Anfa football
// ground): the Collège Idrissi's model with an old white wall and the
// picture's gate (tools/build_ibno_hazm.py)
const IBNO_HAZM = {
  url: 'assets/ibno_hazm.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [-1788.0, 0.0, -110.0] },
  keepDebris: true,
};
// The Observatoire régional beside it (same model: walled grounds, its gate on
// rue de Granville) and the sports grounds in front of them toward the
// corniche: padel, basketball and volleyball courts (tools/build_hank_courts.py)
// and football pitches (tools/build_pitches.py with tools/hank_pitches.json)
const OBSERVATOIRE = {
  url: 'assets/observatoire.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [-1784.7, 0.0, -169.0] },
  keepDebris: true,
};
// Annexe of the Préfecture d'arrondissements Casa-Anfa, north of the Atlantique
// Club: its front from the user's picture, its railed grounds (tools/build_annexe_casaanfa.py)
const ANNEXE_CASAANFA = { url: 'assets/annexe_casaanfa.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// Centre de Formation dans les Métiers de l'Hôtellerie et du Tourisme, rue de Sidi
// Bennour: the user's picture of its front (tools/build_cfmht.py)
const CFMHT = { url: 'assets/cfmht.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// The seafront garden north of the annexe Casa-Anfa (the user's satellite view
// and pictures, tools/build_hank_garden.py): its garden, stepped seats, public
// toilets, car park and playground on a promenade reaching out to a coast moved
// seaward (assets/map/shore.png and map.jpg there: tools/hank_garden_coast.py)
// The El Hank point round it (the user's second view and models, tools/build_hank_point.py):
// its bare earth inside the track, the track and its lamps, rocks along the sea, the
// cliff, the yellow lighthouse in its walled grounds, the street workout ground
const HANK_POINT = { url: 'assets/hank_point.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// The Cabestan's entrance on rue Ras El Hank (the user's picture, tools/build_cabestan.py):
// its corten gate, the « 100 » sign, the barrier, the planters, its palms and bamboo
const CABESTAN = { url: 'assets/cabestan.glb', matrix: [0.22723, 0.0, -0.97384, 0.0, 0.0, 1.0, 0.0, 0.0, 0.97384, 0.0, 0.22723, 0.0, -2036.01261, 0.0, -428.3353, 1.0], keepDebris: true };
// ...its frontage carried on along rue Ras El Hank and the corniche, two more gates,
// the car park and the corner garden (tools/build_cabestan_strip.py)
const CABESTAN_STRIP = { url: 'assets/cabestan_strip.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// The corniche south-west of it, as the user marked it (tools/place_corniche_sw.py): the Cascade,
// the seafront railing to the West.91 roundabout, the police station past it
const CORNICHE_SW = { url: 'assets/corniche_sw.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// Round the Cascade's place, the user's marks of 2026-10-31 (tools/touche_claude/cascade_amenagement):
// the lot across the corniche walled in (the cemetery's wall, the user's vegetal wall outside),
// a low white building on the sand behind the Cascade's entrance; palms on the lawn south-west (palmiers.props.json), the
// map's ground cut under the dunes' sand (zone.json)
const CASCADE_MUR = { url: 'assets/cascade_amenagement/mur_vegetal.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
const CASCADE_BATIMENT = { url: 'assets/cascade_amenagement/batiment_blanc.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// ...and its railing carried on past the police station along the sea, by the McDonald's,
// as the user drew it (tools/place_corniche_mcdo.py)
// Anfa Place sunk 12 m with its block on the sea side of the corniche, the user's marks of 2026-10-31
// (tools/touche_claude/anfa_place_enterre): the pit (floor, slope from the yellow circle, retaining
// walls, balustrades, the ramp of the red circle, the stairs at the entrance), the map's ground cut,
// what stands on its flat part let down (sink); the lot across the corniche walled in (vegetal wall)
const ANFA_ENTERRE = await (await fetch('assets/anfa_place_enterre/zone.json')).json();
// ...and the corniche there let down 2 m from the yellow circle to the red one (the user, 2026-10-31:
// « une petite pente aussi sur la route »): the map's ground and everything on it follow (src/groundWarp.js)
setGroundWarp(makeGroundWarp(await (await fetch('assets/anfa_place_enterre/route_pente.json')).json()));
// (the pit's walls along the road follow the dip in its build script)
const ANFA_FOSSE = { url: 'assets/anfa_place_enterre/fosse.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true, noWarp: true };
// The green line along the corniche (the user, 2026-10-31, after the reference board of the mall's
// street front): its balustrades replaced by a garden frontage (sidewalk, bollards, stone planter, hedge,
// lawn, bronze parapet), its palms and streetlights in extraProps (facade.props.json)
const ANFA_FACADE = { url: 'assets/anfa_place_enterre/facade_jardin.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true, noWarp: true };
const ANFA_MUR = { url: 'assets/anfa_place_enterre/mur_vegetal.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
const CORNICHE_MCDO = { url: 'assets/corniche_mcdo.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true,
  clearZones: ANFA_ENTERRE.mcdoClear };   // (the user's railing piece across the ramp's mouth)
// Sand dunes and a beach down under the sea from the railing past the Cascade to
// Anfa Place (tools/build_dunes_corniche.py; the sand of the Rügen scan)
// Friezes of the mosque's esplanade (the long band to the mediatheque, the V in
// front of the mosque, the rosette), drawn sharp and laid on the map's footpaths
// (tools/touche_claude/esplanade_hassan2/frises.py); its paving: MOSQUE_PAVING
const ESPLANADE_FRISES = { url: 'assets/esplanade_hassan2_frises.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// The user's marks around the mosque (2026-10-30, tools/touche_claude/zone_mosquee):
// the cemetery's wall round the large lot east of the mediatheque, set inside
// its sidewalks, two gates wide open, the Wydad graffiti three times each;
// and a lawn with the villa quarter's ficus west of the mediatheque
const MUR_LOT = { url: 'assets/zone_mosquee/mur_lot.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
const JARDIN_MOSQUEE = { url: 'assets/zone_mosquee/jardin.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true,
  retexture: [{ match: /jardin/, texture: ROAD + 'grass.jpg', size: [4, 4], layer: 2, pbr: { normal: 1, detail: 'grass004', repeat: [2, 2] } }] };
const DUNES_CORNICHE = { url: 'assets/dunes_corniche.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// The stone retaining wall of the user's picture run along the 60 m pieces the user
// placed in Godot, joined and rounded (tools/place_mur_soutenement.py)
const MUR_SOUTENEMENT = { url: 'assets/mur_soutenement_loop.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// The rocky bank of the user's picture run along the pieces the user placed in Godot,
// joined and rounded, its top a plateau (tools/place_talus.py)
const TALUS_MOUND = { url: 'assets/talus_mound.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// The roundabout by the Megarama, as the user's picture: « we CASA blanca », the flag,
// the roundabout sign; its grove of Washingtonias in extraProps (tools/build_rond_point_megarama.py)
const ROND_POINT_MEGARAMA = { url: 'assets/rond_point_megarama.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// The corner building by the Megarama roundabout (models8/immeuble_angle) bent along the
// sidewalk round the roundabout, as the user drew it (tools/bend_immeuble_angle.py)
const IMMEUBLE_ANGLE_COURBE = { url: 'assets/immeuble_angle_courbe.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// The tree-lined railing of the user's picture on the map's sidewalk, along the pieces the
// user placed in Godot (tools/place_garde_corps_arbres.py), on to Anfa Place's corner; its ficus in extraProps
const GARDE_CORPS_ARBRES = { url: 'assets/garde_corps_arbres_rue.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// The white wall from the Opera to the building before Val d'Anfa (the user, 2026-11-01: as the villas'
// wall of the Ain Diab corniche, white), glued to the Opera and to Codex's sawtooth hall set in it, the
// garden of California palms by the Megarama roundabout (tools/touche_claude/opera_val_anfa)
const OPERA_VAL_ANFA = await (await fetch('assets/opera_val_anfa/zone.json')).json();
const MUR_OPERA = { url: 'assets/opera_val_anfa/mur_jardin.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
const HALLE_DENTS = { url: OPERA_VAL_ANFA.hall.url, matrix: OPERA_VAL_ANFA.hall.matrix, keepDebris: true };
// The hotel Bellevue over the whole lot to the commissariat (the user, 2026-11-01): the hotel placed in
// Godot turned 90 degrees counter-clockwise (BELLEVUE.hotel: its matrix in place of the Godot one), white
// buildings like it to the commissariat, a second entrance by it (tools/touche_claude/bellevue_extension)
const BELLEVUE = await (await fetch('assets/bellevue_extension/zone.json')).json();
// (2026-11-09, l'utilisateur : l'Hôtel Nassa remplace l'extension blanche) : tools/hotel_nassa/build_v3.py, placé sur le lot
// (assets/custom_buildings/hotel_nassa_v3/place.json) ; l'ancienne extension : assets/bellevue_extension/extension.glb
const NASSA_PLACE = await (await fetch('assets/custom_buildings/hotel_nassa_v3/place.json')).json();
const BELLEVUE_EXT = ['hotel_nassa_v3_3d_v2', 'jardin'].map((k) => ({ url: `assets/custom_buildings/hotel_nassa_v3/${k}.glb`, matrix: NASSA_PLACE.matrix, keepDebris: true }));
// The Ain Diab corniche of the user's pictures along the road the user marked: promenade,
// lawns, lamps, railing, the villas' wall across (tools/build_corniche_ain_diab.py)
const CORNICHE_AIN_DIAB = { url: 'assets/corniche_ain_diab.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// its continuation around the corner to the hotel Bellevue (the user, 2026-11-01): the railing and the beach clubs
// along the coast, past it the promenade with the yellow cycle lane (same script, tools/corniche_ain_diab_sud_cfg.json)
const CORNICHE_AIN_DIAB_SUD = { url: 'assets/corniche_ain_diab_sud.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// the corniche from past the hotel Val d'Anfa to the Aksal mall, as the user's reference sheet (2026-11-02): lawns with date
// palms, the blue cycle lane, the paved promenade, its hedges, bollards, benches and white arch pergolas
// (tools/build_corniche_mall.py: 400 m pieces, each its own landmark)
const CORNICHE_MALL = (await (await fetch('assets/corniche_mall/zone.json')).json()).chunks
  .map((f) => ({ url: 'assets/corniche_mall/' + f, scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true }));   // (retexture: CITY.textures, set before createCity)
// A McDonald's on the block by the police station at Ain Diab's corner (the user's map, 2026-11-02): the model placed
// by the Cascade, turned square with the block; the corniche's green wall round it, its pergolas and benches, steel
// balls on the sidewalk, the block's little roads gone (tools/build_aindiab_mcdo.py)
const AINDIAB_MCDO_ZONE = await (await fetch('assets/aindiab_mcdo/zone.json')).json();
// The corniche road widened by one lane on its land side, Megarama roundabout -> Val d'Anfa (the user,
// 2026-11-03, tools/corniche_elargie/build_route.py): new asphalt, lane lines, curb and sidewalk pushed back
const CORNICHE_ELARGIE = [0, 1, 2, 3].map((k) => ({ url: `assets/corniche_elargie/route_${k}.glb`, scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true }));
// The coffee shop by the corniche (the user's sheet « Planche architecturale du café contemporain », 2026-11-03,
// tools/cafe_corniche: V3 method), against the Restaurant le row and the corniche's east end
const CAFE_CORNICHE = await (await fetch('assets/cafe_corniche/place.json')).json();
CAFE_CORNICHE.keepDebris = true;
// la rue latérale au pied de l'Opéra devenue trottoir, entre ses deux murs (tools/opera_rue_trottoir.py, 2026-11-09)
const OPERA_TROTTOIR = { url: 'assets/opera_rue_trottoir/trottoir.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// les creux entre le coffee shop et la rangée « Restaurant le » comblés, textures de la rangée (tools/cafe_corniche/comblement.py, 2026-11-09)
const CAFE_COMBLEMENT = { url: 'assets/cafe_corniche/comblement.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// L'îlot de l'Hôtel Azur derrière et à gauche de Bab Atlas jusqu'à la rue latérale (planche de l'utilisateur, 2026-11-08) :
// maison d'angle, ancien bâtiment en pierre, tour de l'hôtel et son enseigne, volumes rouge et beige (tools/azur_quartier)
const AZUR_QUARTIER = { url: 'assets/azur_quartier/azur_quartier.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// La villa de la planche de l'utilisateur à l'angle corniche / rue latérale (son palmier repère), mur d'enceinte blanc ;
// la même maison que celle à côté de Bab Atlas, collée à l'Opéra (sa borne repère) (tools/villa_corniche, 2026-11-08)
// La maison moderne blanche sur le sable (planche de l'utilisateur, son palmier repère) et le mur végétal de la Cascade
// sur ses 4 bornes (tools/maison_blanche, 2026-11-09)
const MAISON_BLANCHE = ['maison', 'mur_vegetal'].map((k) => ({ url: `assets/maison_blanche/${k}.glb`, scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true }));
// le café Les Vagues (à la place de l'immeuble de la tuile), le bâtiment bas Tío Paco, le mur végétal du trait jaune et
// le vieux mur blanc collé à Eurolux (tools/cafe_vagues, 2026-11-09)
const CAFE_VAGUES = ['cafe', 'tio_paco', 'mur_vegetal', 'mur_blanc'].map((k) => ({ url: `assets/cafe_vagues/${k}.glb`, scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true }));
// le bâtiment GO SLOW (le chantier GO DEEP de Codex renommé) et le mur végétal jusqu'à lui, sur la corniche vers le mall (tools/go_slow, 2026-11-11)
const GO_SLOW = ['go_slow', 'mur_vegetal'].map((k) => ({ url: `assets/go_slow/${k}.glb`, scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true }));
// l'hôtel et l'immeuble courbe de Codex, le mur méditerranéen affiné et la clôture végétalisée au sud-ouest du rond-point Val d'Anfa (tools/hotel_cloture, 2026-11-11)
const HOTEL_CLOTURE = ['hotel', 'immeuble', 'mur', 'cloture'].map((k) => ({ url: `assets/hotel_cloture/${k}.glb`, scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true }));
const VILLA_CORNICHE = ['villa', 'maison_opera', 'villa_kosakura'].map((k) => ({ url: `assets/villa_corniche/${k}.glb`, scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true }));
// The corniche's one white wall on its land side (the user, 2026-11-03: drawn on top views), along the sidewalks'
// back edge and into the side streets, glued to the buildings (tools/corniche_elargie/plan_mur.py, mur_check.mjs, build_mur.py)
// Mur blanc côté terre, du bout de la halle devant Megarama jusqu'à l'immeuble devant l'hôtel Val d'Anfa
// (false pour le retirer ; fichiers dans assets/corniche_elargie/mur_*.glb)
const MUR_CORNICHE_ON = true;
const MUR_CORNICHE = (MUR_CORNICHE_ON ? [0, 1, 2, 3] : []).map((k) => ({ url: `assets/corniche_elargie/mur_${k}.glb`, scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true }));
// The Megarama parking (the user, 2026-11-03, tools/corniche_elargie): asphalt, stalls, date palms
// (palmiers.props.json), the white wall along the road with its closed blue gate; low-poly parked cars and the
// user's 4 covered cars (« covered car » by Arrangemonk, CC BY 4.0). Megarama itself cut along the user's line
// (assets/godot/megarama.glb, tools/corniche_elargie/cut_megarama.py).
const PARKING_MEGARAMA = [
  { url: 'assets/parking_megarama/parking.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true },
  { url: 'assets/parking_megarama/voitures.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true },
];
const AINDIAB_MCDO = [
  { url: 'assets/aindiab_mcdo/site.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true },
  { url: AINDIAB_MCDO_ZONE.mcdonalds.url, matrix: AINDIAB_MCDO_ZONE.mcdonalds.matrix, keepDebris: true, hideNodes: ['baseplate'], shopWindows: true },
];
// its terrace, as the Anfa Place McDonald's (tools/build_mcdo_terrace.py, MCDO_SITE): over the block's lawn (+0.17 m)
{
  const site = await (await fetch('assets/aindiab_mcdo/terrasse_site.json')).json();
  AINDIAB_MCDO.push({ url: 'assets/aindiab_mcdo/terrasse.glb', scale: 1, anchor: { model: [0, 0, 0], world: [site.origin[0], 0.17, site.origin[1]] }, keepDebris: true });
  // (le prolongement aux parasols entre la haie et la promenade, tools/mcdo_terrasse2.py : retiré le 2026-11-09 à la
  // demande de l'utilisateur, cercle rouge ; à sa place le mur végétal avancé, tools/mcdo_aindiab_v3)
  // la terrasse à l'ouest du McDo : parasols et tables-bancs sur son damier (tools/mcdo_aindiab_v3/terrasse_gauche.py)
  AINDIAB_MCDO.push({ url: 'assets/aindiab_mcdo/terrasse_gauche.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true });
}
// la chaussée rendue près du commissariat d'Aïn Diab, la route continue (tools/mcdo_aindiab_v3/build_site.py ; retexturée comme les routes)
const AINDIAB_RACCORD = { url: 'assets/aindiab_mcdo/raccord.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
AINDIAB_MCDO.push(AINDIAB_RACCORD);
// its sand dunes and beach down to the sea, as by the Cascade (tools/build_dunes_mall.py, 400 m pieces)
const DUNES_MALL = (await (await fetch('assets/corniche_mall/dunes.json')).json()).chunks
  .map((f) => ({ url: 'assets/corniche_mall/' + f, scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true }));
const HANK_GARDEN = { url: 'assets/hank_garden.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
const HANK_COURTS = { url: 'assets/hank_courts.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true };
// (raised a little: over the lawn of tools/build_hank_courts.py)
const HANK_PITCHES = { url: 'assets/hank_pitches.glb', scale: 1, anchor: { model: [0, 0, 0], world: [0, 0.1, 0] }, keepDebris: true };
// Centre du Rein Moulay Youssef (white tower) and the cream building beside
// it, carried on to the corner of rue de Boukraa, in front of the hospital
// (tools/build_centre_rein.py, the picture's facades); the city buildings
// there are replaced (replaceZoneFiles)
const CENTRE_REIN = {
  url: 'assets/centre_rein.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [52.4, 0.0, 299.4] },
};
// Small public building on rue de Tiznit east of the Melliber hotel, and a
// blank wall over the hotel's east face above it, as on its picture
// (tools/build_annexe_melliber.py); the city buildings there are replaced
const ANNEXE_MELLIBER = {
  url: 'assets/annexe_melliber.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [55.8, 0.0, 5.1] },
  keepDebris: true, // railing, flag, sign
};
// Two office towers (red-framed glazed bays) and a small old house behind
// its yard wall on boulevard Sidi Mohamed Ben Abdellah, between boulevard
// Zerktouni and rue 9 (tools/build_trois_batiments.py, after a picture of
// them); the city buildings there are replaced (replaceZoneFiles)
const TROIS_BATIMENTS = {
  url: 'assets/trois_batiments.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [-518.7, 0.0, 55.6] },
  keepDebris: true, // dishes, notches, AC units
};
// Corner building at boulevard de la Corniche / rue 19, west of the Zerktouni
// crossing: stacked balconies and a glazed corner on its point, bordeaux and
// grey cladding and a curtain-wall bay on rue 19, a white block on both
// streets (tools/build_marina_corner.py, after a picture of it); the city
// buildings there are replaced (replaceZoneFiles), its palms in extraProps
const MARINA_CORNER = {
  url: 'assets/marina_corner.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [-649.2, 0.0, 69.3] },
  keepDebris: true, // billboards, planted bed, roof frame
};
// The row of buildings on boulevard de la Corniche from the corner building
// west (the map's Marina Center replaced), on both sides of rue du Cimetière: a blue glass office tower, a white
// streamline corner building with its café, loggias over building works
// behind a metal hoarding, a weathered building with big glazed bays, the
// HESTIA shop, and variants of them (tools/build_corniche_row.py, after a
// picture of the row); the city buildings there are replaced
const CORNICHE_ROW = {
  url: 'assets/corniche_row.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [-945.0, 0.0, 73.2] },
  keepDebris: true, // terrace furniture, hoarding posts, parking sign
};
// El Hank cemetery between the corniche and avenue Mehdi Ben Barka: its tall
// white wall all round, tombs and mausoleums over it, its palms in
// extraProps (tools/build_cemetery.py, after a picture of the wall)
const CEMETERY = {
  url: 'assets/cemetery.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [-1360.0, 0.0, 0.0] },
  keepDebris: true, // crosses, gate bars, shrubs
};
// El Hank pretreatment station: only its fence is seen from the street
// (black railings, a hedge behind, its gate on the corniche), its grounds
// closed to the traffic (tools/build_elhank_station.py); north of it the two
// street basketball courts with their torn chain-link fences
// (tools/build_elhank_courts.py, « Street Basketball Court » by Arsen
// Ismailov, CC BY 4.0)
const ELHANK_STATION = {
  url: 'assets/elhank_station.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [-1540.0, 0.0, -320.0] },
  keepDebris: true, // railings, posts, the name board
};
const ELHANK_COURTS = {
  url: 'assets/elhank_courts.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [-1618.41, 0.0, -415.76] },
  keepDebris: true, // chain-link, hoops, nets
};
// Corniche promenade from the mosque to the west roundabout, as on the
// satellite picture: paving, lawns, the blue cycle path, the wave pergolas
// and their benches (tools/build_promenade.py); its tall palms in extraProps
const PROMENADE = {
  url: 'assets/promenade.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [0, 0, 0] },
  keepDebris: true, // pergola slats, benches
};
// Football pitches south of the mosque, from the aerial photo
// (tools/build_pitches.py, in game coordinates)
const PITCHES = {
  url: 'assets/pitches.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [0, 0, 0] },
  keepDebris: true, // floodlight heads, rails
};
// Underpass of boulevard Zerktouni in front of the Mövenpick
// (tools/build_underpass.py): model in game coordinates; underpass.json gives
// the ground to cut out and the floor height for the traffic
const UNDERPASS = {
  url: 'assets/underpass.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [0, 0, 0] },
  keepDebris: true, // balustrade rails, ceiling lamps
};
// Trémie El Mouahidine (des Almohades) at the Hassan II Mosque roundabout
// (tools/build_underpass.py with tools/tremie_mosquee.json): its ramp in the
// middle of boulevard Sidi Mohammed Ben Abdellah, the tunnel under the
// roundabout and its light well
const TREMIE_MOSQUEE = {
  url: 'assets/tremie_mosquee.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [0, 0, 0] },
  keepDebris: true, // barrier, lamps
};
// Its second part, from the coastal boulevard east of the medina to near
// avenue des FAR (tools/tremie_almohades.json)
const TREMIE_ALMOHADES = { ...TREMIE_MOSQUEE, url: 'assets/tremie_almohades.glb' };
// Buildings of boulevard Zerktouni (and the boulevard of the video), rebuilt
// on the map footprints in the style of the video (tools/build_zone_buildings.py)
// (2026-11-09, etude_blocages_codex.md P2) les trois grands ensembles du centre (2 à 3,4 km) en morceaux de 700 m
// (tools/decoupe_ensembles.py) : chargés et passés en version de loin par morceau, plus en entier
const ENSEMBLE_PARTS = async (name) => (await (await fetch(`assets/${name}_parts/index.json`)).json()).parts
  .map((url) => ({ url, scale: 1, anchor: { model: [0, 0, 0], world: [0, 0, 0] }, keepDebris: true }));
const ZERKTOUNI_BUILDINGS = await ENSEMBLE_PARTS('zerktouni_buildings'); // balconies, parapets, roof tanks
// Downtown blocks rebuilt the same way, in the styles of the generated models
// of downtown buildings too (tools/centre_blocks.json)
const CENTRE_BUILDINGS = await ENSEMBLE_PARTS('centre_buildings'); // balconies, parapets, roof tanks
// Cafés and restaurants of the rebuilt boulevard, from OpenStreetMap: name
// signs, verandas and terraces with customers (tools/build_cafes.py)
const CAFES = await ENSEMBLE_PARTS('cafes'); // signs, parasols, cups
// Fuel stations: their names and paved lots (the stations themselves are
// instanced, see detailedZones; tools/place_stations.py)
const STATION_SIGNS = {
  url: 'assets/stations/signs.glb',
  scale: 1,
  anchor: { model: [0, 0, 0], world: [0, 0, 0] },
  keepDebris: true, // names float on the canopy bands
};
// Quartier des villas d'Anfa (villas, murs de jardin et leurs arbres) : retiré pour l'instant à la demande de
// l'utilisateur (2026-11-07) ; true pour le remettre (fichiers gardés dans assets/villas/anfa2/)
const VILLAS_ANFA = false;
const CITIES = {
  // The whole Casablanca model (20 x 20 km) split into 1 km tiles by
  // tools/tile_city.py and streamed around the player. Same coordinates as
  // casablancaMosque.
  casablancaFull: {
    tiles: 'assets/casablanca_tiles/tiles.json',
    map: CASABLANCA_MAP,
    loadRadius: 900,
    unloadRadius: 1400,
    playerSpawn: new THREE.Vector3(-37.5, 0, -88),
    carSpawn: new THREE.Vector3(-30.5, 0, -90),
    carYaw: -2.91,
    fogFar: 1400,
    ...CASABLANCA_LOOK,
    landmarks: [MOSQUE, ESPLANADE_FRISES, MUR_LOT, JARDIN_MOSQUEE, TWIN_CENTER, ROUNDABOUT_BUILDING, PREFECTURE, CORNER_BUILDING, HOTEL_MELLIBER, PREFECTURE_ANFA, LYCEE_CHAOUKI, IMMEUBLE_REGRAGA, HOSPITAL, COLLEGE_IDRISSI, CENTRE_REIN, ANNEXE_MELLIBER, TROIS_BATIMENTS, MARINA_CORNER, CORNICHE_ROW, CEMETERY, ELHANK_STATION, ELHANK_COURTS, IBNO_HAZM, OBSERVATOIRE, HANK_COURTS, HANK_PITCHES, ANNEXE_CASAANFA, CFMHT, HANK_GARDEN, HANK_POINT, CABESTAN, CABESTAN_STRIP, CORNICHE_SW, CASCADE_MUR, CASCADE_BATIMENT, CORNICHE_MCDO, ANFA_FOSSE, ANFA_FACADE, ANFA_MUR, MUR_OPERA, HALLE_DENTS, ...BELLEVUE_EXT, DUNES_CORNICHE, MUR_SOUTENEMENT, TALUS_MOUND, ROND_POINT_MEGARAMA, IMMEUBLE_ANGLE_COURBE, GARDE_CORPS_ARBRES, CORNICHE_AIN_DIAB, CORNICHE_AIN_DIAB_SUD, ...CORNICHE_MALL, ...DUNES_MALL, ...AINDIAB_MCDO, ...PARKING_MEGARAMA, ...CORNICHE_ELARGIE, ...MUR_CORNICHE, CAFE_CORNICHE, CAFE_COMBLEMENT, OPERA_TROTTOIR, AZUR_QUARTIER, ...VILLA_CORNICHE, ...MAISON_BLANCHE, ...CAFE_VAGUES, ...GO_SLOW, ...HOTEL_CLOTURE, PROMENADE, PITCHES, UNDERPASS, TREMIE_MOSQUEE, TREMIE_ALMOHADES, ...ZERKTOUNI_BUILDINGS, ...CENTRE_BUILDINGS, ...CAFES, STATION_SIGNS],
    // Trees placed by hand (yards, gardens), see tiles.js
    extraProps: ['assets/lycee_chaouki.props.json', 'assets/hospital_moulay_youssef.props.json', 'assets/college_idrissi.props.json', 'assets/promenade.props.json', 'assets/annexe_melliber.props.json', 'assets/marina_corner.props.json', 'assets/corniche_row.props.json', 'assets/cemetery.props.json', ...(VILLAS_ANFA ? ['assets/villas/anfa2/zone_villas.props.json'] : []), 'assets/ibno_hazm.props.json', 'assets/observatoire.props.json', 'assets/hank_courts.props.json', 'assets/annexe_casaanfa.props.json', 'assets/cfmht.props.json', 'assets/hank_garden.props.json', 'assets/hank_point.props.json', 'assets/cabestan_strip.props.json', 'assets/corniche_mcdo.props.json', 'assets/mur_soutenement_loop.props.json', 'assets/talus_mound.props.json', 'assets/rond_point_megarama.props.json', 'assets/corniche_ain_diab.props.json', 'assets/corniche_ain_diab_sud.props.json', 'assets/corniche_mall/palmiers.props.json', 'assets/aindiab_mcdo/haie.props.json', 'assets/median/moulay_youssef_palms.props.json', 'assets/zone_mosquee/jardin.props.json', 'assets/zone_mosquee/rangee_rue.props.json', 'assets/cascade_amenagement/palmiers.props.json', 'assets/anfa_place_enterre/facade.props.json', 'assets/garde_corps_arbres_rue.props.json', 'assets/opera_val_anfa/jardin.props.json', 'assets/parking_megarama/palmiers.props.json', 'assets/corniche_elargie/mobilier.props.json', 'assets/cafe_corniche/buissons.props.json', 'assets/azur_quartier/palmiers.props.json', 'assets/villa_corniche/villa.props.json', 'assets/corniche_elargie/washingtonia.props.json', 'assets/hotel_cloture/palmiers.props.json'],
    underpass: ['assets/underpass.json', 'assets/tremie_mosquee.json', 'assets/tremie_almohades.json'],
    // Surface lanes moved apart where an underpass runs in the middle
    // (boulevard Sidi Mohammed Ben Abdellah: the edge from the mosque's
    // roundabout, its ends, and the lane's offset from its middle line)
    laneOffsets: [
      { ends: [[-132, -168], [-356, -22]], offset: 11.5 },
      { ends: [[362, -412], [474, -474]], offset: 13 },
      { ends: [[825, -398], [948, -331]], offset: 13 },
      { ends: [[2313, 850], [2407, 867]], offset: 12 },
    ],
    // Tramway T1-T4: tracks, stations and trams (tools/build_tram.py, tools/prepare_tram.py)
    tram: { data: 'assets/tram.json', model: 'assets/tram.glb' },
    // Street trees along the boulevard of the video (tools/build_boulevard_zones.py)
    boulevard: 'assets/boulevard.json',
    // Neighborhoods rebuilt with detailed models (tools/place_buildings.py):
    // south of the corniche (zones in their files)
    // and the city's fuel stations (tools/place_stations.py)
    // (the Hong Kong slabs by the spawn, assets/buildings/hk/zone_slabs.json:
    // removed, the user's models from Godot stand there)
    // The villa quarter of Anfa (tools/plan_villa_rows.py: the user's villa scans, side by
    // side along every street, garden walls, ficus rows and LA palms; its map buildings replaced)
    detailedZones: ['assets/buildings/zone_medina.json', 'assets/stations/zone_stations.json', ...(VILLAS_ANFA ? ['assets/villas/anfa2/zone_villas.json'] : [])],
    // Zones whose map buildings are replaced by other models: here boulevard
    // Zerktouni, rebuilt on the map footprints (ZERKTOUNI_BUILDINGS)
    // Villa quarters (tools/plan_villa_zone.py, tools/build_villa_zone.py):
    // villas merged by 500 m cell, the map's buildings on their plots replaced
    // the villa quarter's continuous garden walls (tools/build_wall_runs.py)
    villaZones: VILLAS_ANFA ? ['assets/villas/anfa2/walls/walls_zone.json'] : [],
    replaceZoneFiles: ['assets/zerktouni_buildings.json', 'assets/centre_buildings.json', 'assets/hospital_moulay_youssef.json', 'assets/college_idrissi.json', 'assets/centre_rein.json', 'assets/annexe_melliber.json', 'assets/trois_batiments.json', 'assets/marina_corner.json', 'assets/corniche_row.json', 'assets/elhank_station.json', 'assets/elhank_courts.json', 'assets/ibno_hazm.json', 'assets/observatoire.json', 'assets/hank_courts.json', 'assets/annexe_casaanfa.json', 'assets/cfmht.json', 'assets/hank_garden.json', 'assets/hank_point.json', 'assets/cabestan.json', 'assets/cabestan_strip.json', 'assets/corniche_sw.json', 'assets/corniche_mcdo.json', 'assets/dunes_corniche.json', 'assets/mur_soutenement_loop.json', 'assets/mur_soutenement_loop_inside.json', 'assets/talus_mound.json', 'assets/rond_point_megarama.json', 'assets/immeuble_angle_courbe.json', 'assets/garde_corps_arbres_rue.json', 'assets/corniche_ain_diab.json', 'assets/corniche_ain_diab_sud.json', 'assets/corniche_mall/zone.json', 'assets/corniche_mall/dunes.json', 'assets/aindiab_mcdo/zone.json', 'assets/godot_clear.json', 'assets/mosquee_hassan2.json', 'assets/lycee_ibn_abdellah/zone.json', 'assets/immeuble_regraga.json', 'assets/cascade_amenagement/zone.json', 'assets/anfa_place_enterre/zone.json', 'assets/opera_val_anfa/zone.json', 'assets/parking_megarama/zone.json', 'assets/corniche_elargie/zone.json', 'assets/cafe_corniche/zone.json', 'assets/bellevue_extension/zone.json', 'assets/clubs_corniche/zone.json', 'assets/azur_quartier/zone.json', 'assets/villa_corniche/zone.json', 'assets/maison_blanche/zone.json', 'assets/cafe_vagues/zone.json', 'assets/go_slow/zone.json', 'assets/hotel_cloture/zone.json', 'assets/opera_rue_trottoir/zone.json', 'assets/maison_blanche/coupe_terrain.json', 'assets/corniche_elargie/arbres_zone.json'],
    roads: 'assets/roads.json',
    // Iron railing along the sea front (tools/build_railings.py)
    railings: 'assets/railings.json',
    // Planted medians of boulevard Sidi Mohammed Ben Abdellah (tools/build_median.py)
    // and boulevard Moulay Youssef, over the map's middle sidewalks
    // (and on to boulevard Zerktouni, and boulevard Moulay Youssef's:
    // tools/build_moulay_youssef_median.py, cut and clearProps for these)
    // Hassan II promenade: the two medians marked for removal are retired.
    median: ['assets/median/moulay_youssef.json'],
    // École Mohamed Ibn Abdellah: the generated model's building and planted
    // fence repeated over its block (tools/build_lycee_ibn_abdellah.py)
    school: { data: 'assets/lycee_ibn_abdellah/layout.json', kit: 'assets/lycee_ibn_abdellah/kit.glb' },
    replaceZones: [
      [-1112, -548, 172, 444],
      // Slabs by the mosque roundabout (tools/place_slabs.py)
      [[-194.5, -7.9], [-169.0, -36.7], [-162.5, -31.0], [-188.0, -2.2]],
      [[-158.6, -25.2], [-133.1, -54.0], [-126.6, -48.3], [-152.1, -19.5]],
      [[-123.4, -42.4], [-97.9, -71.1], [-91.4, -65.5], [-116.9, -36.7]],
      [[-88.6, -58.1], [-63.0, -86.8], [-56.5, -81.1], [-82.1, -52.4]],
    ],
  },
  // Around the Hassan II Mosque, cut from the same Casablanca model
  casablancaMosque: {
    url: 'assets/casablanca_mosque.glb',
    scale: 1,
    playerSpawn: new THREE.Vector3(-37.5, 0, -88),
    carSpawn: new THREE.Vector3(-30.5, 0, -90),
    carYaw: -2.91, // boulevard heading north to the mosque
    fogFar: 1400, // keep the 200 m minaret visible from afar
    map: CASABLANCA_MAP,
    ...CASABLANCA_LOOK,
    // Textured Hassan II Mosque, aligned on the map's minaret (ground 19.1 m)
    // and prayer hall; replaces the plain map buildings it covers
    landmarks: [MOSQUE],
  },
  // A 1.6 km district of Casablanca from OpenStreetMap data, cropped and
  // converted with Blender (roads draped on the terrain)
  casablanca: {
    url: 'assets/casablanca.glb',
    scale: 1,
    playerSpawn: new THREE.Vector3(-25, 0, 182),
    carSpawn: new THREE.Vector3(-34, 0, 180),
    carYaw: -2.98, // northbound carriageway of the boulevard
    ...CASABLANCA_LOOK,
  },
  // "CCity Building Set 1", modeled in centimeters
  ccity: {
    url: 'assets/city.glb',
    scale: 0.01,
    playerSpawn: new THREE.Vector3(-135, 0, -57),
    carSpawn: new THREE.Vector3(-139.6, 0, -55),
    carYaw: Math.PI, // right lane, heading north (-z) to the crossroads
  },
};
// ?city=<name> in the URL picks another city (development)
const CITY = CITIES[new URLSearchParams(location.search).get('city')] ?? CITIES.casablancaFull;
// ?spawn=x,z (CITY_DRIVE_SPAWN when launching): the player and the car start there
{
  const sp = new URLSearchParams(location.search).get('spawn')?.split(',').map(Number);
  if (sp?.length === 2 && sp.every(Number.isFinite)) {
    CITY.playerSpawn = new THREE.Vector3(sp[0], 0, sp[1]);
    CITY.carSpawn = new THREE.Vector3(sp[0] + 3, 0, sp[1]);
  }
}
// Models placed in Godot whose floors take the city's paving: the mediatheque's
// photographed forecourt (9 px/m, blurry) and star slabs get the esplanade's
// sharp paving, continuous with the ground (tools/touche_claude/esplanade_hassan2)
const GODOT_RETEXTURE = {
  'mediatheque_hassan_ii_3d_v2.glb': [{ ...MOSQUE_PAVING, match: /Parvis mosaique photographique|Dallage etoile/,
    wall: { color: new THREE.Color(0.62, 0.55, 0.45), roughness: 0.85 } }],
};
// Parts of models placed in Godot left out: the McDonald's model's white base plate, 6 km
// across at -0.18 m, under the whole map (it showed white where the map's ground is cut)
// Models placed in Godot whose windows show shop interiors (landmarkLook.js shopWindows)
const GODOT_SHOP_WINDOWS = new Set(['mcdonalds_cities_skylines_ii.glb']);
const GODOT_HIDE = {
  'mcdonalds_cities_skylines_ii.glb': ['baseplate'],
};
// Edits made in the Godot project (~/mygame, tools/sync_to_game.gd): map
// buildings hidden or moved there, landmarks moved, removed or added
const GODOT_EDITS = CITY.tiles
  ? await fetch('assets/godot/edits.json').then((r) => (r.ok ? r.json() : null)).catch(() => null)
  : null;
if (GODOT_EDITS) {
  const { landmarks = {}, added = [], hide = [], buildings = null } = GODOT_EDITS;
  CITY.landmarks = CITY.landmarks
    .filter((l) => !landmarks[l.url]?.removed)
    .map((l) => (landmarks[l.url]?.matrix ? { ...l, matrix: landmarks[l.url].matrix } : l))
    .map((l) => (landmarks[l.url]?.hideNodes ? { ...l, hideNodes: landmarks[l.url].hideNodes } : l));
  // (the Hi3D blocks redone sharp have their former light version for far away: assets/godot_far)
  // (pushed back 3.5 m for the corniche road widened by one lane, 2026-11-03: tools/corniche_elargie)
  const ROUTE_MOVES = (await fetch('assets/corniche_elargie/moves.json').then((r) => r.json()).catch(() => ({ moves: [] }))).moves;
  // (le commissariat d'Aïn Diab rapproché du McDo, rectangle bleu de l'utilisateur, 2026-11-09 : tools/mcdo_aindiab_v3)
  ROUTE_MOVES.push(...(await fetch('assets/aindiab_mcdo/moves.json').then((r) => r.json()).catch(() => ({ moves: [] }))).moves);
  const FAR = new Set(await fetch('assets/godot_far/index.json').then((r) => (r.ok ? r.json() : [])).catch(() => []));
  for (const a of added) {
    const file = a.url.split('/').pop();
    // (standing where the ground was let down: down with it, by url and position)
    const sunk = ANFA_ENTERRE.sinkModels.find((m) => m.url === a.url && Math.hypot(m.at[0] - a.matrix[12], m.at[1] - a.matrix[14]) < 0.5);
    if (sunk) { a.matrix = [...a.matrix]; a.matrix[13] -= sunk.depth; a.noWarp = true; }   // (in the pit: not the road's dip too)
    // (the hotel Bellevue turned over its lot, BELLEVUE above)
    if (a.url === BELLEVUE.hotel.url && Math.hypot(BELLEVUE.hotel.at[0] - a.matrix[12], BELLEVUE.hotel.at[1] - a.matrix[14]) < 0.5) a.matrix = BELLEVUE.hotel.matrix;
    // (pushed back with it for the corniche's sidewalk: the commissariat)
    for (const m of [...(BELLEVUE.moves ?? []), ...ROUTE_MOVES]) {
      if (a.url === m.url && Math.hypot(m.at[0] - a.matrix[12], m.at[1] - a.matrix[14]) < 1) { a.matrix = [...a.matrix]; a.matrix[12] += m.by[0]; a.matrix[14] += m.by[1]; }
    }
    CITY.landmarks.push({ url: a.url, matrix: a.matrix, keepDebris: true, ...(a.noWarp ? { noWarp: true } : {}), ...(FAR.has(file) ? { far: 'assets/godot_far/' + file } : {}),
      ...(GODOT_RETEXTURE[file] ? { retexture: GODOT_RETEXTURE[file] } : {}),
      ...(GODOT_HIDE[file] ? { hideNodes: GODOT_HIDE[file] } : {}),
      ...(GODOT_SHOP_WINDOWS.has(file) ? { shopWindows: true } : {}) });
  }
  // The moved buildings, as modeled in world coordinates, textured like the tiles
  if (buildings) CITY.landmarks.push({ url: buildings, matrix: null, keepDebris: true, retexture: CITY.textures });
  CITY.replaceZones = [...(CITY.replaceZones ?? []), ...hide];
}
// Optional generated LOD catalog: a missing catalog leaves original models intact.
const BUILDING_LODS = await fetch('assets/building_lods/index.json')
  .then((r) => r.ok ? r.json() : {}).catch(() => ({}));
applyBuildingLods(CITY.landmarks ?? [], BUILDING_LODS);

const PLAYER_SPAWN = CITY.playerSpawn;
const CAR_SPAWN = CITY.carSpawn;
const CAR_SPAWN_YAW = CITY.carYaw;

// No multisampling: the post-processing ends with SMAA
// (powerPreference: the system's high-performance GPU when it has two, e.g. NVIDIA / AMD next to Intel)
const renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance' });
// Info-log readbacks synchronise the driver even for successful shaders.
// Keep detailed shader diagnostics available explicitly while developing.
renderer.debug.checkShaderErrors = new URLSearchParams(location.search).get('shaderDebug') === '1';
// The GPU drawing the game, in the console and on game.gpu (Intel, NVIDIA, AMD; SwiftShader / llvmpipe =
// no GPU found: software rendering, very slow)
{
  const gl = renderer.getContext();
  const info = gl.getExtension('WEBGL_debug_renderer_info');
  const name = info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
  const software = /swiftshader|llvmpipe|software|microsoft basic render/i.test(name);
  globalThis.CITY_GPU = { name, software };
  console.log('GPU:', name, software ? '(software rendering: no GPU in use)' : '');
}
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
// Textures KTX2 (modèles passés par tools/glb_to_ktx2.py) : un seul chargeur pour tous les GLTFLoader du jeu,
// transcodées en BC7 / ASTC / ETC selon la carte graphique dans des fils à part, envoyées avec leurs mipmaps
{
  const ktx2 = new KTX2Loader().setTranscoderPath('vendor/three/addons/libs/basis/').setWorkerLimit(2).detectSupport(renderer);
  // modèles convertis (tools/ktx2_build.py) : la copie <nom>.k.glb est chargée à la place ; ?ktx2=0 pour comparer
  let converted = new Set();
  if (new URLSearchParams(location.search).get('ktx2') !== '0') {
    try { converted = new Set(await (await fetch('assets/ktx2_index.json')).json()); } catch { /* pas encore d'index */ }
  }
  const ktxUrl = (url) => {
    const key = String(url).replace(/^app:\/\/game\//, '').replace(/^\.?\//, '');
    return converted.has(key) ? String(url).replace(/\.glb$/, '.k.glb') : url;
  };
  const parse = GLTFLoader.prototype.parse;
  const imageLoaders = new WeakSet();
  // modèles chargés (liste pour tools/ktx2_build.py : game.loadedGlbs)
  const loaded = (globalThis.__loadedGlbs = new Set());
  const load = GLTFLoader.prototype.load;
  GLTFLoader.prototype.load = function (url, ...rest) { loaded.add(String(url)); return load.call(this, ktxUrl(url), ...rest); };
  GLTFLoader.prototype.parse = function (...args) {
    if (!this.ktx2Loader) this.setKTX2Loader(ktx2);
    if (!imageLoaders.has(this)) { this.register(backgroundImages); imageLoaders.add(this); }
    return parse.apply(this, args);
  };
}
renderer.setSize(innerWidth, innerHeight);
// first in the page: positioned (applyResolution), it stays under the HUD and the menus
document.body.prepend(renderer.domElement);

const hud = {
  hint: document.getElementById('hint'),
  speed: document.getElementById('speed'),
};
hud.hint.textContent = 'Chargement de la ville…';

const scene = new THREE.Scene();
// The scene itself never moves: otherwise recomputing its matrix every frame
// forces the update of everything in it, frozen objects included (freeze())
scene.matrixAutoUpdate = false;
const camera = new THREE.PerspectiveCamera(60, innerWidth / innerHeight, 0.1, Math.max(500, CITY.fogFar ?? 0));

// Reflections for the car paint, glass and city materials
// Sky, sun, image-based lighting and post-processing ("GTA V" look)
const graphics = new Graphics(renderer, scene, camera, { fogFar: CITY.fogFar ?? 1400 });
// Headlights of the player's car (always in the scene, so the number of
// lights never changes; off by day). (2026-11-09) Created here, with the effects' flash, BEFORE any shader is
// precompiled: the light counts are part of every lit shader's key, and the tiles, landmarks and traffic warmed
// with 0 spot / 0 point light were all compiled again at their first real draw (GetProgramiv stalls of
// 0.2-0.7 s on first visits, Chrome trace of the Megarama drive)
const headlights = [0, 1].map(() => {
  const l = new THREE.SpotLight('#fff2cc', 0, 60, 0.45, 0.45, 1.2);
  scene.add(l, l.target);
  return l;
});
scene.userData.flashLight = new THREE.PointLight('#ffc060', 0, 25, 1.5);
scene.add(scene.userData.flashLight);
const envMap = graphics.envMap;
const fog = scene.fog;

// A tile's or landmark's textures sent to the GPU one at a time, a frame drawn
// between them, before it is shown (all at its first draw stalled the game
// for half a second)
// Once on the GPU, the decoded pictures are freed (~900 MB in the renderer);
// textures of the model's source scene go too, they share the pictures.
// (A freed picture has width 0: never sent again, see textureFreed)
const uploaded = new WeakSet();
// compteurs du journal de performance (voir perfJournal) : envois de textures et leur temps
const perfCount = { texUploads: 0, texUploadMs: 0 };
// (geometry upload, see CITY.upload) one off-screen mesh drawn with each new geometry in turn
const uploadedGeometries = new WeakSet();
const uploadedInstances = new WeakSet();
const geometryProbeEmpty = new THREE.BufferGeometry();
const geometryProbe = new THREE.Mesh(geometryProbeEmpty, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, depthTest: false }));
const geometryInstanceProbe = new THREE.InstancedMesh(geometryProbeEmpty, geometryProbe.material, 1);
const geometryInstanceEmpty = geometryInstanceProbe.instanceMatrix;
geometryInstanceProbe.frustumCulled = false;
geometryInstanceProbe.visible = false;
geometryProbe.frustumCulled = false;
const geometryProbeScene = new THREE.Scene();
geometryProbeScene.add(geometryProbe);
geometryProbeScene.add(geometryInstanceProbe);
CITY.upload = async (root) => {
  const textures = new Set();
  for (const r of [root, ...getLandmarkSources(root).map((s) => s.scene)]) r?.traverse((o) => {
    if (!o.isMesh) return;
    for (const m of [].concat(o.material)) for (const v of Object.values(m)) if (v?.isTexture) textures.add(v);
  });
  for (const t of textures) {
    if (!t.image || uploaded.has(t) || textureFreed(t)) continue;
    uploaded.add(t);
    const tUp = performance.now();
    renderer.initTexture(t);
    perfCount.texUploads++; perfCount.texUploadMs += performance.now() - tUp;
    // the next texture after a frame has really been drawn: setTimeout(0) let
    // several 2048-4096 px uploads (+ mipmaps) pile into one frame on the GPU
    // (0.2-0.6 s hitches, 2026-11-02 drive). Hidden window: rAF doesn't run.
    await new Promise((resolve) => (document.hidden ? setTimeout(resolve, 0) : requestAnimationFrame(() => setTimeout(resolve, 0))));
  }
  // Cloned textures may share a bitmap: remember every alias's dimensions
  // before closing any image, then release each bitmap only once.
  for (const t of textures) rememberTextureSize(t);
  const closed = new Set();
  let releaseStart = performance.now();
  for (const t of textures) {
    if (typeof ImageBitmap !== 'undefined' && t.image instanceof ImageBitmap && renderer.properties.get(t).__webglTexture && !closed.has(t.image)) { closed.add(t.image); t.image.close(); }
    // KTX2 : les niveaux compressés libérés aussi une fois sur la carte graphique (textureFreed : userData.freed)
    else if (t.isCompressedTexture && renderer.properties.get(t).__webglTexture && !t.userData.freed) {
      t.userData.freed = true;
      for (const m of t.mipmaps ?? []) m.data = new Uint8Array(0);
    }
    if (performance.now() - releaseStart > 4) { await nextFrame(); releaseStart = performance.now(); }
  }
};

// A tile's or landmark's shaders compiled before it is shown, in parallel by the
// driver (KHR_parallel_shader_compile): compiled at the first draw instead, a
// new model stalled the frame 0.2-0.8 s (2026-11-02 drive mosque -> Val d'Anfa).
// The scene's lights/fog/shadows are used so the programs match the real draw.
// The game draws into the composer's render target, not the screen: compiled
// for the screen (srgb, tone mapped) the programs didn't match and were built
// again at the first draw. A render target is current while compiling.
// Then each program's first use (the driver finishes linking there, blocking),
// a few ms of them per frame, before the model is shown.
const nextFrame = () => new Promise((resolve) => (document.hidden ? setTimeout(resolve, 0) : requestAnimationFrame(() => setTimeout(resolve, 0))));
const compileTarget = new THREE.WebGLRenderTarget(1, 1);
const WARM_MS = 4;
let smashWarmed = 0;
const smashMaterials = new WeakSet();
CITY.precompile = async (root) => {
  // (2026-11-06 : essayé un shader à la fois -> pire, une seule compilation prend déjà > 100 ms sous ANGLE /
  // OpenGL ; le cache disque des shaders de Chromium (profil gardé, jeu réel) les rend rapides à la 2e partie)
  const previous = renderer.getRenderTarget();
  renderer.setRenderTarget(compileTarget);
  let compiling;
  // (the facade details' models, instanced and visible for the compile: see facadeWarmMeshes)
  const facadeWarm = new THREE.Group();
  for (const m of facadeWarmMeshes(root)) facadeWarm.add(m);
  // (and knock-over street furniture as it flies, plain meshes with the props' materials, smashables.js: that
  // variant compiled at the first car crash into a bench, ~0.1 s)
  for (; smashWarmed < smashables.length; smashWarmed++) for (const part of smashables[smashWarmed].parts ?? []) {
    const key = part.material;
    if (!part.geometry || !key || smashMaterials.has(key)) continue;
    smashMaterials.add(key);
    const mesh = new THREE.Mesh(part.geometry, part.material); mesh.castShadow = true; mesh.frustumCulled = false;
    facadeWarm.add(mesh);
  }
  if (facadeWarm.children.length) root.add(facadeWarm);
  // (2026-11-09) hidden parts compiled too (far levels of plants and buildings, pools): compileAsync skips them,
  // and they compiled when first shown while driving (date palms' far trunks, Phoenix crowns near Megarama)
  const unhidden = [];
  root.traverse((o) => { if (!o.visible && !o.isLight) { unhidden.push(o); o.visible = true; } });
  try { compiling = renderer.compileAsync(root, camera, scene); }
  catch (e) { console.warn('precompile', e); }
  finally {
    renderer.setRenderTarget(previous);
    // (compileAsync gathers the materials synchronously: everything put back at once, not shown meanwhile)
    root.remove(facadeWarm);
    for (const o of unhidden) o.visible = false;
  }
  await Promise.race([compiling?.catch((e) => console.warn('precompile', e)), new Promise((resolve) => setTimeout(resolve, 4000))]);
  // (2026-11-09) its geometry sent to the GPU too (after the merges: what will really be drawn), a few meshes per
  // frame: drawn once, tiny and off screen,
  // with a plain material. Left to its first real draw, a new building's bufferData took 70-130 ms in that frame
  // (CPU profile, Twin Center drive)
  {
    const meshes = [];
    const seen = new Set();
    if (root !== scene) root.traverse((o) => {   // (a tile, a landmark, the traffic: not the whole scene pass of warmViews)
      if (!o.isMesh || !o.geometry) return;
      if (o.isInstancedMesh) { if (!uploadedInstances.has(o)) meshes.push(o); }
      else if (!seen.has(o.geometry) && !uploadedGeometries.has(o.geometry)) { seen.add(o.geometry); meshes.push(o); }
    });
    let t0 = performance.now();
    for (const o of meshes) {
      uploadedGeometries.add(o.geometry);
      geometryProbe.visible = !o.isInstancedMesh;
      geometryInstanceProbe.visible = !!o.isInstancedMesh;
      if (o.isInstancedMesh) {
        uploadedInstances.add(o);
        geometryInstanceProbe.geometry = o.geometry;
        geometryInstanceProbe.instanceMatrix = o.instanceMatrix;
        geometryInstanceProbe.instanceColor = o.instanceColor;
        geometryInstanceProbe.count = Math.min(1, o.instanceMatrix.count);
      } else geometryProbe.geometry = o.geometry;
      const previous = renderer.getRenderTarget();
      renderer.setRenderTarget(compileTarget);
      try { renderer.render(geometryProbeScene, camera); } catch (e) { console.warn('geometry upload', e); }
      finally { renderer.setRenderTarget(previous); }
      if (performance.now() - t0 > 4) {
        await new Promise((resolve) => (document.hidden ? setTimeout(resolve, 0) : requestAnimationFrame(() => setTimeout(resolve, 0))));
        t0 = performance.now();
      }
    }
    geometryProbe.geometry = geometryProbeEmpty;
    geometryProbe.visible = true;
    geometryInstanceProbe.visible = false;
    geometryInstanceProbe.geometry = geometryProbeEmpty;
    geometryInstanceProbe.instanceMatrix = geometryInstanceEmpty;
    geometryInstanceProbe.instanceColor = null;
  }
  const materials = new Set();
  root.traverse((o) => { if (o.material) for (const m of [].concat(o.material)) if (m) materials.add(m); });
  let t0 = performance.now();
  for (const m of materials) {
    try { renderer.properties.get(m).currentProgram?.getUniforms(); } catch (e) { console.warn('prewarm', e); }
    if (performance.now() - t0 > WARM_MS) { await nextFrame(); t0 = performance.now(); }
  }
};

// the widened corniche's pieces retextured like the tiles (named as their meshes)
for (const d of [...CORNICHE_ELARGIE, PARKING_MEGARAMA[0], OPERA_TROTTOIR, AINDIAB_RACCORD]) d.retexture = CITY.textures;
// (2026-11-09, l'utilisateur : « le gazon doit avoir la même texture que le gazon du rond-point ») : les pelouses de la
// corniche, du McDo et du parking prennent la texture et le relief des pelouses des tuiles (celles des rond-points)
{
  const GAZON = { match: /cad_gazon|am_gazon|pk_pelouse/, texture: ROAD + 'grass.jpg', size: [4, 4], layer: 2, pbr: { normal: 1, detail: 'grass004', repeat: [2, 2] } };
  for (const d of [CORNICHE_AIN_DIAB, CORNICHE_AIN_DIAB_SUD, AINDIAB_MCDO[0]]) d.retexture = [GAZON, ...(d.retexture ?? [])];
  PARKING_MEGARAMA[0].retexture = [GAZON, ...PARKING_MEGARAMA[0].retexture];
}   // (and the parking's asphalt, lines, promenade)

let underpass = null;
async function createCity() {
  // Street middle lines, for the asphalt laid along the streets (retexture.js)
  if (CITY.roads) setStreets(await (await fetch(CITY.roads)).json());
  // Zones drawn as polygons (tools/place_buildings.py with a zones file) list
  // the map buildings they replace or lower
  for (const url of [...(CITY.detailedZones ?? []), ...(CITY.replaceZoneFiles ?? [])]) {
    const zone = await (await fetch(url)).json();
    if (zone.replace) CITY.replaceZones.push(...zone.replace);
    if (zone.lower) (CITY.lowerZones ??= []).push(...zone.lower.zones.map((z) => ({ zone: z, height: zone.lower.height })));
    // A landmark with its own ground over the block: city ground cut out,
    // its streets closed to the traffic
    if (zone.cut) CITY.cutZones = [...(CITY.cutZones ?? []), ...zone.cut];
    if (zone.cutMarkings) CITY.cutZones = [...(CITY.cutZones ?? []), ...zone.cutMarkings.map((poly) => Object.assign([...poly], { markingsOnly: true }))];
    if (zone.closedRoads) CITY.closedRoads = [...(CITY.closedRoads ?? []), ...zone.closedRoads];
    // ground let down there: the map's buildings and the models placed in Godot go down with it
    if (zone.sink) CITY.sinkZones = [...(CITY.sinkZones ?? []), ...zone.sink];
    if (zone.clearProps) CITY.clearPropZones = [...(CITY.clearPropZones ?? []), ...zone.clearProps];
    // everything placed before goes there: villa houses, garden walls, placed trees (godot_clear.json)
    if (zone.clear) CITY.clearZones = [...(CITY.clearZones ?? []), ...zone.clear];
    // only the trees go there (round the user's fences): the placed ones and the map's street trees
    if (zone.clearTrees) {
      CITY.clearTreeZones = [...(CITY.clearTreeZones ?? []), ...zone.clearTrees];
      CITY.treeZones = [...(CITY.treeZones ?? []), ...zone.clearTrees.map((poly) => ({ zone: poly, trees: null }))];
    }
    // (2026-11-09) seulement les arbres de la carte (arbres de rue, plantes des pelouses), sans retirer les bâtiments
    if (zone.noStreetTrees) {
      CITY.treeZones = [...(CITY.treeZones ?? []), ...zone.noStreetTrees.map((poly) => ({ zone: poly, trees: null }))];
      CITY.plants = (CITY.plants ?? []).map((p) => ({ ...p, outside: [...(p.outside ?? []), ...zone.noStreetTrees] }));
    }
    // a quarter with its own trees: the map's street trees and the plants scattered on its lawns gone
    if (zone.noTrees) {
      for (const poly of zone.replace) {
        CITY.treeZones = [...(CITY.treeZones ?? []), { zone: poly, trees: null }];
        CITY.plants = (CITY.plants ?? []).map((p) => ({ ...p, outside: [...(p.outside ?? []), poly] }));
      }
    }
  }
  for (const url of CITY.villaZones ?? []) {
    const zone = await (await fetch(url)).json();
    CITY.replaceZones.push(...zone.replace);
    // (noCover: the detailed buildings along them stay, see underLandmark)
    for (const c of zone.cells) CITY.landmarks.push({ url: c.url, scale: 1, anchor: { model: [0, 0, 0], world: c.world }, keepDebris: true, noCover: true, clearZones: CITY.clearZones });
    CITY.extraProps = [...(CITY.extraProps ?? []), zone.props];
  }
  // Medians laid over the map's sidewalks: those cut out under them, the
  // street props standing there removed
  for (const url of CITY.median ?? []) {
    const data = await (await fetch(url)).json();
    if (data.cut) CITY.cutZones = [...(CITY.cutZones ?? []), ...data.cut];
    if (data.clearProps) CITY.clearPropZones = [...(CITY.clearPropZones ?? []), ...data.clearProps];
  }
  if (CITY.boulevard) {
    const data = await (await fetch(CITY.boulevard)).json();
    CITY.treeZones = [...(CITY.treeZones ?? []), ...data.treeZones];
  }
  if (CITY.underpass) {
    const list = await Promise.all([CITY.underpass].flat().map(async (url) => (await fetch(url)).json()));
    for (const data of list) CITY.cutZones = [...(CITY.cutZones ?? []), ...data.cut];
    underpass = new Underpasses(list.map((data) => new Underpass(data)));
  }
  if (!CITY.tiles) return loadCity(scene, CITY.url, CITY);
  const tiled = new TiledCity(scene, CITY);
  await tiled.init();
  await tiled.loadAround(CITY.playerSpawn);
  return tiled;
}

const CAR_TRIAL = new URLSearchParams(location.search).get('voiture');
const [city, carModel, characterModel] = await Promise.all([
  createCity(),
  // la voiture du joueur : Mercedes-Benz 190E 2.5-16 Evolution II (1990), ajoutée comme voiture principale.
  // Fallbacks : S600 lite, S600, BMW M8, puis voiture procédurale intégrée.
  // ?voiture=<glb> (essais, tools/diagnostics/shot_car.mjs) : un autre modèle comme voiture du joueur
  (CAR_TRIAL ? loadCarModel(CAR_TRIAL, envMap, { finish: { paint: ['body_paint'], glass: ['Window_Glass'] } })
    : loadCarModel('assets/cars/mercedes_190e_evo2.glb', envMap, { length: 4.44 }))
    .catch((err) => { console.warn('mercedes_190e_evo2.glb', err); return loadCarModel('assets/cars/mercedes_s600_lite.glb', envMap, { length: 5.11, finish: { paint: ['body_paint'], glass: ['Window_Glass'] } }); })
    .catch((err) => { console.warn('mercedes_s600_lite.glb', err); return loadCarModel('assets/cars/mercedes_s600.glb', envMap, { length: 5.11, finish: { paint: ['Paint'], glass: ['Window_Glass'], rubber: ['Tire', 'Rubber'] } }); })
    .catch((err) => { console.warn('mercedes_s600.glb', err); return loadCarModel('assets/cars/bmw_m8.glb', envMap, { length: 5.08, finish: BMW_M8_FINISH }); })
    .catch((err) => {
      console.warn('assets/cars/bmw_m8.glb could not be loaded, using the built-in car', err);
      return buildCarModel(envMap);
    }),
  // Personnage remplacé par le modèle Viggle "Football Fan" (.vsplat) via Viggle Splat Engine.
  // Les motions du personnage principal sont conservées fonctionnellement (idle/walk/run/jump).
  // Fallback sur l'ancien modèle GLB si le chargement Viggle échoue.
  (async () => {
    const legacy = () => loadCharacterModel('assets/characters/morocco/morocco.glb', { height: 1.8, embeddedLocomotion: true })
      .catch((err) => { console.warn('morocco.glb', err); return loadCharacterModel('assets/characters/morocco/morocco_v3.glb', { height: 1.8, embeddedLocomotion: true }); })
      .catch((err) => {
        console.warn('Morocco character could not be loaded, using the previous character', err);
        return loadCharacterModel('assets/characters/cyberpunk.glb', { height: 1.78, armsDown: 8,
          motions: { url: 'assets/characters/walkrun_and_idle.glb', walk: 'Armature|Walk', run: 'Armature|Run', walkSpeed: 3, runSpeed: 7.5 } })
          .catch((fallbackError) => { console.warn('Character fallback', fallbackError); return null; });
      });
    try {
      const viggle = await ViggleSplatPlayer.create();
      // Dummy Three.js rig/group pour conserver la logique du joueur (physique, collisions, états)
      return { root: new THREE.Group(), rig: createViggleDummyRig(1.8), viggle, height: 1.8 };
    } catch (err) {
      console.warn('Viggle character could not be loaded, using legacy character', err);
      return legacy();
    }
  })(),
]);
const vigglePlayer = characterModel?.viggle ?? null;
const world = city.collider;
const landmarkVisibility = new LandmarkVisibility(city.landmarks ?? []);

const input = new Input(renderer.domElement);
const mapUI = CITY.map ? await new MapUI(CITY.map).load() : null;
const ocean = CITY.map ? new Ocean(scene, CITY.map) : null;
if (ocean && underpass) {
  // no sea under the underpasses' cuttings (the ground has holes there)
  underpass.list.slice(0, 3).forEach((u, i) => {
    const [x0, x1, z0, z1] = u.bounds;
    ocean.uniforms[['uHole', 'uHole2', 'uHole3'][i]].value.set(x0, z0, x1, z1);
  });
}
// the sea let down under the Ain Diab beach clubs' low beach (tools/build_corniche_ain_diab.py), both stretches
// (tools/merge_sea_drops.py: the ocean takes one)
ocean?.addDrop('assets/corniche_ain_diab_mer.sea.json').catch((e) => console.warn('sea drop', e));
ocean?.addDry('assets/anfa_place_enterre/dry.json').catch((e) => console.warn('sea dry', e));
await loadPedestrianAppearance();
const crowd = new Crowd(scene, world, { count: 70 });
const grass = CITY.grass && city.loaded ? await new GrassField(scene, CITY.grass).load() : null;
// (the detailed buildings under a landmark are left out: models placed in Godot there)
const landmarkRay = new THREE.Ray(new THREE.Vector3(), new THREE.Vector3(0, -1, 0));
const underLandmark = (x, z) => (city.landmarks ?? []).some((l) => {
  if (!l.bvh || l.def?.noCover || x < l.bounds.min.x || x > l.bounds.max.x || z < l.bounds.min.z || z > l.bounds.max.z) return false;
  landmarkRay.origin.set(x, 1e4, z);
  return l.bvh.raycastFirst(landmarkRay, THREE.DoubleSide) !== null;
});
const clearBuildingZones = new PolygonIndex(CITY.clearZones);
const inClear = (x, z) => clearBuildingZones.contains(x, z);
const detailed = await Promise.all((CITY.detailedZones ?? []).map((url) => new DetailedBuildings(scene, url).load(envMap, (x, z) => underLandmark(x, z) || inClear(x, z))));
// (their textures sent to the GPU now, while loading: at first sight of a quarter
// they all went at once, a 0.4 s stall)
for (const d of detailed) for (const g of d.groups) for (const lod of g.lods) for (const inst of lod) await CITY.upload(inst);
for (const d of detailed) world.add?.(d.part);
const railings = CITY.railings ? await new Railings(scene).load(CITY.railings, envMap) : null;
if (railings) world.add?.(railings.part);
const median = CITY.median ? await new Median(scene).load(CITY.median, 'assets/median/median_kit.glb', { envMap, reflections: HI3D_REFLECTIONS.intensity }) : null;
if (median) {
  world.add?.(median.part);
  if(grass)await grass.addSurfaces([median.lawn]);
}
const school = CITY.school ? await new KitLayout(scene).load(CITY.school.data, CITY.school.kit, { reflections: HI3D_REFLECTIONS.intensity }) : null;
if (school) world.add?.(school.part);
const trams = CITY.tram ? await new Trams(scene).load(CITY.tram.data, CITY.tram.model, envMap) : null;
if (trams) world.add?.(trams.part);
// (export vers Unreal, tools/unreal/page_export.js : les systèmes construits au chargement, hors tuiles et repères)
globalThis.__exportables = { detailed, railings, median, school };
// Upload the detailed buildings' textures now, not when they first come into
// view (4096 px textures would freeze the game for a moment)
for (const d of detailed) {
  for (const g of d.groups) {
    for (const inst of g.lods.flat()) {
      const m = inst.material;
      for (const t of [m.map, m.normalMap, m.roughnessMap, m.metalnessMap, m.aoMap]) if (t) renderer.initTexture(t);
    }
  }
}
// Road traffic on the network built by tools/build_roads.py
const traffic = CITY.roads
  ? await new Traffic(scene, city, envMap).load(CITY.roads, [
    // (2026-11-10) versions légères, moins de 1 Mo chacune (tools/voiture_legere, réglages dans voitures/*.json) ;
    // les originales restent dans assets/
    'assets/car_lite.glb',
    'assets/traffic/aventador_lite.glb',
    // le petit taxi rouge de Casablanca : Dacia Logan (romanian_guy_0069, CC BY 4.0) repeinte, galerie et enseigne,
    // tools/taxi_marocain/logan_taxi.py ; garde sa peinture
    // poids 3,5 sur 12,5 (avec le grand taxi ; 7 autres familles à 1) : un peu moins de trois voitures sur dix
    { urls: ['assets/traffic/petit_taxi_lite.glb'], keepColors: true, weight: 3.5 },
    // le grand taxi blanc à damiers turquoise (Dacia Lodgy, modèle IA de l'utilisateur repris par tools/taxi_blanc) :
    // poids 2 ; avec le petit taxi, à peu près un taxi sur deux voitures
    { urls: ['assets/traffic/grand_taxi_lite.glb'], keepColors: true, weight: 2 },
    // la Mercedes de Codex (tools/mercedes_jeu, logos retirés) : la Classe S W140, version légère (tools/s600_lite)
    // (2026-11-11) circulation : S600 à 4 niveaux de détail (tools/voiture_legere/voitures/mercedes_s600_trafic.json) ;
    // la voiture du joueur est maintenant la Mercedes 190E Evo II (assets/cars/mercedes_190e_evo2.glb)
    { urls: ['assets/cars/mercedes_s600_trafic.glb'], keepColors: true },
    // voitures de l'utilisateur (2026-11-09, tools/voitures_jeu/prepare.py : logos et plaques retirés) : Tesla Model S,
    // Ferrari FF, Lamborghini Gallardo (amogusstrikesback2, Sketchfab ; extraites d'Asphalt 8, intégrées à sa demande),
    // (Ford Fusion retirée le 2026-11-10) Ford Fusion (ActsOfDoge, Sketchfab, licence Standard)
    ...['tesla_model_s', 'ferrari_ff', 'lamborghini_gallardo'].map((n) => ({ urls: [`assets/cars/${n}_lite.glb`], keepColors: true })),
    // (2026-11-10, l'utilisateur) retirées de la circulation : Jigouli GTA, Mercedes A45, Honda Civic, les deux packs
    // low-poly (39 + 4) et les 4 Jigouli soviétiques ; fichiers gardés dans assets/ (parking Megarama : voitures.glb)
  ], CITY.closedRoads ?? []).catch((err) => {
    console.warn('traffic disabled', err);
    return null;
  })
  : null;
if (traffic) {
  // shaders et textures de tous les modèles de voitures prêts avant le départ (voir Traffic.warmGroup)
  const warm = traffic.warmGroup();
  await CITY.precompile(warm);
  await CITY.upload(warm);
  // (2026-11-09, etude_blocages_codex.md §5 / P1) un vrai dessin hors écran, dans la scène et avec ses ombres : les
  // géométries des voitures (proches et lointaines) partent sur la carte graphique et les variantes d'ombre se
  // compilent pendant le chargement, plus à la première voiture de chaque modèle en pleine partie
  {
    warm.traverse((o) => { o.frustumCulled = false; });
    scene.add(warm);
    const previous = renderer.getRenderTarget();
    const t0 = performance.now();
    renderer.setRenderTarget(compileTarget);
    try { renderer.render(scene, camera); } catch (e) { console.warn('prewarm draw', e); }
    finally { renderer.setRenderTarget(previous); scene.remove(warm); }
    console.info('[prewarm] traffic draw', Math.round(performance.now() - t0), 'ms');
  }
  traffic.underpass = underpass;
  for (const { ends, offset } of CITY.laneOffsets ?? []) traffic.setLaneOffset(ends, offset);
}
const followCam = new FollowCamera(camera, world);

const player = new Player(scene, characterModel);
const homeCar = new Car(scene, carModel);
let car = homeCar;          // the car the player drives, or last drove
const vehicles = [homeCar]; // physics cars: the player's, taken ones, police

// --- Gameplay: money, wanted level, missions, weapons -----------------------------------
// After OVERDRIVE CITY (MIT, Copyright (c) 2026 appleweiping,
// github.com/appleweiping/overdrive-city), adapted to this city and cars.
const ABANDONED_MAX = 6;     // taken cars left around
const START_HOUR = 15;       // time of day
const HOURS_PER_SECOND = 0;  // time stands still (1 / 60: one game hour per real minute)
const CAR_ACTIVE = 350;      // m: cars farther away are frozen
const DEATH_TAX = 0.3;
const BUST_TAX = 0.2;
const storage = {
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, value) { try { localStorage.setItem(key, value); } catch { /* private mode */ } },
};
const isPlayer = (source) => typeof source === 'string' && source.startsWith('player');

const effects = new Effects(scene);
const smash = new Smashables(scene, world);
const HUBCAP = { geometry: new THREE.CylinderGeometry(1, 1, 0.05, 18).rotateZ(Math.PI / 2), material: new THREE.MeshStandardMaterial({ color: '#c9ccd0', metalness: 0.9, roughness: 0.3 }) };
const audio = new AudioSys();
const gameHud = new HUD();
const weather = new Weather(scene, world, graphics, audio, effects);
weather.onChange = (name) => gameHud.toast({ clear: 'Le ciel se dégage', after: 'Il vient de pleuvoir', rain: 'Il commence à pleuvoir', storm: 'Un orage approche' }[name]);
let mode = 'foot'; // 'foot' | 'car'
let state = 'play'; // 'play' | 'dead'
const vehicleEntry = new VehicleEntry({player,world,audio,onComplete:finishCarEntry,onCancel:()=>gameHud.toast('Entrée annulée')});
let deadT = 0;
let best = Number(storage.get('citydrive_best') ?? 0);
let hurtCooldown = 0;
let hours = START_HOUR;

function updateHeadlights(night) {
  // Smashed in when the car is badly damaged
  const on = mode === 'car' && !car.wrecked && car.hp > car.maxHp * 0.4 && night > 0.3;
  const f = car.forward;
  const l = car.left;
  for (const [i, h] of headlights.entries()) {
    const s = i ? 0.65 : -0.65;
    h.intensity = on ? 120 * night : 0;
    h.position.set(car.position.x + f.x * (car.halfLength - 0.2) + l.x * s, car.position.y + 0.75, car.position.z + f.z * (car.halfLength - 0.2) + l.z * s);
    h.target.position.set(h.position.x + f.x * 25, car.position.y, h.position.z + f.z * 25);
  }
}

const game = {
  scene, camera, world, crowd, traffic, effects, audio, hud: gameHud, vehicles, player,
  cash: 0,
  pendingCash: 0,
  get car() { return car; },
  get driving() { return mode === 'car'; },
  focus: () => (mode === 'car' ? car.position : player.position),
  focusVelocity: () => (mode === 'car'
    ? { x: car.vel.x, z: car.vel.y }
    : { x: player.moveDir.x * player.speed, z: player.moveDir.y * player.speed }),
  playerSpeed: () => player.speed,
  groundAt: (x, z, y = game.focus().y) => world.groundHeight(x, y, z, 5),
  isNight: () => graphics.night > 0.5,
  addCash(v) {
    game.cash += v;
    if (v > 0) audio.cash();
  },
  carOf: (trafficCar) => trafficCar.physics ?? null,
  makePoliceCar,
  makeMissionCar,
  joinChase,
  patrolLook: traffic && {
    model: traffic.families[0][0], // the CLS
    color: POLICE_WHITE,
    decorate: (group, model) => { group.lightBar = addLightBar(group, modelHeight(model)); },
  },
  removeCar,
  onBusted,
  onWasted,
  onPersonHit,
  damageCar,
  damageTraffic,
  recoil: (k) => { followCam.kick(k); },
  aimDirection: (out) => followCam.direction(out),
};
game.police = new Police(game);
game.missions = new Missions(game);
game.weapons = new Weapons(game);
game.felony = new Felony(game);
const { police, missions, weapons, felony } = game;
crowd.onCarScare = () => felony.note(FELONY.SCARE);

crowd.onDown = (h, source) => {
  effects.poof(h.pos.x, h.pos.y, h.pos.z);
  crowd.panic(h.pos, 25);
  if (isPlayer(source)) police.addHeat(h.kind === 'cop' ? 22 : 13);
  missions.onEvent('personDown', { person: h, source });
};

// An armed character fires at the player
crowd.onShoot = (h, d) => {
  const t = game.focus();
  const fx = Math.sin(h.yaw);
  const fz = Math.cos(h.yaw);
  const mx = h.pos.x + fx * 0.75 - fz * 0.2;
  const my = h.pos.y + 1.42;
  const mz = h.pos.z + fz * 0.75 + fx * 0.2;
  const speed = mode === 'car' ? Math.abs(car.speed) : player.speed;
  const hit = Math.random() < Math.max(0.08, 0.75 - d * 0.02 - speed * 0.04);
  const miss = hit ? 0 : 1.5;
  effects.tracer(mx, my, mz, t.x + (Math.random() - 0.5) * miss * 2, t.y + 1.1 + (Math.random() - 0.5) * miss, t.z + (Math.random() - 0.5) * miss * 2);
  effects.muzzle(mx, my, mz);
  audio.shot('pistol', Math.min(1, 18 / (d + 4)));
  crowd.panic(h.pos, 26);
  if (!hit) return;
  if (mode === 'car') {
    damageCar(car, 6, 'npc');
    hurtPlayer(1.5);
  } else {
    hurtPlayer(h.kind === 'cop' ? 7 : 9);
  }
};

// A hubcap flies off the wheel closest to the hit
function loseHubcap(v) {
  const fx = Math.sin(v.yaw);
  const fz = Math.cos(v.yaw);
  const lx = Math.cos(v.yaw);
  const lz = -Math.sin(v.yaw);
  const w = v.wheels.reduce((a, b) => {
    const pa = (a.x * lx + (a.z + v.cgZ) * fx) * v.impactDir.x + (a.x * lz + (a.z + v.cgZ) * fz) * v.impactDir.y;
    const pb = (b.x * lx + (b.z + v.cgZ) * fx) * v.impactDir.x + (b.x * lz + (b.z + v.cgZ) * fz) * v.impactDir.y;
    return pb > pa ? b : a;
  });
  v.hubcaps = (v.hubcaps ?? 4) - 1;
  const m = new THREE.Mesh(HUBCAP.geometry, HUBCAP.material);
  m.scale.set(1, v.wheelRadius * 0.7, v.wheelRadius * 0.7);
  m.castShadow = true;
  const z = w.z + v.cgZ;
  m.position.set(v.position.x + lx * w.x + fx * z, v.position.y + v.wheelRadius, v.position.z + lz * w.x + fz * z);
  m.rotation.y = v.yaw;
  scene.add(m);
  const out = Math.sign(w.x) * 3;
  smash.throwMesh(m, v.vel.x * 0.6 + lx * out, 2.5, v.vel.y * 0.6 + lz * out);
}

function hurtPlayer(amount) {
  if (state !== 'play') return;
  player.hp -= amount;
  gameHud.hurtFlash();
  if (player.hp <= 0) onWasted();
}

// Hit by the player's weapon
function onPersonHit(h, dmg, point) {
  gameHud.hitMarker?.();
  if (h.kind === 'cop' && police.stars === 0) police.addHeat(10);
  effects.sparks(point.x, point.y, point.z, 2);
  crowd.damage(h, dmg, 'player', player.position);
  missions.onEvent('shotPerson', { person: h });
}

// The player's car takes no damage (the user, 2026-10-31: always at 100)
const CAR_INVULNERABLE = true;
const CRASH_SOUND = 4;   // m/s of closing speed above which its crashes still sound

function damageCar(v, dmg, source) {
  if (v.wrecked) return;
  if (CAR_INVULNERABLE && v === car) { v.hp = v.maxHp; return; }
  if (v.police && isPlayer(source) && police.stars === 0) police.addHeat(10);
  v.hp -= dmg;
  v.lastHit = source;
  if (v === car && mode === 'car') missions.onEvent('carDamaged', {});
  if (v.hp <= 0) explode(v, source);
}

function damageTraffic(tc, dmg) {
  tc.hp -= dmg;
  tc.hit = 3;
  if (tc.hp <= 0) explode(takeFromTraffic(tc), 'player');
}

// A traffic car becomes a physics car (taken by the player, or wrecked)
function takeFromTraffic(tc) {
  const d = traffic.detach(tc);
  const v = new Car(scene, d.model);
  v.position.copy(d.position);
  const y = world.groundHeight(d.position.x, d.position.y + 0.5, d.position.z, 1);
  if (Number.isFinite(y)) v.position.y = y;
  v.yaw = d.yaw;
  v.speed = d.speed;
  v.maxHp = v.hp = 80;
  v.updateVisuals(0);
  tc.physics = v;
  vehicles.push(v);
  return v;
}

// Police car equipment: light bar, sturdier, AI driver
function dressPolice(v, height) {
  v.lightBar = addLightBar(v.body, height);
  v.maxHp = v.hp = 120;
  v.police = true;
  v.ai = new AIDriver();
}

// New police car at a road point { x, z, yaw }
function makePoliceCar(p, speed = 8) {
  if (!traffic) return null;
  const base = traffic.families[0][0]; // the CLS
  const paint = base.paint.clone();
  if (paint.map && textureSize(paint.map).width <= 32) paint.map = null;
  paint.color = new THREE.Color(POLICE_WHITE);
  const model = traffic.physicsModel(base, paint);
  const v = new Car(scene, model);
  dressPolice(v, model.height);
  v.position.set(p.x, game.groundAt(p.x, p.z), p.z);
  if (!Number.isFinite(v.position.y)) v.position.y = game.focus().y;
  v.yaw = p.yaw;
  v.speed = speed;
  v.updateVisuals(0);
  vehicles.push(v);
  return v;
}

// Mission car (chase, tail): a random traffic model, driven by a LeadDriver
function makeMissionCar(p) {
  if (!traffic) return null;
  const base = traffic.randomModel();
  let paint = null;
  if (!base.keepColors) {
    paint = base.paint.clone();
    if (paint.map && textureSize(paint.map).width <= 32) paint.map = null;
    paint.color = new THREE.Color().setHSL(Math.random(), 0.6, 0.35);
  }
  const v = new Car(scene, traffic.physicsModel(base, paint));
  v.position.set(p.x, game.groundAt(p.x, p.z), p.z);
  if (!Number.isFinite(v.position.y)) v.position.y = game.focus().y;
  v.yaw = p.yaw;
  v.ai = new AIDriver();
  v.updateVisuals(0);
  vehicles.push(v);
  return v;
}

// A patrol car leaves the traffic to chase the player
function joinChase(tc) {
  const v = takeFromTraffic(tc);
  dressPolice(v, modelHeight(tc.model));
  return v;
}

function removeCar(v) {
  if(vehicleEntry.active?.car===v)vehicleEntry.cancel(true);
  scene.remove(v.group);
  // Geometry is shared with the traffic models; only the light bar is the car's own
  v.body.traverse((o) => {
    if (o.isMesh && o.parent !== v.body && v.lightBar) {
      o.geometry.dispose();
      o.material.dispose();
    }
    // its body pieces copied to be dented (Car.dent): its own, freed (etude_blocages_codex.md §8)
    else if (o.isMesh && o.userData.rest) o.geometry.dispose();
  });
  const i = vehicles.indexOf(v);
  if (i >= 0) vehicles.splice(i, 1);
}

function explode(v, source) {
  if (v.wrecked) return;
  v.wreck();
  v.burnT = 20;
  const p = v.position;
  effects.explosion(p.x, p.y, p.z);
  audio.explosion(Math.max(0.15, 1 - game.focus().distanceTo(p) / 150));
  const blame = isPlayer(source) ? 'player-explosion' : 'explosion';
  crowd.blast(p, 6, 65, blame);
  smash.blast(p, 7);
  if (mode === 'car' && v === car) hurtPlayer(1000);
  else if (mode === 'foot') {
    const d = player.position.distanceTo(p);
    if (d < 6) hurtPlayer((1 - d / 6) * 65);
  }
  if (isPlayer(source)) police.addHeat(v.police ? 22 : 10);
  for (const w of [...vehicles]) {
    const d = w.position.distanceTo(p);
    if (w !== v && d < 5) damageCar(w, 30 * (1 - d / 5), source);
  }
  missions.onEvent('carWrecked', { car: v });
}

function onWasted() {
  if (state !== 'play') return;
  vehicleEntry.cancel(true);
  weapons.holster();
  state = 'dead';
  deadT = 3.5;
  gameHud.banner('wasted', 'MORT', `-${DEATH_TAX * 100} % de ton argent`);
  audio.wasted();
  game.cash *= 1 - DEATH_TAX;
  game.pendingCash = 0;
  if (mode === 'foot') {
    player.group.rotation.order = 'YXZ';
    player.group.rotation.x = -Math.PI / 2;
    player.position.y += 0.15;
  }
}

function onBusted() {
  if (state !== 'play') return;
  vehicleEntry.cancel(true);
  weapons.holster();
  state = 'dead';
  deadT = 3.5;
  gameHud.banner('busted', 'ARRÊTÉ', `-${BUST_TAX * 100} % de ton argent`);
  audio.fail();
  game.cash *= 1 - BUST_TAX;
  game.pendingCash = 0;
}

function endDeath() {
  police.clear();
  if (missions.busy) missions.fail('Tu es tombé');
  player.hp = 100;
  player.group.rotation.x = 0;
  state = 'play';
  respawn();
}

const mapState = () => {
  const blips = missions.blips();
  if (police.stars > 0) {
    for (const h of police.footCops()) blips.push({ x: h.pos.x, z: h.pos.z, color: '#4d9fff' });
    for (const c of police.liveCruisers()) if (!c.parked) blips.push({ x: c.car.position.x, z: c.car.position.z, color: '#4d9fff' });
  }
  return {
    player: { x: player.position.x, z: player.position.z, yaw: player.yaw },
    car: { x: car.position.x, z: car.position.z, yaw: car.yaw },
    camYaw: followCam.yaw,
    driving: mode === 'car',
    traffic: traffic?.cars.map((c) => ({ x: c.pos.x, z: c.pos.z, yaw: c.yaw })),
    blips,
  };
};

function placeOnGround(position, spawn) {
  position.copy(spawn);
  position.y = world.groundHeight(spawn.x, city.bounds.max.y, spawn.z, 0);
}

// While true (tiles loading around the spawn), the game doesn't simulate.
const RESPAWN_RADIUS = 100;   // m: what respawn waits for (kept loaded, see tiles.js; the rest streams in)
let paused = false;
const loadingScreen=document.getElementById('loading-screen');

function respawn() {
  vehicleEntry.cancel(true);
  weapons.refill();weapons.holster();
  if (!city.loadAround) {
    placeAtSpawn();
    if(loadingScreen)loadingScreen.hidden=true;
    return;
  }
  paused = true;
  if(loadingScreen)loadingScreen.hidden=false;
  hud.hint.textContent = 'Chargement…';
  city.loadAround(PLAYER_SPAWN, RESPAWN_RADIUS).then(async () => {
    placeAtSpawn();
    await warmViews();
    paused = false;
    if(loadingScreen)loadingScreen.hidden=true;
  });
}

// Tour d'horizon avant de rendre la main (2026-11-06) : la scène dessinée dans 8 directions depuis le joueur,
// pendant que le jeu est encore en pause, pour que shaders, formes et textures du départ soient sur la carte
// graphique (sinon 15-20 blocages de 0,2-1 s dans les 30 premières secondes)
let hiddenWarmed = false;
let streamingShaders;
async function warmViews() {
  hud.hint.textContent = 'Préparation de l\'affichage…';
  // (2026-11-09) once: everything hidden in the scene (the tram pool, detailed buildings' instances at 0, cars'
  // lights...) made visible just for a shader precompile, lights excepted (their count is in every shader key):
  // compileAsync skips hidden objects, so these compiled at their first appearance while driving (100-160 ms
  // GetProgramInfoLog stalls on the mosque boulevard)
  if (!hiddenWarmed) {
    hiddenWarmed = true;
    streamingShaders = streamingShaderGroup(await (await fetch(new URL('./streamingShaderRecipes.json', import.meta.url))).json());
    const previous = renderer.getRenderTarget();
    renderer.setRenderTarget(compileTarget);
    let compiling;
    try { compiling = renderer.compileAsync(streamingShaders, camera, scene); }
    finally { renderer.setRenderTarget(previous); }
    await compiling;
    streamingShaders.traverse((o) => {
      if (!o.material) return;
      for (const program of renderer.properties.get(o.material).programs?.values() ?? []) {
        program.getUniforms(); program.getAttributes();
      }
    });
    try { await CITY.precompile(scene); } catch (e) { console.warn('hidden precompile', e); }   // (hidden parts included)
  }
  const p = player.position;
  const frames = (n) => new Promise((resolve) => {
    const step = () => (--n <= 0 ? resolve() : requestAnimationFrame(step));
    requestAnimationFrame(step);
  });
  graphics.follow(p);
  // (2026-11-09) the shadow-depth variants of alpha-tested materials (foliage, cut-out signs): shared by all of
  // them, but never compiled by compileAsync: they came at the first one's shadow while driving. Two small
  // cut-out planes casting a shadow next to the player during these real frames.
  const cutTex = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1);
  cutTex.needsUpdate = true;
  const cuts = [THREE.FrontSide, THREE.DoubleSide].map((side, k) => {
    const cut = new THREE.Mesh(new THREE.PlaneGeometry(0.3, 0.3), new THREE.MeshStandardMaterial({ map: cutTex, alphaTest: 0.5, side }));
    cut.castShadow = true; cut.position.set(p.x + 1 + k * 0.4, p.y + 1.5, p.z + 1);
    scene.add(cut); return cut;
  });
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    camera.position.set(p.x - Math.sin(a) * 6, p.y + 3, p.z - Math.cos(a) * 6);
    camera.lookAt(p.x + Math.sin(a) * 30, p.y + 1, p.z + Math.cos(a) * 30);
    camera.updateMatrixWorld();
    await frames(3);
  }
  for (const cut of cuts) { scene.remove(cut); cut.geometry.dispose(); cut.material.dispose(); }
  cutTex.dispose();
  hud.hint.textContent = '';
}

function placeAtSpawn() {
  vehicleEntry.cancel(true);
  car = homeCar;
  homeCar.repair();
  homeCar.engineOn = false; // Audio state only; original vehicle physics restored.
  placeOnGround(player.position, PLAYER_SPAWN);
  placeOnGround(car.position, CAR_SPAWN);
  car.yaw = CAR_SPAWN_YAW;
  player.yaw = CAR_SPAWN_YAW;
  car.speed = 0;
  car.velY = 0;
  player.velY = 0;
  player.group.visible = true;
  mode = 'foot';
}

// Handy from the developer console (F12)
window.game = {
  gpu: globalThis.CITY_GPU,
  performance: new FrameTimings(),
  collisionBuild: collisionBuilder.stats,
  vegetationBuild,
  memoryCache: city.memoryCache,
  tuning: GAMEPLAY,
  player, city, scene, followCam, renderer, graphics, crowd, ocean, prepStats, detailed, traffic, railings, median, school, trams, landmarkVisibility, vehicleEntry,
  effects, audio, police, missions, weapons, vehicles, smash, weather, state: game, fx: FX,
  get car() { return car; },
  setTime: (h) => { hours = h; },
  mode: () => mode,
  enterCar: () => tryEnterCar(),
};
document.addEventListener('visibilitychange', () => window.game.performance.suspend());
respawn();

// Distance from a point to a car's footprint (0 inside)
function boxDistance(p, pos, yaw, hw, hl) {
  const dx = p.x - pos.x;
  const dz = p.z - pos.z;
  const along = Math.abs(dx * Math.sin(yaw) + dz * Math.cos(yaw)) - hl;
  const side = Math.abs(dx * Math.cos(yaw) - dz * Math.sin(yaw)) - hw;
  return Math.hypot(Math.max(along, 0), Math.max(side, 0));
}

// Closest car the player can get into: { car } or { traffic }, or null
function nearestEnterable() {
  if (!player.onGround) return null;
  let best = null;
  let bestD = ENTER_DISTANCE - 1.5;
  for (const v of vehicles) {
    if (v.wrecked || v.entryReserved || Math.abs(v.speed)>1.2 || Math.abs(v.position.y - player.position.y) > 2) continue;
    const d = boxDistance(player.position, v.position, v.yaw, v.halfWidth, v.halfLength);
    if (d < bestD) { best = { car: v }; bestD = d; }
  }
  for (const c of traffic?.cars ?? []) {
    if(c.hp<=0||Math.abs(c.speed)>1.2)continue;
    const d = boxDistance(player.position, c.visual.position, c.visual.rotation.y, c.halfWidth, c.halfLength);
    if (d < bestD) { best = { traffic: c }; bestD = d; }
  }
  return best;
}

function tryEnterCar() {
  if(vehicleEntry.active)return false;
  const target = nearestEnterable();
  if (!target) return false;
  let v = target.car;
  const tc=target.traffic;
  const trafficSpeed=tc?.speed??0;
  const candidate=v??{body:tc.visual,position:tc.visual.position,yaw:tc.visual.rotation.y,halfWidth:tc.halfWidth,halfLength:tc.halfLength,speed:tc.speed};
  const obstacles=[...vehicles,...(traffic?.cars??[]).filter(c=>c!==tc).map(c=>({position:c.visual.position,yaw:c.visual.rotation.y,halfWidth:c.halfWidth,halfLength:c.halfLength}))];
  const plan=planVehicleEntry(player,candidate,world,obstacles);
  if(!plan){gameHud.toast('Accès à la porte conducteur bloqué');return false;}
  if (target.traffic) {
    tc.speed = 0;
    v = takeFromTraffic(tc);
  }
  const started=vehicleEntry.start(v,plan,{onDoorOpen:()=>{
    if(tc){
      const out = v.position.clone().addScaledVector(v.left, v.halfWidth + 0.6);
      out.y = game.groundAt(out.x, out.z, v.position.y);
      if (Number.isFinite(out.y)) {
        const driver = crowd.spawn(out, 'civilian');
        if (driver) crowd.scare(driver, player.position, 8);
      }
      police.addHeat(8);
    }
    if (v.police) {
      const c = police.cruisers.find((k) => k.car === v);
      if (c) c.parked = true;
      v.ai = null;
      felony.note(FELONY.COP_CAR);
    }
  },onAbort:({opened,reason})=>{
    if(tc&&!opened&&reason!=='damage'&&reason!=='wreck'){removeCar(v);traffic.restoreDetached(tc,trafficSpeed);}
    else trimAbandonedCars();
  }});
  if(started)weapons.holster();
  else gameHud.toast('Pas assez de place pour ouvrir la porte');
  return started;
}

function finishCarEntry(v) {
  // Leaving a taken car behind: keep only the latest few
  car = v;
  mode = 'car';
  car.engineOn = true; // Audio-only state, outside the restored physics.
  audio.ignition?.(car.soundProfile);
  player.group.visible = false;
  player.speed = 0;
  trimAbandonedCars();
}

function trimAbandonedCars(){
  const abandoned = vehicles.filter((w) => w !== car && w !== homeCar && !w.police && !w.target);
  while (abandoned.length > ABANDONED_MAX) {
    const far = abandoned.reduce((a, b) => (b.position.distanceTo(player.position) > a.position.distanceTo(player.position) ? b : a));
    abandoned.splice(abandoned.indexOf(far), 1);
    removeCar(far);
  }
}

function tryExitCar() {
  if(vehicleEntry.active)return;
  if (Math.abs(car.speed) > MAX_EXIT_SPEED) return;
  const obstacles=[...vehicles,...(traffic?.cars??[]).map(c=>({position:c.visual.position,yaw:c.yaw,halfWidth:c.halfWidth,halfLength:c.halfLength}))];
  if(!vehicleEntry.startExit(car,{obstacles,onComplete:()=>{
    mode='foot';player.velY=0;player.onGround=true;player.speed=0;
  }}))gameHud.toast('Pas assez de place pour descendre');
}

// Invisible walls at the edge of the city. Returns true if it had to clamp.
function keepInside(position) {
  const { min, max } = city.bounds;
  const x = THREE.MathUtils.clamp(position.x, min.x + 1, max.x - 1);
  const z = THREE.MathUtils.clamp(position.z, min.z + 1, max.z - 1);
  const clamped = x !== position.x || z !== position.z;
  position.x = x;
  position.z = z;
  return clamped;
}

function updateHud() {
  if (state === 'dead') {
    hud.speed.textContent = '';
    hud.hint.textContent = '';
  } else if(vehicleEntry.active){
    hud.speed.textContent='';gameHud.setBlinkers(null);hud.hint.textContent=vehicleEntry.active.direction==='exit'?'E / Échap : annuler la sortie':'E / Échap : annuler l’entrée';
  } else if (mode === 'car') {
    hud.speed.textContent = `${Math.round(Math.abs(car.speed) * 3.6)} km/h`;
    gameHud.setBlinkers(car.blinkers);
    hud.hint.textContent = Math.abs(car.speed) > MAX_EXIT_SPEED ? missions.hint() : 'E : descendre';
  } else {
    hud.speed.textContent = '';
    gameHud.setBlinkers(null);
    const near = nearestEnterable();
    hud.hint.textContent = near?.traffic ? 'E : voler la voiture'
      : near ? 'E : monter dans la voiture' : missions.hint();
  }
  gameHud.setStars(police.stars, police.flashT > 0 || police.bustT > 0.3);
  gameHud.setCash(game.cash, game.pendingCash);
  gameHud.setClock(hours);
  gameHud.setVitals(player.hp, mode === 'car' ? car.hp / car.maxHp : null);
  gameHud.setWeapon(mode === 'car' ? null : weapons.weapon.name,
    mode === 'foot' && !vehicleEntry.active && weapons.equipped && state === 'play',
    weapons.equipped?`${weapons.ammo.clip} / ${weapons.ammo.reserve}`:'',weapons.reloading,weapons.aiming,weapons.bloom);
  if (game.cash > best) {
    best = game.cash;
    storage.set('citydrive_best', String(Math.floor(best)));
  }
}

// --- Cars: driving, collisions, damage ---------------------------------------------------
// The player's car takes the keyboard; police cars their AI; the others stand.
const idle = { axis: () => 0, down: () => false };
function updateVehicles(dt) {
  const focus = game.focus();
  for (const v of vehicles) {
    if (v === car && mode === 'car') {
      v.update(dt, state === 'play'&&!vehicleEntry.active ? input : idle, state === 'play'&&!vehicleEntry.active, world);
    } else if (v.position.distanceTo(focus) < CAR_ACTIVE) {
      const ai = v.ai && !v.entryReserved && !v.wrecked && !police.cruisers.find((c) => c.car === v)?.parked;
      v.update(dt, ai ? v.ai : idle, !!ai, world);
    }
  }
  // Car against car
  for (let i = 0; i < vehicles.length; i++) {
    const a = vehicles[i];
    if (a.position.distanceTo(focus) > CAR_ACTIVE) continue;
    for (let j = i + 1; j < vehicles.length; j++) {
      const b = vehicles[j];
      if (Math.abs(a.position.x - b.position.x) > 8 || Math.abs(a.position.z - b.position.z) > 8) continue;
      const push = obbOverlap(a.position, a.yaw, a.halfWidth, a.halfLength, b.position, b.yaw, b.halfWidth, b.halfLength);
      if (!push) continue;
      const va = a.vel.clone();
      const hit = a.hitObstacle(push.nx, push.nz, push.depth / 2, b.vel.x, b.vel.y);
      b.hitObstacle(-push.nx, -push.nz, push.depth / 2, va.x, va.y);
      if (mode === 'car' && (a === car || b === car)) {
        const other = a === car ? b : a;
        other.lastHit = 'player';
        // Police cars on a chase don't count (felony.c CarHitByPlayer)
        const chasing = police.cruisers.some((c) => c.car === other && !c.parked);
        if (hit > 0 && !chasing) felony.note(other.police ? FELONY.HIT_COP : FELONY.HIT_CAR, hit / 8);
      }
    }
  }
  // Against the trams (they don't give way)
  if (trams) {
    for (const v of vehicles) {
      if (v.position.distanceTo(focus) > CAR_ACTIVE) continue;
      const impact = trams.collideCar(v);
      if (impact > 0 && v === car && mode === 'car') felony.note(FELONY.HIT_CAR, impact / 8);
    }
  }
  // Against the traffic
  if (traffic) {
    for (const v of vehicles) {
      if (v.position.distanceTo(focus) > CAR_ACTIVE) continue;
      const mine = v === car && mode === 'car';
      for (const { car: tc, impact } of traffic.collideCar(v)) {
        if (mine && impact > 0) felony.note(tc.cop ? FELONY.HIT_COP : FELONY.HIT_CAR, impact / 8);
        tc.hp -= Math.max(0, impact - 4) * (mine ? 2 : 0.7);
        if (tc.hp <= 0) explode(takeFromTraffic(tc), mine ? 'player' : 'crash');
      }
    }
  }
  // Crash damage, smoke, burning wrecks
  for (const v of [...vehicles]) {
    const p = v.position;
    if (v.wrecked) {
      if (v.burnT > 0) {
        v.burnT -= dt;
        if (Math.random() < 0.4) effects.smoke(p.x, p.y + 1.2, p.z, '#2b2b2b');
        if (v.burnT > 8 && Math.random() < 0.6) effects.fire(p.x, p.y + 0.9, p.z);
      }
      continue;
    }
    const mine = v === car && mode === 'car';
    if (mine && v.wallImpact > 1) felony.note(FELONY.HIT_BUILDING, v.wallImpact / 8);
    // (the player's car: no dents, no wear, always at 100; the crash still sounds)
    if (CAR_INVULNERABLE && v === car) {
      v.hp = v.maxHp;
      if (v.impact > CRASH_SOUND && mine) audio.impact(v.impact / 20);
      continue;
    }
    // Dents and lost hubcaps on hard hits (denting.c)
    if (v.impact > 5 && p.distanceTo(focus) < 120) {
      v.dent(v.impactDir.x, v.impactDir.y, Math.min(0.25, (v.impact - 4) * 0.03));
      if (v.impact > 7 && (v.hubcaps ?? 4) > 0 && Math.random() < 0.35) loseHubcap(v);
    }
    if (v.impact > 0) {
      const dmg = v.crash(v.impact, v.ai && !mine ? 0.8 : 2.2);
      if (dmg > 0) {
        const near = Math.max(0, 1 - p.distanceTo(focus) / 80);
        if (v.impact > 6) {
          const f = v.forward;
          effects.sparks(p.x + f.x * v.halfLength, p.y + 0.6, p.z + f.z * v.halfLength, 6);
        }
        audio.impact((v.impact / 20) * near);
        if (mine) missions.onEvent('carDamaged', {});
      }
      if (v.hp <= 0) explode(v, mine ? 'self' : v.lastHit ?? 'crash');
    }
    // Smoking, then burning engine (cosmetic.c)
    const f = v.forward;
    if (v.hp < v.maxHp * 0.35 && Math.random() < 0.3) {
      effects.smoke(p.x + f.x * v.halfLength * 0.7, p.y + 1, p.z + f.z * v.halfLength * 0.7);
    }
    if (v.hp < v.maxHp * 0.15 && Math.random() < 0.5) {
      effects.fire(p.x + f.x * v.halfLength * 0.6, p.y + 0.9, p.z + f.z * v.halfLength * 0.6);
    }
  }
  // Exhaust smoke when accelerating
  if (mode === 'car' && car.throttle > 0.4 && Math.random() < 0.5) {
    const f = car.forward;
    const l = car.left;
    effects.spawn(car.position.x - f.x * car.halfLength - l.x * 0.45, car.position.y + 0.35, car.position.z - f.z * car.halfLength - l.z * 0.45,
      -f.x * 1.5 + (Math.random() - 0.5) * 0.4, 0.3, -f.z * 1.5 + (Math.random() - 0.5) * 0.4, '#a9a9a9', 0.8, 1.2, car.position.y);
  }
  // Street furniture knocked over
  const rolling = vehicles.filter((v) => !v.wrecked && Math.abs(v.speed) > 0.3 && v.position.distanceTo(focus) < 150);
  for (const { car: v, speed } of smash.hitByCars(rolling)) {
    audio.impact(0.4 * Math.max(0, 1 - v.position.distanceTo(focus) / 60));
    if (v === car && mode === 'car') felony.note(FELONY.PROPERTY, speed / 8);
  }
  for(const v of vehicles)if(v.position.distanceToSquared(focus)<180*180)effects.tracks.vehicle(v);
  for(const v of traffic?.cars??[])if(!v.parked)effects.tracks.vehicle(v);
  // Cars running into people
  const movers = [];
  for (const v of vehicles) {
    if (!v.wrecked && Math.abs(v.speed) > 1 && v.position.distanceTo(focus) < 150) {
      movers.push({ car: v, source: v === car && mode === 'car' ? 'player-car' : 'car' });
    }
  }
  for(const v of traffic?.cars??[])if(!v.parked&&v.speed>1)movers.push({car:{position:v.pos,yaw:v.yaw,speed:v.speed,halfWidth:v.halfWidth,halfLength:v.halfLength},source:'car'});
  for (const h of crowd.hitByCars(movers)) {
    audio.impact(0.6 * Math.max(0, 1 - h.person.pos.distanceTo(focus) / 60));
  }
  // ... and into the player on foot
  hurtCooldown -= dt;
  if (mode === 'foot') {
    for (const v of vehicles) {
      if (v === car || v===vehicleEntry.active?.car || player.position.distanceTo(v.position) > 8) continue;
      if (player.position.y > v.position.y + 1.4) continue;
      const d = boxDistance(player.position, v.position, v.yaw, v.halfWidth, v.halfLength);
      if (d < player.radius && Math.abs(v.speed) > 4 && hurtCooldown <= 0) {
        hurtCooldown = 0.6;
        hurtPlayer(Math.abs(v.speed) * 2.5);
      }
      resolveCircleOBB(player.position, player.radius, v.position, v.yaw, v.halfWidth, v.halfLength);
    }
  }
}

// Graphics quality (G): high by default (ambient occlusion from the main
// render's depth and sharper shadows, hardly slower), fast without; remembered
function setGraphics(high, announce = false) {
  graphics.setQuality(high);
  storage.set('citydrive_quality', high ? 'high' : 'fast');
  if (announce) gameHud.toast(high ? 'Graphismes : élevés (G)' : 'Graphismes : rapides (G)');
}
setGraphics(storage.get('citydrive_quality') !== 'fast');

// Style d'image (K) : « GTA IV » (gta4Look.js : image douce, lointain flou, moins cher) ou classique ; mémorisé
function setLookStyle(style, announce = false) {
  graphics.setStyle(style);
  graphics.setQuality(graphics.high);
  storage.set('citydrive_style', graphics.style);
  if (announce) gameHud.toast(graphics.style === 'gta4' ? 'Rendu : GTA IV (K)' : 'Rendu : classique (K)');
}
setLookStyle(storage.get('citydrive_style') ?? 'gta4');
// Couleurs de l'image retouchée (L) : table de couleurs ajustée sur l'avenue de la mosquée (tools/lut_reference, 2026-11-09)
let lutOn = storage.get('citydrive_lut') === '1', lutTable = null;     // (désactivée par défaut : l'utilisateur la trouve pire, 2026-11-09)
loadLut('assets/look/lut_mosquee.bin').then((t) => { lutTable = t; graphics.setLut(t, lutOn ? 1 : 0); }).catch((err) => console.warn('LUT :', err));
function toggleLut() {
  lutOn = !lutOn; storage.set('citydrive_lut', lutOn ? '1' : '0');
  graphics.setLut(lutTable, lutOn && lutTable ? 1 : 0);
  gameHud.toast(lutOn ? 'Couleurs retouchées : oui (L)' : 'Couleurs retouchées : non (L)');
}

// Image (J): the picture's sharpness. Measured 2026-10-21 (NVIDIA, El Hank and
// the spawn, 1600 x 900): the game is held back by the CPU (draw calls, the
// PRIME copy), not by the pixels: FSR gains nothing there; supersampling 1.5 x
// costs ~10 %. Anisotropic filtering 16 x (sharp facades at a grazing angle)
// is free: always on. Remembered
const IMAGE_MODES = [
  { name: 'Image : native', upscale: 1, ss: 1 },
  { name: 'Image : super-échantillonnage 1.5× (plus net)', upscale: 1, ss: 1.5 },
  { name: 'Image : FSR qualité (0.77)', upscale: 0.77, ss: 1 },
  { name: 'Image : FSR performance (0.59)', upscale: 0.59, ss: 1 },
];
let imageMode = Math.max(0, IMAGE_MODES.findIndex((m) => m.name === (storage.get('citydrive_image') ?? '').replace(/ \+ SMAA/g, '')));   // (anciens noms « + SMAA »)
function setImageMode(i, announce = false) {
  imageMode = i;
  const m = IMAGE_MODES[i];
  graphics.setAA({ smaa: true, upscale: m.upscale, anisotropy: 16, sharpness: 0.25 });
  storage.set('citydrive_image', m.name);
  applyResolution?.();
  if (announce) gameHud.toast(m.name + ' (J)');
}

// Screen resolution (O): the picture is drawn at the chosen size and
// stretched to the window (or full screen, F11) keeping its shape, black bars
// around, as in games; null: the window's own size. Remembered
const RESOLUTIONS = [null, [800, 600], [1024, 768], [1280, 720], [1280, 1024], [1366, 768], [1600, 900], [1920, 1080], [2560, 1440]];
const resName = (r) => (r ? `${r[0]} × ${r[1]}` : 'Native (taille de la fenêtre)');
let resolution = RESOLUTIONS.find((r) => r && r.join('x') === storage.get('citydrive_resolution')) ?? null;
let resChoice = 0;
const optionsPanel = document.getElementById('options');
const resButtons = RESOLUTIONS.map((r, i) => {
  const b = document.createElement('button');
  b.textContent = resName(r);
  b.addEventListener('click', () => setResolution(r));
  b.addEventListener('mouseenter', () => { resChoice = i; showOptions(); });
  document.getElementById('resolutions').appendChild(b);
  return b;
});

function applyResolution() {
  const w = resolution ? resolution[0] : innerWidth;
  const h = resolution ? resolution[1] : innerHeight;
  const pixelRatio = (resolution ? 1 : Math.min(devicePixelRatio, 2)) * (IMAGE_MODES[imageMode]?.ss ?? 1);
  const scale = resolution ? Math.min(innerWidth / w, innerHeight / h) : 1;
  renderer.setPixelRatio(pixelRatio);
  renderer.setSize(w, h, false);
  Object.assign(renderer.domElement.style, {
    position: 'fixed',
    width: `${w * scale}px`,
    height: `${h * scale}px`,
    left: `${(innerWidth - w * scale) / 2}px`,
    top: `${(innerHeight - h * scale) / 2}px`,
  });
  document.body.classList.toggle('letterbox', !!resolution);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  graphics.setSize(w, h, pixelRatio);
}

function setResolution(r) {
  resolution = r;
  storage.set('citydrive_resolution', r ? r.join('x') : '');
  applyResolution();
  showOptions();
  gameHud.toast('Résolution : ' + resName(r));
}

function showOptions() {
  resButtons.forEach((b, i) => {
    b.classList.toggle('selected', i === resChoice);
    b.classList.toggle('current', RESOLUTIONS[i] === resolution);
  });
}

function toggleOptions() {
  const open = optionsPanel.classList.toggle('hidden') === false;
  if (open) {
    document.exitPointerLock?.();
    resChoice = RESOLUTIONS.indexOf(resolution);
    showOptions();
  }
}
const optionsOpen = () => !optionsPanel.classList.contains('hidden');
applyResolution();
setImageMode(imageMode);

// Police on / off (P or the button under the stars), remembered
function togglePolice() {
  police.setEnabled(!police.enabled);
  storage.set('citydrive_police', police.enabled ? '1' : '0');
  gameHud.setPolice(police.enabled);
  gameHud.toast(police.enabled ? 'Police activée' : 'Police désactivée');
}
if (storage.get('citydrive_police') === '0') police.setEnabled(false);
gameHud.setPolice(police.enabled, togglePolice);

function handleKeys() {
  if (input.justPressedKey('p')) togglePolice();
  if (input.justPressedKey('g')) setGraphics(!graphics.high, true);
  if (input.justPressedKey('k')) setLookStyle(graphics.style === 'gta4' ? 'classique' : 'gta4', true);
  if (input.justPressedKey('l')) toggleLut();
  if (input.justPressedKey('j')) setImageMode((imageMode + 1) % IMAGE_MODES.length, true);
  if (input.justPressedKey('n')) gameHud.toast(audio.toggleMute() ? 'Son coupé (N)' : 'Son activé');
  if (input.justPressedKey('h')) document.getElementById('controls').classList.toggle('hidden');
  if (state !== 'play') return;
  if (input.justPressed('Backspace')) respawn();
  if(vehicleEntry.active){
    if(input.justPressed('Escape')||input.justPressed('KeyE')||input.justPressed('KeyF'))vehicleEntry.cancel();
    return;
  }
  if (input.justPressed('KeyR') && mode==='foot') weapons.reload();
  if (input.justPressed('KeyE') || input.justPressed('KeyF')) {
    if (mode === 'foot') tryEnterCar();
    else tryExitCar();
  }
  if(vehicleEntry.active)return;
  for (let i = 0; i < 3; i++) if (input.justPressed(`Digit${i + 1}`) || input.justPressed(`Numpad${i + 1}`)) weapons.select(i);
  if (input.wheel) weapons.cycle(Math.sign(input.wheel));
}

renderer.domElement.addEventListener('click', () => audio.init());
addEventListener('keydown', () => audio.init());

const clock = new THREE.Clock();
let lastFootstep=-1;

// Per-section timings from the console: game.profile = {} then read it
const prof = (name, t0) => {
  const p = window.game.profile;
  if (p) p[name] = (p[name] ?? 0) + performance.now() - t0;
};

// Hitch recorder (2026-11-02, the user still feels stalls the test drives
// don't show): every frame > 150 ms while playing goes to the console as
// [ACCROC] {...}; electron/main.cjs appends those lines to
// render-backups/accrocs/accrocs_<date>.jsonl. The section times are those of
// the previous frame (the one that ran long) and of this one.
const HITCH_MS = 150;
let hitchLast = null, hitchPrevSections = null, hitchPrevPrev = null, hitchPrograms = 0;
window.game.profile ??= {};
function logHitch(frameStart) {
  const p = window.game.profile ?? {};
  const sections = {};
  for (const [k, v] of Object.entries(p)) if (k !== 'frames') sections[k] = v;
  const interval = hitchLast === null ? 0 : frameStart - hitchLast;
  if (interval > HITCH_MS && state === 'play' && !document.hidden) {
    const delta = (a, b) => Object.fromEntries(Object.entries(a).map(([k, v]) => [k, Math.round((v - (b?.[k] ?? 0)) * 10) / 10]).filter(([, v]) => v >= 1));
    const pos = game.focus();
    const programs = renderer.info.programs?.length ?? 0;
    console.warn('[ACCROC] ' + JSON.stringify({
      at: new Date().toISOString(), ms: Math.round(interval), x: Math.round(pos.x), z: Math.round(pos.z),
      mode, speed: Math.round(Math.abs(car.speed ?? 0)),
      longFrame: delta(hitchPrevSections ?? {}, hitchPrevPrev), nextFrame: delta(sections, hitchPrevSections),
      newPrograms: programs - hitchPrograms,
      loading: { tile: !!city.loading, landmark: !!city.landmarkLoading, pendingTiles: city.pending?.size,
        tiles: city.loaded?.size, landmarks: city.landmarks?.filter((l) => l.root).length },
      textures: renderer.info.memory.textures, geometries: renderer.info.memory.geometries,
      heapMB: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : null,
      peds: crowd?.people?.length, cars: traffic?.cars?.length,
    }));
  }
  hitchPrograms = renderer.info.programs?.length ?? 0;
  hitchPrevPrev = hitchPrevSections;
  hitchPrevSections = sections;
  hitchLast = frameStart;
}

// --- Idées de performance de Saints Reborn (2026-11-07) ------------------------------------------------------------
// Limite d'images/s (F10 : sans limite / 30 / 60 / 90 / 120, mémorisée) ; fenêtre pas au premier plan : 30 images/s
// (moins de chauffe, et de la place pour Blender / Godot ; ?bg=0 pour ne pas brider, outils de test) ;
// compteur d'images/s (F1) ; journal de performance toutes les 2 s (?perf=1 ou F3) : console « [PERF] {...} »,
// écrit par electron/main.cjs dans render-backups/perf/perf_<date>.jsonl.
const FPS_CAPS = [0, 30, 60, 90, 120];
let fpsCap = Number(storage.get('citydrive_fpscap') ?? 0) || 0;
const BG_THROTTLE = new URLSearchParams(location.search).get('bg') !== '0';
let lastDrawn = 0;
const fpsBox = document.createElement('div');
fpsBox.style.cssText = 'position:fixed;left:8px;top:8px;z-index:50;font:12px monospace;color:#cfe;background:rgba(0,0,0,.55);padding:3px 6px;border-radius:4px;pointer-events:none;white-space:pre';
fpsBox.hidden = storage.get('citydrive_fpsbox') !== '1';
document.body.appendChild(fpsBox);
const perfWin = { t0: performance.now(), frames: [], calls: 0, tris: 0, programs: 0, geometries: 0, render: 0 };
let perfOn = new URLSearchParams(location.search).get('perf') === '1';
function capSkip(now) {
  const cap = BG_THROTTLE && !document.hasFocus() ? 30 : fpsCap;
  if (!cap) return false;
  const step = 1000 / cap;
  if (now - lastDrawn < step - 2) return true;
  lastDrawn = now - lastDrawn < step * 2 ? lastDrawn + step : now;   // (pas de dérive, pas de rattrapage)
  return false;
}
function perfFrame(now, interval) {
  if (input.justPressedKey('f10')) {
    fpsCap = FPS_CAPS[(FPS_CAPS.indexOf(fpsCap) + 1) % FPS_CAPS.length];
    storage.set('citydrive_fpscap', String(fpsCap));
    gameHud.toast(fpsCap ? `Limite : ${fpsCap} images/s (F10)` : 'Limite : aucune (synchro écran) (F10)');
  }
  if (input.justPressedKey('f1')) { fpsBox.hidden = !fpsBox.hidden; storage.set('citydrive_fpsbox', fpsBox.hidden ? '0' : '1'); }
  if (input.justPressedKey('f3')) { perfOn = !perfOn; gameHud.toast(perfOn ? 'Journal de performance : oui (F3)' : 'Journal de performance : non (F3)'); }
  const w = perfWin;
  if (interval > 0 && interval < 5000) w.frames.push(interval);
  w.calls += renderer.info.render.calls; w.tris += renderer.info.render.triangles;
  if (now - w.t0 < (perfOn ? 2000 : 500)) return;
  const f = w.frames.slice().sort((a, b) => a - b), n = f.length || 1;
  const avg = f.reduce((a, b) => a + b, 0) / n;
  if (!fpsBox.hidden) fpsBox.textContent = `${(1000 / avg).toFixed(0)} i/s  ${avg.toFixed(1)} ms  pire ${(f[n - 1] ?? 0).toFixed(0)} ms\n` +
    `${Math.round(w.calls / n)} dessins  ${(w.tris / n / 1e6).toFixed(1)} M tri` + (fpsCap ? `  limite ${fpsCap}` : '') + (BG_THROTTLE && !document.hasFocus() ? '  (arrière-plan : 30)' : '');
  if (perfOn) {
    const programs = renderer.info.programs?.length ?? 0, geometries = renderer.info.memory.geometries;
    console.log('[PERF] ' + JSON.stringify({
      at: new Date().toISOString(), s: +((now - w.t0) / 1000).toFixed(2), fps: +(1000 / avg).toFixed(1),
      ms: { median: +(f[n >> 1] ?? 0).toFixed(1), p95: +(f[Math.floor(n * .95)] ?? 0).toFixed(1), max: +(f[n - 1] ?? 0).toFixed(1) },
      over50: f.filter((x) => x > 50).length, over100: f.filter((x) => x > 100).length,
      calls: Math.round(w.calls / n), trisM: +(w.tris / n / 1e6).toFixed(2),
      texUploads: perfCount.texUploads, texUploadMs: Math.round(perfCount.texUploadMs),
      newPrograms: w.programs ? programs - w.programs : 0, newGeometries: w.geometries ? geometries - w.geometries : 0,
      textures: renderer.info.memory.textures, geometries,
      loading: { tile: !!city.loading, landmark: !!city.landmarkLoading },
      heapMB: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : null,
      pos: (() => { const p = game.focus(); return [Math.round(p.x), Math.round(p.z)]; })(), mode,
      speed: Math.round(Math.abs(car.speed ?? 0) * 3.6), cap: fpsCap, focus: document.hasFocus(),
    }));
    w.programs = programs; w.geometries = geometries;
  }
  perfCount.texUploads = 0; perfCount.texUploadMs = 0;
  w.t0 = now; w.frames = []; w.calls = 0; w.tris = 0;
}
let perfLastFrame = 0;

function frame() {
  const frameStart = performance.now();
  if (capSkip(frameStart)) { requestAnimationFrame(frame); return; }
  perfFrame(frameStart, perfLastFrame ? frameStart - perfLastFrame : 0);
  perfLastFrame = frameStart;
  if (window.game.profile) window.game.profile.frames = (window.game.profile.frames ?? 0) + 1;
  const dt = Math.min(clock.getDelta(), 0.05);
  animateWater(clock.elapsedTime);
  updateTrafficLights(clock.elapsedTime);
  if (paused) {
    window.game.performance.suspend();
    graphics.render(camera);
    input.endFrame();
    requestAnimationFrame(frame);
    return;
  }

  // Resolution menu (O): the game waits while it's open
  if (input.justPressedKey('o') || (optionsOpen() && input.justPressed('Escape'))) toggleOptions();
  if (optionsOpen()) {
    window.game.performance.suspend();
    if (input.justPressed('ArrowUp')) resChoice = (resChoice + RESOLUTIONS.length - 1) % RESOLUTIONS.length;
    if (input.justPressed('ArrowDown')) resChoice = (resChoice + 1) % RESOLUTIONS.length;
    if (input.justPressed('ArrowUp') || input.justPressed('ArrowDown')) showOptions();
    if (input.justPressed('Enter') || input.justPressed('NumpadEnter')) setResolution(RESOLUTIONS[resChoice]);
    graphics.render(camera);
    clock.getDelta();
    input.endFrame();
    requestAnimationFrame(frame);
    return;
  }

  // Full-screen map: the game waits while it's open
  if (mapUI && (input.justPressedKey('m') || (mapUI.open && input.justPressed('Escape')))) mapUI.toggle(mapState());
  if (mapUI?.open) {
    window.game.performance.suspend();
    if (input.justPressed('Space')) mapUI.centerOn(mapState());
    mapUI.drawFull(mapState());
    clock.getDelta();
    input.endFrame();
    requestAnimationFrame(frame);
    return;
  }

  // Stream city tiles around the player
  let t0 = performance.now();
  city.update?.(game.focus());
  grass?.update(game.focus(), city.loaded, city.tileRevision);
  prof('tiles', t0);

  handleKeys();
  if (state === 'dead') {
    deadT -= dt;
    if (deadT <= 0) endDeath();
  }

  t0 = performance.now();
  updateVehicles(dt);
  const alive = state === 'play';
  followCam.updateLook(dt,input,mode==='car'?car.yaw:undefined);
  weapons.ads=alive&&mode==='foot'&&!vehicleEntry.active&&input.aimHeld;
  if(vehicleEntry.active){
    player.aiming=false;if(alive)vehicleEntry.update(dt);
  }else if (mode === 'foot') {
    player.aiming = alive && (weapons.ready || weapons.equipped && input.fireHeld);
    if (alive) player.update(dt, input, followCam.yaw, world, car);
  } else {
    player.position.copy(car.position);
  }
  weapons.update(dt, { pressed: input.firePressed, held: input.fireHeld }, alive && mode === 'foot' && !vehicleEntry.active);
  if (weapons.punchT > player.punchT) player.punchT = weapons.punchT;
  prof('player+car', t0);

  t0 = performance.now();
  const off = window.game.off ?? {}; // profiling switches
  const speedNow = mode === 'car' ? Math.abs(car.speed) : player.speed;
  if (!off.crowd) crowd.update(dt, clock.elapsedTime, { player: player.position, car, vehicles:[...vehicles,...(traffic?.cars??[])], driving: mode === 'car', target: alive ? game.focus() : null, targetSpeed: speedNow });
  prof('crowd', t0);
  if (mode === 'foot'&&!vehicleEntry.animating) {
    crowd.collide(player.position, player.radius);
    smash.block(player.position, player.radius);
  }
  smash.update(dt, game.focus());

  // Trams: brake for what stands on the track; solid on foot
  t0 = performance.now();
  if (trams && !off.trams) {
    const onTrack = mode === 'car' ? [] : [{ pos: player.position, radius: 0.3 }];
    for (const v of vehicles) if (!v.wrecked || v.position.distanceTo(game.focus()) < 300) onTrack.push({ pos: v.position, radius: 1.0 });
    for (const c of traffic?.cars ?? []) onTrack.push({ pos: c.pos, radius: 1.0 });
    trams.update(dt, game.focus(), onTrack);
    if (mode === 'foot'&&!vehicleEntry.animating) {
      for (const b of trams.boxes()) {
        if (player.position.y < b.position.y + 3) resolveCircleOBB(player.position, player.radius, b.position, b.yaw, b.halfWidth, b.halfLength);
      }
    }
  }
  prof('trams', t0);

  // Traffic: keeps its distance to the player (on foot or driving), to the other cars and the trams
  t0 = performance.now();
  if (traffic && !off.traffic) {
    const others = mode === 'car' ? [] : [{ pos: player.position, yaw: player.yaw, speed: 0, radius: 0 }];
    for (const v of vehicles) others.push({ pos: v.position, yaw: v.yaw, speed: v.speed, radius: 0,halfWidth:v.halfWidth,halfLength:v.halfLength });
    for(const h of crowd.people)if(h.state!=='down')others.push({pos:h.pos,yaw:h.yaw,speed:h.speed,halfWidth:.3,halfLength:.3});
    for (const b of trams?.boxes() ?? []) others.push({ pos: b.position, yaw: b.yaw, speed: b.speed, radius: 1.3 });
    traffic.update(dt, game.focus(), others,clock.elapsedTime);
    if (mode === 'foot'&&!vehicleEntry.animating) {
      for (const b of traffic.boxes()) {
        if (player.position.y < b.position.y + 1.4) resolveCircleOBB(player.position, player.radius, b.position, b.yaw, b.halfWidth, b.halfLength);
      }
    }
  }
  prof('traffic', t0);

  // Time of day
  t0 = performance.now();
  if (!off.daynight) hours = (hours + dt * HOURS_PER_SECOND) % 24;
  weather.update(dt, camera, vehicles);
  graphics.setTime(hours);
  prof('daynight', t0);
  setStreetLights(graphics.night);
  updateHeadlights(graphics.night);

  t0 = performance.now();
  police.update(dt);
  if (alive) felony.update(dt, graphics.night > 0.5);
  missions.update(dt);
  effects.update(dt);
  const tireSlip=Math.max(...car.wheels.map(w=>w.onGround?Math.max(Math.abs(w.slipRatio)*.45,Math.abs(Math.atan(w.transient.y))):0));
  audio.engine(car.rpm, car.throttle, car.engineOn && !car.wrecked, {
    driving:mode==='car',speed:Math.abs(car.speed),slip:tireSlip,shift:car.shiftTimer>0,profile:car.soundProfile,
    distance:mode==='car'?0:player.position.distanceTo(car.position),wet:1-car.gripScale,
  });
  audio.traffic(traffic?.cars??[],{position:camera.position,yaw:followCam.yaw,driving:mode==='car',velocity:mode==='car'?car.vel:null},dt);
  audio.horn(mode==='car'&&input.down('KeyB')&&!car.wrecked);
  const stepIndex=Math.floor(player.animTime/Math.PI);
  if(alive&&mode==='foot'&&player.onGround&&player.speed>.35&&stepIndex!==lastFootstep)audio.footstep(player.speed);
  lastFootstep=stepIndex;
  if (mode === 'car' && car.blinkClick) audio.blinker(car.blinkers.lit);
  prof('gameplay', t0);

  if (keepInside(car.position)) car.speed *= 0.5;
  keepInside(player.position);

  // Fell out of the map
  const floor = city.bounds.min.y - 10;
  if (player.position.y < floor || car.position.y < floor) respawn();

  if(vehicleEntry.animating){
    followCam.update(dt,input,{target:vehicleEntry.active.car.position,height:1.2,distance:4.8,side:.8,lookUpdated:true});
  }else if (mode === 'foot' && player.aiming) {
    // Over the right shoulder, so the crosshair isn't behind the character
    followCam.update(dt, input, { target: player.position, side: -.7, height: 1.55,
      distance: weapons.aiming?2.6:3.2, aiming:weapons.aiming, lookUpdated:true });
  } else if (mode === 'foot') {
    followCam.update(dt, input, { target: player.position, height: 1.65, distance: 4.3, side: 0.6, lookUpdated:true });
  } else {
    followCam.update(dt, input, { target: car.position, height: 1.5, distance: 8, followYaw: car.yaw, lookUpdated:true });
  }

  // Viggle (.vsplat) player visual: suit la position/état du joueur et la caméra
  if (vigglePlayer) {
    const onFoot = mode === 'foot' && player.group.visible !== false;
    vigglePlayer.setVisible(onFoot);
    if (onFoot) {
      vigglePlayer.setTransform(player.position.x, player.position.y, player.position.z, player.yaw);
      let clip = 'idle';
      if (!player.onGround) clip = 'jump';
      else if (player.speed > 5.2) clip = 'run';
      else if (player.speed > 0.25) clip = 'walk';
      vigglePlayer.setClip(clip);
    }
  }

  // Debug aerial view from the console:
  //   game.freeCamera = { center: [x, y, z], half, tilt }  (perspective)
  //   game.freeCamera = { center: [x, y, z], eye: [x, y, z] }  (perspective, from eye)
  //   game.freeCamera = { center: [x, y, z], half, ortho: true }  (straight down, north up)
  const free = window.game.freeCamera;
  let view = camera;
  scene.fog = free?.ortho ? null : fog;
  if (free?.ortho) {
    const [x, y, z] = free.center;
    const aspect = camera.aspect;
    view = new THREE.OrthographicCamera(-free.half * aspect, free.half * aspect, free.half, -free.half, 1, 5000);
    view.position.set(x, y + 1500, z);
    view.up.set(0, 0, -1);
    view.lookAt(x, y, z);
  } else if (free) {
    const [x, y, z] = free.center;
    if (free.eye) camera.position.fromArray(free.eye);
    else camera.position.set(x, y + free.half * 1.2, z + free.half * free.tilt);
    camera.lookAt(x, y, z);
  }

  // Shadow camera follows the action
  graphics.follow(followCam.focus);

  updateHud();
  t0 = performance.now();
  if (!off.minimap) mapUI?.drawMini(mapState());
  prof('minimap', t0);
  ocean?.update(clock.elapsedTime, camera.position);
  for (const d of detailed) d.update(view);
  railings?.update(followCam.focus);
  median?.update(camera.position, dt);
  school?.update(camera.position, dt);
  if (ocean) ocean.mesh.visible = !off.ocean;
  renderer.shadowMap.enabled = !off.shadows;
  if (off.landmarkCulling) landmarkVisibility.reset();
  else landmarkVisibility.update(view, graphics.sun, renderer.shadowMap.enabled);
  if (vigglePlayer) vigglePlayer.syncCamera(view);
  t0 = performance.now();
  graphics.render(view);
  prof('render', t0);
  prof('total', frameStart);
  if (document.hidden) window.game.performance.suspend();
  else window.game.performance.record(frameStart, performance.now());
  logHitch(frameStart);
  input.endFrame();
  requestAnimationFrame(frame);
}

addEventListener('resize', applyResolution);

followCam.yaw = CAR_SPAWN_YAW; // look the way the car faces
frame();
