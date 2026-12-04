# Lumière du jeu dans Unreal (2026-11-12) : matériaux et textures, posés en jeu par ACasaLumiere (C++).
#   T_Casa_CielEnv  : carte du ciel pour la lumière ambiante (lumiere_donnees.py : ciel x 1,1 x 0,55 + hémisphère)
#   T_Casa_Lut      : table de couleurs de la touche L, dépliée en 2D
#   M_Casa_Ciel     : ciel du jeu (overcastSky.js recopié en HLSL : dégradé, soleil, nuages qui défilent), « Is Sky »
#   M_Casa_Rendu    : remplace le tonemapper d'Unreal par la chaîne du jeu (graphics.js / gta4Look.js) : brume linéaire
#                     150 m -> fogFar, ACES (ajustement de Hill de three.js, exposition / 0,6), sRGB, étalonnage (relevé,
#                     ombres froides / lumières chaudes, contraste, saturation, vignette, grain), table de couleurs.
# Lancement (sans niveau) : UnrealEditor-Cmd Casa.uproject -run=pythonscript -script=lumiere.py
import os
import unreal

EXPORT = os.environ.get('CASA_EXPORT', r'C:\dev\game\export_unreal')
DOSSIER = '/Game/Casa/Lumiere'
mel = unreal.MaterialEditingLibrary
outils = unreal.AssetToolsHelpers.get_asset_tools()
biblio = unreal.EditorAssetLibrary
def log(*a): unreal.log('[casa] ' + ' '.join(str(x) for x in a))

def importer(fichier, nom):
    chemin = DOSSIER + '/' + nom
    if biblio.does_asset_exist(chemin): biblio.delete_asset(chemin)
    t = unreal.AssetImportTask()
    t.filename = fichier; t.destination_path = DOSSIER; t.destination_name = nom
    t.automated = True; t.replace_existing = True; t.save = True
    outils.import_asset_tasks([t])
    return unreal.load_asset(chemin)

env = importer(os.path.join(EXPORT, 'lumiere', 'ciel_env.hdr'), 'T_Casa_CielEnv')
log('carte du ciel :', env.get_class().get_name() if env else 'ÉCHEC')
lut = importer(os.path.join(EXPORT, 'lumiere', 'lut_mosquee.png'), 'T_Casa_Lut')
lut.set_editor_property('srgb', False)
lut.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_HDR)
lut.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
lut.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP); lut.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
lut.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_COLOR_LOOKUP_TABLE)
biblio.save_loaded_asset(lut)

def nouveau(nom):
    chemin = DOSSIER + '/' + nom
    if biblio.does_asset_exist(chemin): biblio.delete_asset(chemin)
    return outils.create_asset(nom, DOSSIER, unreal.Material, unreal.MaterialFactoryNew())

def custom(m, code, entrees, x=-300, y=0):
    cu = mel.create_material_expression(m, unreal.MaterialExpressionCustom, x, y)
    cu.set_editor_property('code', code)
    cu.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    l = []
    for n in entrees:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); l.append(ci)
    cu.set_editor_property('inputs', l)
    return cu

def vecteur(m, nom, v, x, y):
    p = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, x, y)
    p.set_editor_property('parameter_name', nom); p.set_editor_property('default_value', unreal.LinearColor(*v, 1.0))
    return p

def scalaire(m, nom, v, x, y):
    p = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y)
    p.set_editor_property('parameter_name', nom); p.set_editor_property('default_value', v)
    return p

# ---------------------------------------------------------------- ciel
BRUIT = '''
struct FCasaBruit {
  float hash(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
  float noise(float2 p) { float2 i = floor(p), f = frac(p); float2 u = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(hash(i), hash(i + float2(1, 0)), u.x), lerp(hash(i + float2(0, 1)), hash(i + float2(1, 1)), u.x), u.y); }
  float fbm(float2 p) { float s = 0.0, a = 0.5; for (int k = 0; k < 6; k++) { s += a * noise(p); p = p * 2.03 + float2(1.7, 9.2); a *= 0.5; } return s; }
  float clouds(float2 p, float t) { float2 q = float2(fbm(p * 0.6), fbm(p * 0.6 + float2(5.2, 1.3))); float n = fbm(p + 1.4 * q); return smoothstep(t, t + 0.25, n); }
};
FCasaBruit B;
'''
CIEL = BRUIT + '''
// direction regardée, repère du jeu (x, y haut, z) = Unreal (X, Z, Y)
float3 V = -normalize(Vue);
float3 dir = float3(V.x, V.z, V.y);
float3 sunDir = normalize(Soleil);
float cover = Reglages.x, contrast = Reglages.y, brightness = Reglages.z;
float h = max(dir.y, 0.0);
float mu = dot(dir, sunDir);
float sunUp = smoothstep(-0.05, 0.1, sunDir.y);
float low = 1.0 - smoothstep(0.02, 0.4, sunDir.y);
float3 col = lerp(Horizon, Zenith, pow(h, 0.5));
col = lerp(col, Horizon * 1.12, exp(-h * 14.0) * 0.55);
float3 warm = float3(1.0, 0.56, 0.32);
col = lerp(col, Horizon * warm * 1.5, low * sunUp * exp(-h * 5.0) * pow(0.5 + 0.5 * max(mu, 0.0), 4.0));
float clear = 1.0 - 0.7 * cover;
col += CouleurSoleil * (pow(max(mu, 0.0), 10.0) * 0.3 + pow(max(mu, 0.0), 200.0) * 1.2) * clear * sunUp;
col += CouleurSoleil * smoothstep(0.99955, 0.99975, mu) * 8.0 * clear * sunUp;
if (dir.y > 0.0) {
  float2 p = dir.xz / (dir.y + 0.1) * 0.8 + float2(Temps * 0.006, Temps * 0.0035);
  float threshold = 0.6 - 0.42 * cover;
  float d = B.clouds(p, threshold);
  float2 toward = normalize(sunDir.xz + float2(1e-4, 1e-4)) * 0.06;
  float lit = clamp(0.55 + (d - B.clouds(p + toward, threshold)) * 2.5, 0.0, 1.0);
  float3 sunLit = lerp(float3(1, 1, 1), warm * 1.15, low) * CouleurSoleil * (0.9 + 0.5 * sunUp) * (1.0 - 0.45 * cover);
  float3 shade = lerp(Horizon, Zenith, 0.25) * lerp(0.82, 0.6, cover);
  float3 cloudCol = lerp(shade, sunLit, lit);
  cloudCol *= 1.0 - contrast * 0.5 * smoothstep(0.7, 1.0, d) * cover;
  cloudCol += CouleurSoleil * pow(max(mu, 0.0), 6.0) * (1.0 - d) * d * 3.0 * sunUp * clear;
  float far = smoothstep(0.0, 0.3, dir.y);
  cloudCol = lerp(Horizon * 1.05, cloudCol, far);
  col = lerp(col, cloudCol, d * smoothstep(0.0, 0.06, dir.y) * 0.97);
}
col = lerp(Horizon * 0.92, col, smoothstep(-0.05, 0.02, dir.y));
return col * brightness;
'''
def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)

m = nouveau('M_Casa_Ciel')
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property('two_sided', True)
m.set_editor_property('is_sky', True)
cu = custom(m, CIEL, ['Vue', 'Soleil', 'Zenith', 'Horizon', 'CouleurSoleil', 'Reglages', 'Temps'])
cam = mel.create_material_expression(m, unreal.MaterialExpressionCameraVectorWS, -700, -200)
mel.connect_material_expressions(cam, '', cu, 'Vue')
mel.connect_material_expressions(vecteur(m, 'Soleil', (-0.5449, 0.6374, 0.5449), -700, -100), '', cu, 'Soleil')
mel.connect_material_expressions(vecteur(m, 'Zenith', lin('#1d5fbf'), -700, 0), '', cu, 'Zenith')
mel.connect_material_expressions(vecteur(m, 'Horizon', lin('#9ec4e8'), -700, 100), '', cu, 'Horizon')
mel.connect_material_expressions(vecteur(m, 'CouleurSoleil', lin('#fff2dc'), -700, 200), '', cu, 'CouleurSoleil')
mel.connect_material_expressions(vecteur(m, 'Reglages', (0.3, 0.45, 1.1), -700, 300), '', cu, 'Reglages')
mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionTime, -700, 400), '', cu, 'Temps')
mel.connect_material_property(cu, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(m); biblio.save_loaded_asset(m)
log('M_Casa_Ciel')

# ---------------------------------------------------------------- rendu final
RENDU = '''
// couleur de la scène (Unreal la donne pré-exposée ici : on revient aux valeurs de lumière, en unités du jeu)
float3 c = (Scene + Halo) / View.PreExposure;
// brume linéaire du jeu (THREE.Fog : smoothstep sur la profondeur vue), pas sur le ciel
float dm = Profondeur / 100.0;
float brume = Profondeur < Seuils.z ? smoothstep(ExpoBrume.y, ExpoBrume.z, dm) : 0.0;
c = lerp(c, Brume, brume);
c = min(c, 64.0);
// adaptation de l'œil du rendu GTA IV (gta4Look.js) : x (0,09 / luminance moyenne adaptée)^0,35, entre 0,8 et 1,5 ;
// la luminance moyenne vient de l'œil d'Unreal (exposition = Oeil.y / luminance)
if (Oeil.x > 0.0) c *= clamp(pow(0.09 * View.PreExposure / Oeil.y, Oeil.x), 0.8, 1.5);
// ACES de three.js (ajustement de Hill), exposition / 0,6
c *= ExpoBrume.x / 0.6;
float3 v = float3(dot(float3(0.59719, 0.35458, 0.04823), c), dot(float3(0.07600, 0.90834, 0.01566), c), dot(float3(0.02840, 0.13383, 0.83777), c));
float3 a = v * (v + 0.0245786) - 0.000090537;
float3 b = v * (0.983729 * v + 0.4329510) + 0.238081;
v = a / b;
c = saturate(float3(dot(float3(1.60475, -0.53108, -0.07367), v), dot(float3(-0.10208, 1.10813, -0.00605), v), dot(float3(-0.00327, -0.07276, 1.07602), v)));
// sRGB
c = c <= 0.0031308 ? c * 12.92 : pow(c, 1.0 / 2.4) * 1.055 - 0.055;
// étalonnage du jeu
c = c * (1.0 - Releve) + Releve;
float l = dot(c, float3(0.2126, 0.7152, 0.0722));
c *= lerp(lerp(Froid, Chaud, smoothstep(0.15, 0.6, l)), float3(1, 1, 1), smoothstep(Seuils.x, Seuils.y, l));
c = (c - 0.5) * Etalonnage.x + 0.5;
l = dot(c, float3(0.2126, 0.7152, 0.0722));
c = lerp(float3(l, l, l), c, Etalonnage.y);
float2 uv = GetViewportUV(Parameters) - 0.5;
c *= 1.0 - Etalonnage.z * smoothstep(0.25, 0.85, dot(uv, uv) * 2.2);
float2 px = Parameters.SvPosition.xy + frac(Temps * 7.13) * 91.7;
float g = frac(sin(dot(px, float2(12.9898, 78.233))) * 43758.5453) - 0.5;
c += g * Grain * (1.0 - abs(l * 2.0 - 1.0) * 0.6);
c = saturate(c);
// contrôle : exposition d'Unreal en gris dans le coin (log2 de -10 à 10)
if (Oeil.z > 0.0 && Parameters.SvPosition.x < 40.0 && Parameters.SvPosition.y < 40.0) return saturate((log2(View.PreExposure) + 10.0) / 20.0).xxx;
// table de couleurs (touche L) : 33 tranches de bleu côte à côte
if (MelangeLut > 0.0) {
  float n = TailleLut;
  float3 w = c * ((n - 1.0) / n) + 0.5 / n;
  float bz = c.z * (n - 1.0);
  float b0 = min(floor(bz), n - 2.0);
  float t = saturate(bz - b0);
  float3 s0 = Texture2DSampleLevel(Lut, LutSampler, float2((b0 + w.x) / n, w.y), 0).rgb;
  float3 s1 = Texture2DSampleLevel(Lut, LutSampler, float2((b0 + 1.0 + w.x) / n, w.y), 0).rgb;
  c = lerp(c, lerp(s0, s1, t), MelangeLut);
}
return c;
'''
m = nouveau('M_Casa_Rendu')
m.set_editor_property('material_domain', unreal.MaterialDomain.MD_POST_PROCESS)
m.set_editor_property('blendable_location', unreal.BlendableLocation.BL_REPLACING_TONEMAPPER)
cu = custom(m, RENDU, ['Scene', 'Halo', 'Profondeur', 'ExpoBrume', 'Brume', 'Etalonnage', 'Chaud', 'Froid', 'Releve', 'Seuils',
                       'Grain', 'MelangeLut', 'TailleLut', 'Temps', 'Lut', 'Oeil'])
def scene(id_, y):
    s = mel.create_material_expression(m, unreal.MaterialExpressionSceneTexture, -900, y)
    s.set_editor_property('scene_texture_id', id_)
    return s
mel.connect_material_expressions(scene(unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0, -400), 'Color', cu, 'Scene')
mel.connect_material_expressions(scene(unreal.SceneTextureId.PPI_POST_PROCESS_INPUT2, -300), 'Color', cu, 'Halo')
prof = scene(unreal.SceneTextureId.PPI_SCENE_DEPTH, -200)
masque = mel.create_material_expression(m, unreal.MaterialExpressionComponentMask, -700, -200)
masque.set_editor_property('r', True)
mel.connect_material_expressions(prof, 'Color', masque, ''); mel.connect_material_expressions(masque, '', cu, 'Profondeur')
mel.connect_material_expressions(vecteur(m, 'ExpoBrume', (1.06, 150.0, 1400.0), -900, -100), '', cu, 'ExpoBrume')
mel.connect_material_expressions(vecteur(m, 'Brume', lin('#a9c3dc'), -900, 0), '', cu, 'Brume')
mel.connect_material_expressions(vecteur(m, 'Etalonnage', (1.15, 1.18, 0.2), -900, 100), '', cu, 'Etalonnage')
mel.connect_material_expressions(vecteur(m, 'Chaud', (1.08, 1.0, 0.88), -900, 200), '', cu, 'Chaud')
mel.connect_material_expressions(vecteur(m, 'Froid', (0.95, 0.99, 1.05), -900, 300), '', cu, 'Froid')
mel.connect_material_expressions(vecteur(m, 'Releve', (0.0, 0.0, 0.0), -900, 400), '', cu, 'Releve')
mel.connect_material_expressions(vecteur(m, 'Seuils', (0.75, 0.97, 4.0e6), -900, 500), '', cu, 'Seuils')
mel.connect_material_expressions(scalaire(m, 'Grain', 0.012, -900, 600), '', cu, 'Grain')
mel.connect_material_expressions(scalaire(m, 'MelangeLut', 0.0, -900, 700), '', cu, 'MelangeLut')
mel.connect_material_expressions(scalaire(m, 'TailleLut', 33.0, -900, 800), '', cu, 'TailleLut')
mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionTime, -900, 900), '', cu, 'Temps')
mel.connect_material_expressions(vecteur(m, 'Oeil', (0.35, 0.1, 0.0), -900, 1100), '', cu, 'Oeil')
tl = mel.create_material_expression(m, unreal.MaterialExpressionTextureObjectParameter, -900, 1000)
tl.set_editor_property('parameter_name', 'Lut'); tl.set_editor_property('texture', lut)
tl.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
mel.connect_material_expressions(tl, '', cu, 'Lut')
mel.connect_material_property(cu, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(m); biblio.save_loaded_asset(m)
log('M_Casa_Rendu')
log('lumière finie')
