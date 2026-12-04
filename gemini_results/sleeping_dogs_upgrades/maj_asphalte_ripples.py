"""Enrichit /Game/Casa/Materiaux/M_Casa_Asphalte avec des ondulations proceduraux de gouttes de pluie
(rain ripples animes dans les flaques actives quand MPC_Casa_Meteo.Pluie > 0), inspirees de Sleeping Dogs.
Conserve MPC_Casa_Meteo (Pluie + Nuit) intact et un rendu sec 100% identique quand Pluie == 0."""
import unreal
from pathlib import Path

OUT = Path(r'C:\dev\game\gemini_results\sleeping_dogs_upgrades\asphalte_ripples.txt')
OUT.parent.mkdir(parents=True, exist_ok=True)
log = []

biblio = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
outils = unreal.AssetToolsHelpers.get_asset_tools()

mpc = unreal.load_asset('/Game/Casa/Effets/MPC_Casa_Meteo')
if not mpc:
    raise RuntimeError('MPC_Casa_Meteo introuvable')
log.append('MPC_Casa_Meteo charge (Pluie + Nuit conserves)')

CHEMIN = '/Game/Casa/Materiaux/M_Casa_Asphalte'
if biblio.does_asset_exist(CHEMIN):
    biblio.delete_asset(CHEMIN)
m = outils.create_asset('M_Casa_Asphalte', '/Game/Casa/Materiaux', unreal.Material, unreal.MaterialFactoryNew())
E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)


def ps(nom, v, x, y):
    e = E(unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property('parameter_name', nom)
    e.set_editor_property('default_value', v)
    return e


def pv(nom, v, x, y):
    e = E(unreal.MaterialExpressionVectorParameter, x, y)
    e.set_editor_property('parameter_name', nom)
    e.set_editor_property('default_value', unreal.LinearColor(*v))
    return e


def custom(code, entrees, sortie, x, y):
    c = E(unreal.MaterialExpressionCustom, x, y)
    c.set_editor_property('code', code)
    c.set_editor_property('output_type', sortie)
    ins = []
    for n in entrees:
        ci = unreal.CustomInput()
        ci.set_editor_property('input_name', n)
        ins.append(ci)
    c.set_editor_property('inputs', ins)
    return c


F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT1
F2 = unreal.CustomMaterialOutputType.CMOT_FLOAT2
F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT3
F4 = unreal.CustomMaterialOutputType.CMOT_FLOAT4

wp0 = E(unreal.MaterialExpressionWorldPosition, -2400, 0)
uv = custom('return float2(WP.x / 1620.0, WP.y / 810.0);', ['WP'], F2, -2000, 0)
mel.connect_material_expressions(wp0, '', uv, 'WP')

P = {n: ps(n, v, -2000, 150 + 90 * k) for k, (n, v) in enumerate((
    ('RepeatU', 1), ('RepeatV', 1), ('OffsetU', 0), ('OffsetV', 0), ('FlipV', 0),
    ('BandeMin', .3), ('BandeMax', .7), ('DetailU', 8), ('DetailV', 4)
))}
base = 'float2 r = float2(UV.x * RU + OU, UV.y * RV + OV); r.y = lerp(r.y, 1 - r.y, F);'
c_coul = custom(base + ' float t = frac(r.y * 0.5) * 2; return float2(r.x, lerp(B0, B1, 1 - abs(t - 1)));',
                ['UV', 'RU', 'RV', 'OU', 'OV', 'F', 'B0', 'B1'], F2, -1600, 0)
c_det = custom(base + ' return r * float2(DU, DV);', ['UV', 'RU', 'RV', 'OU', 'OV', 'F', 'DU', 'DV'], F2, -1600, 400)
for c, extra in ((c_coul, (('B0', 'BandeMin'), ('B1', 'BandeMax'))), (c_det, (('DU', 'DetailU'), ('DV', 'DetailV')))):
    mel.connect_material_expressions(uv, '', c, 'UV')
    for n, p in (('RU', 'RepeatU'), ('RV', 'RepeatV'), ('OU', 'OffsetU'), ('OV', 'OffsetV'), ('F', 'FlipV')) + extra:
        mel.connect_material_expressions(P[p], '', c, n)


def tex(nom, defaut, uvs, y, typ=None):
    e = E(unreal.MaterialExpressionTextureSampleParameter2D, -1200, y)
    e.set_editor_property('parameter_name', nom)
    e.set_editor_property('texture', unreal.load_asset(defaut))
    if typ is not None:
        e.set_editor_property('sampler_type', typ)
    mel.connect_material_expressions(uvs, '', e, 'UVs')
    return e


blanc = '/Engine/EngineResources/WhiteSquareTexture'
t_coul = tex('BaseColorTex', blanc, c_coul, -300)
blanc_lineaire = '/Game/Casa/Textures/T_blanc_lineaire'
tl = unreal.load_asset(blanc_lineaire) or biblio.duplicate_asset(blanc, blanc_lineaire)
t_orm = tex('ORMTex', blanc_lineaire, c_det, 200, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
t_nor = tex('NormalTex', '/Engine/EngineMaterials/DefaultNormal', c_det, 600, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)

wp = E(unreal.MaterialExpressionWorldPosition, -1600, 900)
fx = custom('''
float2 g = WP.xy / 100.0;
#define H21(p) frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453)
float2 i = floor(g * 27.0), f = frac(g * 27.0); f = f * f * (3 - 2 * f);
float gr = lerp(lerp(H21(i), H21(i + float2(1, 0)), f.x), lerp(H21(i + float2(0, 1)), H21(i + float2(1, 1)), f.x), f.y);
float o = 0, a = 0.5; float2 q = g * 0.23 + 13.0;
for (int k = 0; k < 4; k++) { float2 j = floor(q), h = frac(q); h = h * h * (3 - 2 * h);
  o += a * lerp(lerp(H21(j), H21(j + float2(1, 0)), h.x), lerp(H21(j + float2(0, 1)), H21(j + float2(1, 1)), h.x), h.y); q *= 2.03; a *= 0.5; }
float huile = smoothstep(0.67, 0.86, o);
float2 cel = floor(g / 24.0); float hc = H21(cel + 7.3);
float2 ctr = cel * 24.0 + 12.0 + (float2(H21(cel + 1.7), H21(cel + 4.1)) - 0.5) * 16.0;
float plaque = step(0.35, hc) * (1 - smoothstep(0.32, 0.34, length(g - ctr)));
float m = 0, b = 0.5; float2 r2 = g / 45.0 + 3.7;
for (int k2 = 0; k2 < 3; k2++) { float2 j = floor(r2), h = frac(r2); h = h * h * (3 - 2 * h);
  m += b * lerp(lerp(H21(j), H21(j + float2(1, 0)), h.x), lerp(H21(j + float2(0, 1)), H21(j + float2(1, 1)), h.x), h.y); r2 *= 2.1; b *= 0.5; }
float2 pc = floor(g / 9.0); float hp = H21(pc + 21.3);
float2 pl = frac(g / 9.0) - 0.5; float2 ps = 0.12 + float2(H21(pc + 5.1), H21(pc + 8.9)) * 0.3;
float rapiece = step(0.86, hp) * step(abs(pl.x), ps.x) * step(abs(pl.y), ps.y);
// Masque de flaques d eau (echelle 6-14 m) dans le canal A
float fl = 0, fa = 0.55; float2 pq = g * 0.11 + 41.2;
for (int k3 = 0; k3 < 3; k3++) { float2 j = floor(pq), h = frac(pq); h = h * h * (3 - 2 * h);
  fl += fa * lerp(lerp(H21(j), H21(j + float2(1, 0)), h.x), lerp(H21(j + float2(0, 1)), H21(j + float2(1, 1)), h.x), h.y); pq *= 2.15; fa *= 0.45; }
float flaque = smoothstep(0.50, 0.72, fl);
float c0 = (1 + (gr - 0.5) * 0.09 - huile * 0.14) * (0.86 + m * 0.28) * (1 - rapiece * 0.22);
return float4(c0, (1 - huile * 0.35) * (1 - rapiece * 0.1), plaque, flaque);
''', ['WP'], F4, -1200, 900)
mel.connect_material_expressions(wp, '', fx, 'WP')

mk = lambda x, y: E(unreal.MaterialExpressionComponentMask, x, y)


def masque(r, g, b, a, y):
    e = mk(-900, y)
    e.set_editor_property('r', r); e.set_editor_property('g', g); e.set_editor_property('b', b); e.set_editor_property('a', a)
    mel.connect_material_expressions(fx, '', e, '')
    return e


f_coul = masque(True, False, False, False, 850)
f_rug = masque(False, True, False, False, 950)
f_pl = masque(False, False, True, False, 1050)
f_flaq = masque(False, False, False, True, 1150)

mpc_pluie = E(unreal.MaterialExpressionCollectionParameter, -900, 1300)
mpc_pluie.set_editor_property('collection', mpc)
mpc_pluie.set_editor_property('parameter_name', 'Pluie')

flaq_act = E(unreal.MaterialExpressionMultiply, -600, 1200)
mel.connect_material_expressions(f_flaq, '', flaq_act, 'A')
mel.connect_material_expressions(mpc_pluie, '', flaq_act, 'B')

# BaseColor (assombrissement naturel sur chaussee mouillee)
teinte = pv('Tint', (1, 1, 1, 1), -900, -500)
m1 = E(unreal.MaterialExpressionMultiply, -700, -350)
mel.connect_material_expressions(t_coul, 'RGB', m1, 'A'); mel.connect_material_expressions(teinte, '', m1, 'B')
m2 = E(unreal.MaterialExpressionMultiply, -500, -350)
mel.connect_material_expressions(m1, '', m2, 'A'); mel.connect_material_expressions(f_coul, '', m2, 'B')
fonte = pv('CouleurPlaque', (.10, .10, .095, 1), -700, -150)
l1 = E(unreal.MaterialExpressionLinearInterpolate, -300, -300)
mel.connect_material_expressions(m2, '', l1, 'A'); mel.connect_material_expressions(fonte, '', l1, 'B'); mel.connect_material_expressions(f_pl, '', l1, 'Alpha')

wet_dark = custom('return lerp(1.0, 0.56 - FL * 0.16, P);', ['P', 'FL'], F1, -300, -120)
mel.connect_material_expressions(mpc_pluie, '', wet_dark, 'P')
mel.connect_material_expressions(f_flaq, '', wet_dark, 'FL')
bc_fin = E(unreal.MaterialExpressionMultiply, -80, -260)
mel.connect_material_expressions(l1, '', bc_fin, 'A'); mel.connect_material_expressions(wet_dark, '', bc_fin, 'B')
mel.connect_material_property(bc_fin, '', unreal.MaterialProperty.MP_BASE_COLOR)

# Roughness (0.85 sec -> 0.22 asphalte mouille / 0.04 flaques miroir)
rug = ps('Roughness', .85, -900, 150)
r1 = E(unreal.MaterialExpressionMultiply, -700, 200)
mel.connect_material_expressions(t_orm, 'G', r1, 'A'); mel.connect_material_expressions(rug, '', r1, 'B')
r2 = E(unreal.MaterialExpressionMultiply, -500, 200)
mel.connect_material_expressions(r1, '', r2, 'A'); mel.connect_material_expressions(f_rug, '', r2, 'B')
rp = E(unreal.MaterialExpressionConstant, -500, 320); rp.set_editor_property('r', .55)
r3 = E(unreal.MaterialExpressionLinearInterpolate, -300, 200)
mel.connect_material_expressions(r2, '', r3, 'A'); mel.connect_material_expressions(rp, '', r3, 'B'); mel.connect_material_expressions(f_pl, '', r3, 'Alpha')

r_wet = custom('return lerp(DR, lerp(0.22, 0.04, FL), P);', ['DR', 'P', 'FL'], F1, -80, 200)
mel.connect_material_expressions(r3, '', r_wet, 'DR')
mel.connect_material_expressions(mpc_pluie, '', r_wet, 'P')
mel.connect_material_expressions(f_flaq, '', r_wet, 'FL')
mel.connect_material_property(r_wet, '', unreal.MaterialProperty.MP_ROUGHNESS)

# Specular (boost reflets Fresnel sur asphalte mouille)
spec_wet = custom('return lerp(0.50, 0.78, P);', ['P'], F1, -80, 360)
mel.connect_material_expressions(mpc_pluie, '', spec_wet, 'P')
mel.connect_material_property(spec_wet, '', unreal.MaterialProperty.MP_SPECULAR)

# Metallic
met = ps('Metalness', 0, -900, 450)
mm = E(unreal.MaterialExpressionMultiply, -500, 450)
mel.connect_material_expressions(t_orm, 'B', mm, 'A'); mel.connect_material_expressions(met, '', mm, 'B')
mel.connect_material_property(mm, '', unreal.MaterialProperty.MP_METALLIC)

# Normal : asphalte sec + ondulations concentriques de gouttes de pluie (rain ripples) dans les flaques
plat = E(unreal.MaterialExpressionConstant3Vector, -900, 700)
plat.set_editor_property('constant', unreal.LinearColor(0, 0, 1, 1))
ns = ps('NormalScale', .55, -900, 780)
ln = E(unreal.MaterialExpressionLinearInterpolate, -300, 650)
mel.connect_material_expressions(plat, '', ln, 'A'); mel.connect_material_expressions(t_nor, 'RGB', ln, 'B'); mel.connect_material_expressions(ns, '', ln, 'Alpha')

temps = E(unreal.MaterialExpressionTime, -900, 1460)
ripples = custom('''
// (2026-11-30, Sleeping Dogs V7) 2 octaves d ondulations concentriques de gouttes de pluie sur flaques
if (P <= 0.01) return float3(0.0, 0.0, 1.0);
float2 p1 = WP.xy * 0.022;
float2 p2 = WP.xy * 0.037 + float2(17.3, 9.1);
float2 gnorm = float2(0.0, 0.0);
[unroll]
for (int layer = 0; layer < 2; layer++) {
    float2 p = (layer == 0) ? p1 : p2;
    float2 cell = floor(p);
    float2 f = frac(p) - 0.5;
    float h = frac(sin(dot(cell, float2(127.1, 311.7))) * 43758.5453);
    float2 jitter = (float2(frac(h * 19.7), frac(h * 41.3)) - 0.5) * 0.42;
    float2 d = f - jitter;
    float dist = length(d) + 1e-4;
    float phase = frac(T * (1.25 + 0.45 * layer) + h);
    float radius = phase * 0.46;
    float ring = sin((dist - radius) * 42.0) * exp(-abs(dist - radius) * 14.0) * (1.0 - phase) * smoothstep(0.0, 0.08, phase);
    gnorm += (d / dist) * ring * (layer == 0 ? 0.16 : 0.11);
}
return normalize(float3(gnorm * P, 1.0));
''', ['WP', 'T', 'P'], F3, -380, 1340)
mel.connect_material_expressions(wp, '', ripples, 'WP')
mel.connect_material_expressions(temps, '', ripples, 'T')
mel.connect_material_expressions(mpc_pluie, '', ripples, 'P')

ln_wet = E(unreal.MaterialExpressionLinearInterpolate, -80, 650)
mel.connect_material_expressions(ln, '', ln_wet, 'A'); mel.connect_material_expressions(ripples, '', ln_wet, 'B'); mel.connect_material_expressions(flaq_act, '', ln_wet, 'Alpha')
mel.connect_material_property(ln_wet, '', unreal.MaterialProperty.MP_NORMAL)

m.set_editor_property('tangent_space_normal', False)
for prop in ('used_with_nanite', 'used_with_instanced_static_meshes'):
    try:
        m.set_editor_property(prop, True)
    except Exception:
        pass
mel.recompile_material(m)
ok_m = biblio.save_loaded_asset(m, False)
log.append(f'MAT {CHEMIN} (+RainRipples) -> {ok_m}')

mi = unreal.load_asset('/Game/Casa/Materiaux/M_102865n')
if mi:
    mi.set_editor_property('parent', m)
    mel.set_material_instance_scalar_parameter_value(mi, 'NormalScale', .55)
    mel.set_material_instance_scalar_parameter_value(mi, 'Roughness', .85)
    mel.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(.40, .42, .45, 1))
    mel.update_material_instance(mi)
    ok_mi = biblio.save_loaded_asset(mi, False)
    log.append(f'MI M_102865n -> {ok_mi}')
else:
    log.append('WARN M_102865n introuvable')

if ok_m:
    log.append('ASPHALTE_RIPPLES_OK')
OUT.write_text('\n'.join(log), encoding='utf8')
unreal.SystemLibrary.quit_editor()
