# L'asphalte des rues comme dans le jeu three.js avant la migration (2026-11-15, l'utilisateur ; règle src/main.js:163 et
# correction de Codex du 2026-10-29 : src/retexture.js, src/surfaceFx.js 'streetWorld'). Les UV des tuiles sont déjà
# continues dans le monde (x / 16,2 ; z / 8,1) ; ce qui manquait dans M_Casa_Maitre :
#   - la photo repliée sur sa bande centrale (V entre 0,3 et 0,7, en triangle) : plus de caniveaux tous les 8 m ;
#   - normale et rugosité de détail (asphalt026c) répétées 8 x 4 fois par carreau de photo (~2 m) ;
#   - grain fin, taches d'huile, plaques de fonte rondes (grille de 24 m), d'après la position dans le monde.
# Crée /Game/Casa/Materiaux/M_Casa_Asphalte (mêmes noms de paramètres que le maître) et y rattache l'instance des rues
# M_102865n (textures, teinte, rugosité gardées).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/asphalte.py
import unreal
biblio = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; outils = unreal.AssetToolsHelpers.get_asset_tools()
CHEMIN = '/Game/Casa/Materiaux/M_Casa_Asphalte'
if biblio.does_asset_exist(CHEMIN): biblio.delete_asset(CHEMIN)
m = outils.create_asset('M_Casa_Asphalte', '/Game/Casa/Materiaux', unreal.Material, unreal.MaterialFactoryNew())
E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
def ps(nom, v, x, y):
    e = E(unreal.MaterialExpressionScalarParameter, x, y); e.set_editor_property('parameter_name', nom); e.set_editor_property('default_value', v); return e
def pv(nom, v, x, y):
    e = E(unreal.MaterialExpressionVectorParameter, x, y); e.set_editor_property('parameter_name', nom); e.set_editor_property('default_value', unreal.LinearColor(*v)); return e
def custom(code, entrees, sortie, x, y):
    c = E(unreal.MaterialExpressionCustom, x, y); c.set_editor_property('code', code); c.set_editor_property('output_type', sortie)
    ins = []
    for n in entrees:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
    c.set_editor_property('inputs', ins); return c
F2 = unreal.CustomMaterialOutputType.CMOT_FLOAT2; F4 = unreal.CustomMaterialOutputType.CMOT_FLOAT4
# (2026-11-16, l'utilisateur : « améliore l'asphalte ») UV tirées de la position dans le monde (m / 16,2 et m / 8,1 comme
# les UV des tuiles) : celles des tuiles changent d'orientation d'un triangle à l'autre (losanges dès qu'il y a du relief)
wp0 = E(unreal.MaterialExpressionWorldPosition, -2400, 0)
uv = custom('return float2(WP.x / 1620.0, WP.y / 810.0);', ['WP'], F2, -2000, 0)
mel.connect_material_expressions(wp0, '', uv, 'WP')
P = {n: ps(n, v, -2000, 150 + 90 * k) for k, (n, v) in enumerate((('RepeatU', 1), ('RepeatV', 1), ('OffsetU', 0), ('OffsetV', 0), ('FlipV', 0),
                                                                  ('BandeMin', .3), ('BandeMax', .7), ('DetailU', 8), ('DetailV', 4)))}
base = 'float2 r = float2(UV.x * RU + OU, UV.y * RV + OV); r.y = lerp(r.y, 1 - r.y, F);'
c_coul = custom(base + ' float t = frac(r.y * 0.5) * 2; return float2(r.x, lerp(B0, B1, 1 - abs(t - 1)));',
                ['UV', 'RU', 'RV', 'OU', 'OV', 'F', 'B0', 'B1'], F2, -1600, 0)
c_det = custom(base + ' return r * float2(DU, DV);', ['UV', 'RU', 'RV', 'OU', 'OV', 'F', 'DU', 'DV'], F2, -1600, 400)
for c, extra in ((c_coul, (('B0', 'BandeMin'), ('B1', 'BandeMax'))), (c_det, (('DU', 'DetailU'), ('DV', 'DetailV')))):
    mel.connect_material_expressions(uv, '', c, 'UV')
    for n, p in (('RU', 'RepeatU'), ('RV', 'RepeatV'), ('OU', 'OffsetU'), ('OV', 'OffsetV'), ('F', 'FlipV')) + extra:
        mel.connect_material_expressions(P[p], '', c, n)
def tex(nom, defaut, uvs, y, typ=None):
    e = E(unreal.MaterialExpressionTextureSampleParameter2D, -1200, y); e.set_editor_property('parameter_name', nom)
    e.set_editor_property('texture', unreal.load_asset(defaut))
    if typ is not None: e.set_editor_property('sampler_type', typ)
    mel.connect_material_expressions(uvs, '', e, 'UVs'); return e
blanc = '/Engine/EngineResources/WhiteSquareTexture'
t_coul = tex('BaseColorTex', blanc, c_coul, -300)
blanc_lineaire = '/Game/Casa/Textures/T_blanc_lineaire'
tl = unreal.load_asset(blanc_lineaire) or biblio.duplicate_asset(blanc, blanc_lineaire)
if not tl: raise RuntimeError('Texture blanche lineaire introuvable')
tl.set_editor_property('srgb', False)
tl.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
biblio.save_loaded_asset(tl, False)
t_orm = tex('ORMTex', blanc_lineaire, c_det, 200, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
t_nor = tex('NormalTex', '/Engine/EngineMaterials/DefaultNormal', c_det, 600, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
# effets de la rue, d'après la position dans le monde (m) : grain, huile, plaques de fonte (surfaceFx.js streetWorld)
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
float anneau = plaque * smoothstep(0.26, 0.30, length(g - ctr));
// (2026-11-16) grandes variations (vieilli / refait, 30-60 m) et rapiéçages rectangulaires plus sombres (grille de 9 m)
float m = 0, b = 0.5; float2 r2 = g / 45.0 + 3.7;
for (int k2 = 0; k2 < 3; k2++) { float2 j = floor(r2), h = frac(r2); h = h * h * (3 - 2 * h);
  m += b * lerp(lerp(H21(j), H21(j + float2(1, 0)), h.x), lerp(H21(j + float2(0, 1)), H21(j + float2(1, 1)), h.x), h.y); r2 *= 2.1; b *= 0.5; }
float2 pc = floor(g / 9.0); float hp = H21(pc + 21.3);
float2 pl = frac(g / 9.0) - 0.5; float2 ps = 0.12 + float2(H21(pc + 5.1), H21(pc + 8.9)) * 0.3;
float rapiece = step(0.86, hp) * step(abs(pl.x), ps.x) * step(abs(pl.y), ps.y);
float c0 = (1 + (gr - 0.5) * 0.09 - huile * 0.14) * (0.86 + m * 0.28) * (1 - rapiece * 0.22);
return float4(c0, (1 - huile * 0.35) * (1 - rapiece * 0.1), plaque, anneau);
''', ['WP'], F4, -1200, 900)
mel.connect_material_expressions(wp, '', fx, 'WP')
mk = lambda x, y: E(unreal.MaterialExpressionComponentMask, x, y)
def masque(r, g, b, a, y):
    e = mk(-900, y); e.set_editor_property('r', r); e.set_editor_property('g', g); e.set_editor_property('b', b); e.set_editor_property('a', a)
    mel.connect_material_expressions(fx, '', e, ''); return e
f_coul, f_rug, f_pl = masque(True, False, False, False, 850), masque(False, True, False, False, 950), masque(False, False, True, False, 1050)
teinte = pv('Tint', (1, 1, 1, 1), -900, -500)
m1 = E(unreal.MaterialExpressionMultiply, -700, -350); mel.connect_material_expressions(t_coul, 'RGB', m1, 'A'); mel.connect_material_expressions(teinte, '', m1, 'B')
m2 = E(unreal.MaterialExpressionMultiply, -500, -350); mel.connect_material_expressions(m1, '', m2, 'A'); mel.connect_material_expressions(f_coul, '', m2, 'B')
fonte = pv('CouleurPlaque', (.10, .10, .095, 1), -700, -150)
l1 = E(unreal.MaterialExpressionLinearInterpolate, -300, -300); mel.connect_material_expressions(m2, '', l1, 'A'); mel.connect_material_expressions(fonte, '', l1, 'B'); mel.connect_material_expressions(f_pl, '', l1, 'Alpha')
mel.connect_material_property(l1, '', unreal.MaterialProperty.MP_BASE_COLOR)
rug = ps('Roughness', .85, -900, 150)   # (2026-11-17) rugosite de base 0.85 (asphalte + usure), plus lisible que 0.98
r1 = E(unreal.MaterialExpressionMultiply, -700, 200); mel.connect_material_expressions(t_orm, 'G', r1, 'A'); mel.connect_material_expressions(rug, '', r1, 'B')
r2 = E(unreal.MaterialExpressionMultiply, -500, 200); mel.connect_material_expressions(r1, '', r2, 'A'); mel.connect_material_expressions(f_rug, '', r2, 'B')
rp = E(unreal.MaterialExpressionConstant, -500, 320); rp.set_editor_property('r', .55)
r3 = E(unreal.MaterialExpressionLinearInterpolate, -300, 200); mel.connect_material_expressions(r2, '', r3, 'A'); mel.connect_material_expressions(rp, '', r3, 'B'); mel.connect_material_expressions(f_pl, '', r3, 'Alpha')
mel.connect_material_property(r3, '', unreal.MaterialProperty.MP_ROUGHNESS)
met = ps('Metalness', 0, -900, 450); mm = E(unreal.MaterialExpressionMultiply, -500, 450)
mel.connect_material_expressions(t_orm, 'B', mm, 'A'); mel.connect_material_expressions(met, '', mm, 'B')
mel.connect_material_property(mm, '', unreal.MaterialProperty.MP_METALLIC)
plat = E(unreal.MaterialExpressionConstant3Vector, -900, 700); plat.set_editor_property('constant', unreal.LinearColor(0, 0, 1, 1))
ns = ps('NormalScale', .55, -900, 780); ln = E(unreal.MaterialExpressionLinearInterpolate, -300, 650)   # (2026-11-17) : 0.55 comme l'instance optimisee (diag_asphalte)
mel.connect_material_expressions(plat, '', ln, 'A'); mel.connect_material_expressions(t_nor, 'RGB', ln, 'B'); mel.connect_material_expressions(ns, '', ln, 'Alpha')
mel.connect_material_property(ln, '', unreal.MaterialProperty.MP_NORMAL)
m.set_editor_property('tangent_space_normal', False)   # (2026-11-16) normale en espace monde : la texture est posée en X/Y du monde
for prop in ('used_with_nanite', 'used_with_instanced_static_meshes'):
    try: m.set_editor_property(prop, True)
    except Exception: pass
mel.recompile_material(m); biblio.save_loaded_asset(m)
# l'instance des rues
mi = unreal.load_asset('/Game/Casa/Materiaux/M_102865n')
mi.set_editor_property('parent', m)
mel.update_material_instance(mi); biblio.save_loaded_asset(mi)
unreal.log('[asphalte] M_Casa_Asphalte créé, M_102865n rattaché à %s' % mi.get_editor_property('parent').get_name())
