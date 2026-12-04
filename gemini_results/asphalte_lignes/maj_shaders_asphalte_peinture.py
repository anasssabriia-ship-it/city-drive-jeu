"""Met a jour les shaders asphalte (M_Casa_Asphalte) et cree le shader peinture routiere usee (M_Casa_Marquage)
avec textures 2K sans couture (fissures organiques ramifiees + pores d'agregats mineraux + usure peinture).
Conserve 100% de MPC_Casa_Meteo (Pluie + Nuit + flaques + ondulations de gouttes) et supprime les carres artificiels."""
import unreal
from pathlib import Path

SRC_DIR = Path(r'C:\Users\anass\.gemini\antigravity-cli\brain\5a871494-13b6-43e6-8d8c-e101fbe994bd\scratch\asphalte_sd')
TEX_DST = '/Game/Casa/Textures/AsphalteSD'
lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()

def log(m):
    unreal.log('[asphalte-sd] ' + str(m))

mpc = unreal.load_asset('/Game/Casa/Effets/MPC_Casa_Meteo')
if not mpc:
    raise RuntimeError('MPC_Casa_Meteo introuvable')

# 1. Import des 2 textures 2K non-VT
tasks = []
for name in ('T_Casa_Fissures_M', 'T_Casa_Fissures_N'):
    t = unreal.AssetImportTask()
    t.filename = str(SRC_DIR / (name + '.png'))
    t.destination_path = TEX_DST
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    tasks.append(t)
at.import_asset_tasks(tasks)

tex_m = unreal.load_asset(TEX_DST + '/T_Casa_Fissures_M')
tex_m.set_editor_property('virtual_texture_streaming', False)
tex_m.set_editor_property('srgb', False)
tex_m.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
tex_m.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD)
lib.save_loaded_asset(tex_m, False)

tex_n = unreal.load_asset(TEX_DST + '/T_Casa_Fissures_N')
tex_n.set_editor_property('virtual_texture_streaming', False)
tex_n.set_editor_property('srgb', False)
tex_n.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
tex_n.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
lib.save_loaded_asset(tex_n, False)
log('Textures 2K importees: T_Casa_Fissures_M + T_Casa_Fissures_N')

F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT1
F2 = unreal.CustomMaterialOutputType.CMOT_FLOAT2
F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT3
F4 = unreal.CustomMaterialOutputType.CMOT_FLOAT4

def make_custom(mat, code, inputs, out_type, x, y):
    c = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, x, y)
    c.set_editor_property('code', code)
    c.set_editor_property('output_type', out_type)
    ins = []
    for nm in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property('input_name', nm)
        ins.append(ci)
    c.set_editor_property('inputs', ins)
    return c

def make_tex_sample(mat, tex_obj, uvs, x, y, stype):
    s = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, x, y)
    s.set_editor_property('texture', tex_obj)
    s.set_editor_property('sampler_type', stype)
    mel.connect_material_expressions(uvs, '', s, 'UVs')
    return s

# ==============================================================================
# 2. REBUILD M_Casa_Asphalte (Sleeping Dogs + Fissures 2 octaves + Grain + Pluie)
# ==============================================================================
CHEM_ASPH = '/Game/Casa/Materiaux/M_Casa_Asphalte'
if lib.does_asset_exist(CHEM_ASPH):
    lib.delete_asset(CHEM_ASPH)
m = at.create_asset('M_Casa_Asphalte', '/Game/Casa/Materiaux', unreal.Material, unreal.MaterialFactoryNew())
E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)

def ps(nom, v, x, y):
    e = E(unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property('parameter_name', nom)
    e.set_editor_property('default_value', float(v))
    return e

def pv(nom, v, x, y):
    e = E(unreal.MaterialExpressionVectorParameter, x, y)
    e.set_editor_property('parameter_name', nom)
    e.set_editor_property('default_value', unreal.LinearColor(*v))
    return e

wp0 = E(unreal.MaterialExpressionWorldPosition, -2500, 0)
uv = make_custom(m, 'return float2(WP.x / 1620.0, WP.y / 810.0);', ['WP'], F2, -2100, 0)
mel.connect_material_expressions(wp0, '', uv, 'WP')

P = {n: ps(n, v, -2100, 150 + 85 * k) for k, (n, v) in enumerate((
    ('RepeatU', 1), ('RepeatV', 1), ('OffsetU', 0), ('OffsetV', 0), ('FlipV', 0),
    ('BandeMin', .3), ('BandeMax', .7), ('DetailU', 8), ('DetailV', 4)
))}
base_uv = 'float2 r = float2(UV.x * RU + OU, UV.y * RV + OV); r.y = lerp(r.y, 1 - r.y, F);'
c_coul = make_custom(m, base_uv + ' float t = frac(r.y * 0.5) * 2; return float2(r.x, lerp(B0, B1, 1 - abs(t - 1)));',
                     ['UV', 'RU', 'RV', 'OU', 'OV', 'F', 'B0', 'B1'], F2, -1700, 0)
c_det = make_custom(m, base_uv + ' return r * float2(DU, DV);', ['UV', 'RU', 'RV', 'OU', 'OV', 'F', 'DU', 'DV'], F2, -1700, 350)
for c, extra in ((c_coul, (('B0', 'BandeMin'), ('B1', 'BandeMax'))), (c_det, (('DU', 'DetailU'), ('DV', 'DetailV')))):
    mel.connect_material_expressions(uv, '', c, 'UV')
    for n, p in (('RU', 'RepeatU'), ('RV', 'RepeatV'), ('OU', 'OffsetU'), ('OV', 'OffsetV'), ('F', 'FlipV')) + extra:
        mel.connect_material_expressions(P[p], '', c, n)

def tex_param(nom, defaut, uvs, y, typ=None):
    e = E(unreal.MaterialExpressionTextureSampleParameter2D, -1300, y)
    e.set_editor_property('parameter_name', nom)
    e.set_editor_property('texture', unreal.load_asset(defaut))
    if typ is not None:
        e.set_editor_property('sampler_type', typ)
    mel.connect_material_expressions(uvs, '', e, 'UVs')
    return e

blanc = '/Engine/EngineResources/WhiteSquareTexture'
blanc_lin = '/Game/Casa/Textures/T_blanc_lineaire'
if not unreal.load_asset(blanc_lin):
    lib.duplicate_asset(blanc, blanc_lin)

t_coul = tex_param('BaseColorTex', blanc, c_coul, -400)
t_orm = tex_param('ORMTex', blanc_lin, c_det, 100, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
t_nor = tex_param('NormalTex', '/Engine/EngineMaterials/DefaultNormal', c_det, 450, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)

# UVs monde pour fissures (2 octaves tournees anti-repetition : 7.0 m et 12.8 m) + grain fin mineral (1.4 m)
wp_sd = E(unreal.MaterialExpressionWorldPosition, -1800, 900)
uv_crack1 = make_custom(m, 'return WP.xy / 700.0;', ['WP'], F2, -1500, 750)
uv_crack2 = make_custom(m, 'float2 p = WP.xy / 1280.0; return float2(p.x * 0.78 - p.y * 0.62, p.x * 0.62 + p.y * 0.78) + float2(0.37, 0.19);', ['WP'], F2, -1500, 900)
uv_grain = make_custom(m, 'return WP.xy / 145.0;', ['WP'], F2, -1500, 1050)
mel.connect_material_expressions(wp_sd, '', uv_crack1, 'WP')
mel.connect_material_expressions(wp_sd, '', uv_crack2, 'WP')
mel.connect_material_expressions(wp_sd, '', uv_grain, 'WP')

s_cr1 = make_tex_sample(m, tex_m, uv_crack1, -1200, 720, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
s_cr2 = make_tex_sample(m, tex_m, uv_crack2, -1200, 920, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
s_gr  = make_tex_sample(m, tex_m, uv_grain,  -1200, 1120, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
s_nr_cr = make_tex_sample(m, tex_n, uv_crack1, -1200, 1340, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
s_nr_gr = make_tex_sample(m, tex_n, uv_grain,  -1200, 1540, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)

# Macro-variation organique (huile, macro-tonalite, plaques d'egout, flaques de pluie — PLUS DE CARRES ARTIFICIELS!)
fx = make_custom(m, '''
float2 g = WP.xy / 100.0;
#define H21(p) frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453)
float o = 0, a = 0.5; float2 q = g * 0.21 + 13.0;
for (int k = 0; k < 4; k++) { float2 j = floor(q), h = frac(q); h = h * h * (3 - 2 * h);
  o += a * lerp(lerp(H21(j), H21(j + float2(1, 0)), h.x), lerp(H21(j + float2(0, 1)), H21(j + float2(1, 1)), h.x), h.y); q *= 2.03; a *= 0.5; }
float huile = smoothstep(0.68, 0.87, o);
float2 cel = floor(g / 28.0); float hc = H21(cel + 7.3);
float2 ctr = cel * 28.0 + 14.0 + (float2(H21(cel + 1.7), H21(cel + 4.1)) - 0.5) * 18.0;
float plaque = step(0.45, hc) * (1 - smoothstep(0.30, 0.33, length(g - ctr)));
float m = 0, b = 0.5; float2 r2 = g / 38.0 + 3.7;
for (int k2 = 0; k2 < 3; k2++) { float2 j = floor(r2), h = frac(r2); h = h * h * (3 - 2 * h);
  m += b * lerp(lerp(H21(j), H21(j + float2(1, 0)), h.x), lerp(H21(j + float2(0, 1)), H21(j + float2(1, 1)), h.x), h.y); r2 *= 2.1; b *= 0.5; }
// Zones d'enrobe repare organiques (sans bords carres artificiels!)
float rep = smoothstep(0.66, 0.78, m);
// Masque de flaques d eau (echelle 6-14 m)
float fl = 0, fa = 0.55; float2 pq = g * 0.11 + 41.2;
for (int k3 = 0; k3 < 3; k3++) { float2 j = floor(pq), h = frac(pq); h = h * h * (3 - 2 * h);
  fl += fa * lerp(lerp(H21(j), H21(j + float2(1, 0)), h.x), lerp(H21(j + float2(0, 1)), H21(j + float2(1, 1)), h.x), h.y); pq *= 2.15; fa *= 0.45; }
float flaque = smoothstep(0.50, 0.72, fl);
float c0 = (0.86 + m * 0.26 - huile * 0.13) * (1.0 - rep * 0.14);
return float4(c0, (1.0 - huile * 0.30) * (1.0 - rep * 0.08), plaque, flaque);
''', ['WP'], F4, -1200, 1780)
mel.connect_material_expressions(wp_sd, '', fx, 'WP')

# Combiner fissures 2 octaves modulees organiquement par usure macro + grain mineral serre
crack_comb = make_custom(m, '''
float wear = C1.z * 0.55 + C2.z * 0.45;
// Variation naturelle : certaines zones tres fissurees, d'autres plus recentes (Sleeping Dogs)
float zone_f = lerp(0.32, 1.0, smoothstep(0.24, 0.78, C2.z));
float cr = saturate(max(C1.x, C2.x * 0.80) * zone_f);
float pore = GR.y;
// Modulation albedo : grain sel/poivre mineral net + fissures sombres marquees
float al = (0.82 + pore * 0.36) * (0.90 + wear * 0.18) * (1.0 - 0.72 * cr);
// Modulation roughness : pores plus mats, sommets de gravier satines, fissures tres mates
float rg = saturate(lerp(0.92, 0.62, pore) + cr * 0.22);
return float3(al, rg, cr);
''', ['C1', 'C2', 'GR'], F3, -850, 880)
mel.connect_material_expressions(s_cr1, 'RGB', crack_comb, 'C1')
mel.connect_material_expressions(s_cr2, 'RGB', crack_comb, 'C2')
mel.connect_material_expressions(s_gr,  'RGB', crack_comb, 'GR')

mpc_pluie = E(unreal.MaterialExpressionCollectionParameter, -900, 1450)
mpc_pluie.set_editor_property('collection', mpc)
mpc_pluie.set_editor_property('parameter_name', 'Pluie')

# BaseColor final
teinte = pv('Tint', (0.72, 0.74, 0.77, 1.0), -900, -550)
fonte = pv('CouleurPlaque', (0.11, 0.11, 0.105, 1.0), -900, -350)
bc_node = make_custom(m, '''
float3 base = TC * TT * FX.x * SD.x;
float3 col = lerp(base, FP, FX.z);
float wet = lerp(1.0, 0.56 - FX.w * 0.16, P);
return col * wet;
''', ['TC', 'TT', 'FX', 'SD', 'FP', 'P'], F3, -300, -300)
mel.connect_material_expressions(t_coul, 'RGB', bc_node, 'TC')
mel.connect_material_expressions(teinte, '', bc_node, 'TT')
mel.connect_material_expressions(fx, '', bc_node, 'FX')
mel.connect_material_expressions(crack_comb, '', bc_node, 'SD')
mel.connect_material_expressions(fonte, '', bc_node, 'FP')
mel.connect_material_expressions(mpc_pluie, '', bc_node, 'P')
mel.connect_material_property(bc_node, '', unreal.MaterialProperty.MP_BASE_COLOR)

# Metallic
metal = ps('Metalness', 0.0, -700, 150)
mel.connect_material_property(metal, '', unreal.MaterialProperty.MP_METALLIC)

# Roughness (Sec : grain + fissures + huile ; Pluie : bitume humide + flaques miroir)
rugo = ps('Roughness', 0.80, -700, 260)
rough_node = make_custom(m, '''
float r_sec = saturate(ORM.y * RG * FX.y * lerp(0.88, 1.12, SD.y));
float r_wet = lerp(0.24, 0.055, FX.w);
return lerp(r_sec, r_wet, P);
''', ['ORM', 'RG', 'FX', 'SD', 'P'], F1, -300, 220)
mel.connect_material_expressions(t_orm, 'RGB', rough_node, 'ORM')
mel.connect_material_expressions(rugo, '', rough_node, 'RG')
mel.connect_material_expressions(fx, '', rough_node, 'FX')
mel.connect_material_expressions(crack_comb, '', rough_node, 'SD')
mel.connect_material_expressions(mpc_pluie, '', rough_node, 'P')
mel.connect_material_property(rough_node, '', unreal.MaterialProperty.MP_ROUGHNESS)

# AO (assombrit les fissures + ORM.x)
ao_node = make_custom(m, 'return saturate(ORM.x * (1.0 - SD.z * 0.65));', ['ORM', 'SD'], F1, -300, 380)
mel.connect_material_expressions(t_orm, 'RGB', ao_node, 'ORM')
mel.connect_material_expressions(crack_comb, '', ao_node, 'SD')
mel.connect_material_property(ao_node, '', unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)

# Normal (Base normal + grain 2.6m + fissures creusees 7.0m + 2-octave rain ripples dans flaques!)
nscale = ps('NormalScale', 0.90, -700, 560)
temps = E(unreal.MaterialExpressionTime, -900, 1600)
rip_code = '''
// 1. Combiner normale de base + grain mineral fin + sillons de fissures
float3 n = normalize(float3(
    NB.xy * NS * 0.55 + NGR.xy * 0.72 + NCR.xy * (0.45 + SD.z * 0.95),
    max(0.15, NB.z)
));
// 2. Flaques lisses + ondulations animees de gouttes de pluie (Sleeping Dogs V7 conserve!)
float mask = saturate(FX.w * P);
if (mask > 0.01) {
    float2 g = WP.xy / 100.0;
    float2 rn = float2(0.0, 0.0);
    for (int oct = 0; oct < 2; oct++) {
        float sc = oct == 0 ? 1.55 : 2.95;
        float2 uv2 = g * sc + (oct == 0 ? float2(0.0, 0.0) : float2(7.3, 11.1));
        float2 cell = floor(uv2);
        float2 loc = frac(uv2) - 0.5;
        float h1 = frac(sin(dot(cell, float2(127.1, 311.7))) * 43758.5453);
        float h2 = frac(sin(dot(cell, float2(269.5, 183.3))) * 43758.5453);
        float h3 = frac(sin(dot(cell, float2(419.2, 371.9))) * 43758.5453);
        float2 ofs = (float2(h1, h2) - 0.5) * 0.42;
        float2 d = loc - ofs;
        float dist = length(d) + 0.0001;
        float ph = frac(TM * (1.25 + h3 * 0.55) + h1 * 6.283);
        float rad = ph * 0.46;
        float env = (1.0 - ph) * exp(-abs(dist - rad) * 26.0) * smoothstep(0.46, 0.04, dist);
        float wave = cos((dist - rad) * 58.0) * env;
        rn += (d / dist) * wave * (oct == 0 ? 0.24 : 0.14);
    }
    float3 flat_n = normalize(float3(rn.x, rn.y, 1.0));
    n = normalize(lerp(n, flat_n, mask * 0.92));
}
return n;
'''
n_fin = make_custom(m, rip_code, ['NB', 'NS', 'NGR', 'NCR', 'SD', 'FX', 'P', 'WP', 'TM'], F3, -250, 650)
mel.connect_material_expressions(t_nor, 'RGB', n_fin, 'NB')
mel.connect_material_expressions(nscale, '', n_fin, 'NS')
mel.connect_material_expressions(s_nr_gr, 'RGB', n_fin, 'NGR')
mel.connect_material_expressions(s_nr_cr, 'RGB', n_fin, 'NCR')
mel.connect_material_expressions(crack_comb, '', n_fin, 'SD')
mel.connect_material_expressions(fx, '', n_fin, 'FX')
mel.connect_material_expressions(mpc_pluie, '', n_fin, 'P')
mel.connect_material_expressions(wp_sd, '', n_fin, 'WP')
mel.connect_material_expressions(temps, '', n_fin, 'TM')
mel.connect_material_property(n_fin, '', unreal.MaterialProperty.MP_NORMAL)

mel.recompile_material(m)
lib.save_loaded_asset(m, False)
log('M_Casa_Asphalte compile et sauvegarde OK')

# Mettre a jour M_102865n et M_MR_Plaque (tonalite charbon Sleeping Dogs coherente, plus de noir bouche!)
for mp, tint_val, rough_val, nsc_val in (
    ('/Game/Casa/Materiaux/M_102865n', (0.72, 0.74, 0.77, 1.0), 0.80, 0.90),
    ('/Game/Casa/Materiaux/M_MR_Plaque', (0.75, 0.76, 0.79, 1.0), 0.80, 0.90),
):
    mi = unreal.load_asset(mp)
    if mi:
        mi.set_editor_property('parent', m)
        mel.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(*tint_val))
        mel.set_material_instance_scalar_parameter_value(mi, 'Roughness', rough_val)
        mel.set_material_instance_scalar_parameter_value(mi, 'NormalScale', nsc_val)
        mel.update_material_instance(mi)
        lib.save_loaded_asset(mi, False)
        log(f'{mi.get_name()} mis a jour (Tint={tint_val[:3]}, Rough={rough_val})')

# ==============================================================================
# 3. CREER M_Casa_Marquage (Peinture usee + pores asphalte + fissures partagees!)
# ==============================================================================
CHEM_MARQ = '/Game/Casa/Materiaux/M_Casa_Marquage'
if lib.does_asset_exist(CHEM_MARQ):
    lib.delete_asset(CHEM_MARQ)
mm = at.create_asset('M_Casa_Marquage', '/Game/Casa/Materiaux', unreal.Material, unreal.MaterialFactoryNew())
mm.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
mm.set_editor_property('opacity_mask_clip_value', 0.34)
EM = lambda cls, x, y: mel.create_material_expression(mm, cls, x, y)

wp_m = EM(unreal.MaterialExpressionWorldPosition, -1600, 0)
# MEMES UVs monde exactes que M_Casa_Asphalte -> les fissures traversent asphalte + peinture sans decalage!
u_cr1 = make_custom(mm, 'return WP.xy / 700.0;', ['WP'], F2, -1300, -150)
u_cr2 = make_custom(mm, 'float2 p = WP.xy / 1280.0; return float2(p.x * 0.78 - p.y * 0.62, p.x * 0.62 + p.y * 0.78) + float2(0.37, 0.19);', ['WP'], F2, -1300, 0)
u_gr  = make_custom(mm, 'return WP.xy / 110.0;', ['WP'], F2, -1300, 150)
u_wr  = make_custom(mm, 'return WP.xy / 320.0 + float2(0.13, 0.41);', ['WP'], F2, -1300, 300)
for u_n in (u_cr1, u_cr2, u_gr, u_wr):
    mel.connect_material_expressions(wp_m, '', u_n, 'WP')

sm_cr1 = make_tex_sample(mm, tex_m, u_cr1, -1000, -220, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
sm_cr2 = make_tex_sample(mm, tex_m, u_cr2, -1000, -20,  unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
sm_gr  = make_tex_sample(mm, tex_m, u_gr,  -1000, 180,  unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
sm_wr  = make_tex_sample(mm, tex_m, u_wr,  -1000, 380,  unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
sm_ngr = make_tex_sample(mm, tex_n, u_gr,  -1000, 600,  unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
sm_ncr = make_tex_sample(mm, tex_n, u_cr1, -1000, 800,  unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)

p_tint = EM(unreal.MaterialExpressionVectorParameter, -700, -420)
p_tint.set_editor_property('parameter_name', 'Tint')
p_tint.set_editor_property('default_value', unreal.LinearColor(0.70, 0.68, 0.62, 1.0))

p_wear = EM(unreal.MaterialExpressionScalarParameter, -700, -240)
p_wear.set_editor_property('parameter_name', 'Usure')
p_wear.set_editor_property('default_value', 1.0)

mpc_p2 = EM(unreal.MaterialExpressionCollectionParameter, -700, -100)
mpc_p2.set_editor_property('collection', mpc)
mpc_p2.set_editor_property('parameter_name', 'Pluie')

# BaseColor : peinture usee/salie avec vrais grains sombres d'asphalte qui transparaissent + fissures profondes (comme la photo!)
paint_bc = make_custom(mm, '''
float zone_f = lerp(0.32, 1.0, smoothstep(0.24, 0.78, C2.z));
float cr = saturate(max(C1.x, C2.x * 0.80) * zone_f);
float pore = GR.y * 0.65 + WR.y * 0.35;
float wear = WR.z * 0.55 + C2.z * 0.45;
// Melange peinture usee / fond bitume sombre dans les pores et rayures de pneus (photo de reference!)
float3 asph_bleed = float3(0.11, 0.115, 0.125);
float3 paint_col = TT * lerp(0.66, 1.04, wear);
float grain_mix = smoothstep(0.22, 0.68, pore * 0.78 + wear * 0.34);
float3 col = lerp(asph_bleed, paint_col, grain_mix);
// Fissures sombres qui fendent nettement la peinture en continuite de la route
col *= (1.0 - 0.86 * cr);
// Assombrissement naturel sous la pluie
col *= lerp(1.0, 0.58, P);
return col;
''', ['C1', 'C2', 'GR', 'WR', 'TT', 'P'], F3, -350, -180)
for src, pin in ((sm_cr1, 'C1'), (sm_cr2, 'C2'), (sm_gr, 'GR'), (sm_wr, 'WR')):
    mel.connect_material_expressions(src, 'RGB', paint_bc, pin)
mel.connect_material_expressions(p_tint, '', paint_bc, 'TT')
mel.connect_material_expressions(mpc_p2, '', paint_bc, 'P')
mel.connect_material_property(paint_bc, '', unreal.MaterialProperty.MP_BASE_COLOR)

paint_mask = make_custom(mm, '''
float zone_f = lerp(0.32, 1.0, smoothstep(0.24, 0.78, C2.z));
float cr = saturate(max(C1.x, C2.x * 0.80) * zone_f);
float pore = GR.y * 0.65 + WR.y * 0.35;
float wear = WR.z * 0.55 + C2.z * 0.45;
// Micro-pores d'asphalte + usure + fissures decoupent reellement la peinture (alpha mask organique)
float cov = saturate((pore * 0.72 + wear * 0.50 - 0.30 * US) * 2.15);
cov *= (1.0 - smoothstep(0.24, 0.68, cr));
return cov;
''', ['C1', 'C2', 'GR', 'WR', 'US'], F1, -350, 80)
for src, pin in ((sm_cr1, 'C1'), (sm_cr2, 'C2'), (sm_gr, 'GR'), (sm_wr, 'WR')):
    mel.connect_material_expressions(src, 'RGB', paint_mask, pin)
mel.connect_material_expressions(p_wear, '', paint_mask, 'US')
mel.connect_material_property(paint_mask, '', unreal.MaterialProperty.MP_OPACITY_MASK)

paint_rough = make_custom(mm, '''
float cr = saturate(max(C1.x, C2.x * 0.85));
float r_sec = saturate(lerp(0.86, 0.62, GR.y * 0.6 + WR.z * 0.4) + cr * 0.15);
return lerp(r_sec, 0.18, P);
''', ['C1', 'C2', 'GR', 'WR', 'P'], F1, -350, 280)
for src, pin in ((sm_cr1, 'C1'), (sm_cr2, 'C2'), (sm_gr, 'GR'), (sm_wr, 'WR')):
    mel.connect_material_expressions(src, 'RGB', paint_rough, pin)
mel.connect_material_expressions(mpc_p2, '', paint_rough, 'P')
mel.connect_material_property(paint_rough, '', unreal.MaterialProperty.MP_ROUGHNESS)

paint_norm = make_custom(mm, '''
float cr = saturate(max(C1.x, C2.x * 0.85));
return normalize(float3(NGR.xy * 0.85 + NCR.xy * (0.45 + cr * 0.90), max(0.20, NGR.z)));
''', ['C1', 'C2', 'NGR', 'NCR'], F3, -350, 520)
mel.connect_material_expressions(sm_cr1, 'RGB', paint_norm, 'C1')
mel.connect_material_expressions(sm_cr2, 'RGB', paint_norm, 'C2')
mel.connect_material_expressions(sm_ngr, 'RGB', paint_norm, 'NGR')
mel.connect_material_expressions(sm_ncr, 'RGB', paint_norm, 'NCR')
mel.connect_material_property(paint_norm, '', unreal.MaterialProperty.MP_NORMAL)

mel.recompile_material(mm)
lib.save_loaded_asset(mm, False)
log('M_Casa_Marquage compile et sauvegarde OK')

# Reparenter M_r8jhh8 (peinture routiere blanche usee) sur M_Casa_Marquage !
mi_marq = unreal.load_asset('/Game/Casa/Materiaux/M_r8jhh8')
if mi_marq:
    mi_marq.set_editor_property('parent', mm)
    mel.set_material_instance_vector_parameter_value(mi_marq, 'Tint', unreal.LinearColor(0.71, 0.69, 0.63, 1.0))
    mel.set_material_instance_scalar_parameter_value(mi_marq, 'Usure', 1.0)
    mel.update_material_instance(mi_marq)
    lib.save_loaded_asset(mi_marq, False)
    log('M_r8jhh8 reparente sur M_Casa_Marquage (blanc casse use + pores + fissures)')

unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log('SHADERS_ASPHALTE_PEINTURE_OK')
