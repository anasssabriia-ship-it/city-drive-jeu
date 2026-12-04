# Gazon plus naturel des terre-pleins des boulevards (2026-11-12, demande de l'utilisateur : boulevard Moulay Youssef
# et les boulevards faits du même terre-plein — Sidi Mohammed Ben Abdellah, boulevard de la mosquée).
#  - M_Casa_Gazon : la texture d'herbe du jeu (assets/textures/road/grass.jpg, 4 m) posée en coordonnées du monde, à deux
#    échelles mélangées (plus de répétition visible), relief grass004, et de grandes taches d'herbe plus fraîche / plus
#    sèche (variation lente sur 20-90 m) ; un peu moins saturée que l'ancienne pelouse vert vif. Remplace M_1uh6xkr
#    (median_lawn.jpg) sur SM_sys_median_corps.
#  - touffes d'herbe en 3D (les touffes du jeu, assets/plants/grass_patch_0..3.glb, « gazon en brins » de grass.js) :
#    SM_Brins_0..3 dans /Game/Casa/Modeles, matériau M_Casa_Brins (masqué, deux faces, éclairé comme le sol) ;
#    posées par instances_bin.py (sorte gazon_brins).
# Commandlet : UnrealEditor-Cmd Casa.uproject -run=pythonscript -script=gazon_boulevards.py
import os
import unreal

JEU = r'C:\dev\game'
mel = unreal.MaterialEditingLibrary
outils = unreal.AssetToolsHelpers.get_asset_tools()
biblio = unreal.EditorAssetLibrary
TEX = '/Game/Casa/Textures/Gazon'
def log(*a): unreal.log('[casa] ' + ' '.join(str(x) for x in a))

def importer(fichier, dossier, nom):
    chemin = dossier + '/' + nom
    if biblio.does_asset_exist(chemin): biblio.delete_asset(chemin)
    t = unreal.AssetImportTask()
    t.filename = fichier; t.destination_path = dossier; t.destination_name = nom
    t.automated = True; t.replace_existing = True; t.save = True
    outils.import_asset_tasks([t])
    return unreal.load_asset(chemin)

def texture(fichier, nom, srgb=True):
    t = importer(fichier, TEX, nom)
    t.set_editor_property('srgb', srgb)
    if not srgb: t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
    biblio.save_loaded_asset(t)
    return t

herbe = texture(JEU + r'\assets\textures\road\grass.jpg', 'T_Herbe')
normale = texture(JEU + r'\assets\textures\pbr\grass004_n.jpg', 'T_Herbe_N', srgb=False)
orm = texture(JEU + r'\assets\textures\pbr\grass004_orm.jpg', 'T_Herbe_ORM', srgb=False)

def nouveau(nom, dossier='/Game/Casa/Materiaux'):
    chemin = dossier + '/' + nom
    if biblio.does_asset_exist(chemin): biblio.delete_asset(chemin)
    return outils.create_asset(nom, dossier, unreal.Material, unreal.MaterialFactoryNew())

def custom(m, code, entrees, x, y, sortie=unreal.CustomMaterialOutputType.CMOT_FLOAT3):
    cu = mel.create_material_expression(m, unreal.MaterialExpressionCustom, x, y)
    cu.set_editor_property('code', code); cu.set_editor_property('output_type', sortie)
    l = []
    for n in entrees:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); l.append(ci)
    cu.set_editor_property('inputs', l)
    return cu

def objet_texture(m, t, x, y, type_):
    o = mel.create_material_expression(m, unreal.MaterialExpressionTextureObject, x, y)
    o.set_editor_property('texture', t); o.set_editor_property('sampler_type', type_)
    return o

# ------------------------------------------------------------ gazon
# (textures lues par des nœuds de texture : Nanite refuse les lectures de texture écrites dans un nœud Custom)
COULEUR = '''
float3 c = lerp(A, B, 0.45);
float v = saturate((M1 * 0.6 + M2 * 0.4 - 0.3) * 3.0);   // grandes taches : herbe plus fraîche / plus sèche
float l = dot(c, float3(0.3, 0.59, 0.11));
c = lerp(float3(l, l, l), c, 0.78);
return c * lerp(float3(0.78, 0.95, 0.62), float3(1.0, 0.9, 0.56), v) * 0.92;
'''
NORMALE = '''
float2 n = (N.xy * 2.0 - 1.0) * 0.8;
return float3(n, sqrt(saturate(1.0 - dot(n, n))));
'''
m = nouveau('M_Casa_Gazon')
m.set_editor_property('used_with_nanite', True)   # le terre-plein est en Nanite
m.set_editor_property('two_sided', True)          # comme le matériau du jeu (doubleFace) : la pelouse a ses faces vers le bas
E = lambda c, x, y: mel.create_material_expression(m, c, x, y)
wp = E(unreal.MaterialExpressionWorldPosition, -1600, 0)
xy = E(unreal.MaterialExpressionComponentMask, -1450, 0); xy.set_editor_property('r', True); xy.set_editor_property('g', True)
mel.connect_material_expressions(wp, '', xy, '')
def uv(echelle, decalage, y):
    d = E(unreal.MaterialExpressionDivide, -1250, y); d.set_editor_property('const_b', echelle)
    mel.connect_material_expressions(xy, '', d, 'A')
    if decalage is None: return d
    k = E(unreal.MaterialExpressionConstant2Vector, -1250, y + 60); k.set_editor_property('r', decalage[0]); k.set_editor_property('g', decalage[1])
    s = E(unreal.MaterialExpressionAdd, -1100, y); mel.connect_material_expressions(d, '', s, 'A'); mel.connect_material_expressions(k, '', s, 'B')
    return s
def echant(t, coords, y, type_):
    s = E(unreal.MaterialExpressionTextureSample, -900, y); s.set_editor_property('texture', t); s.set_editor_property('sampler_type', type_)
    mel.connect_material_expressions(coords, '', s, 'UVs')
    return s
C = unreal.MaterialSamplerType.SAMPLERTYPE_COLOR; K = unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
sa = echant(herbe, uv(400.0, None, -300), -300, C)
sb = echant(herbe, uv(400.0 / 0.37, (0.31, 0.57), -150), -150, C)
s1 = echant(herbe, uv(9000.0, None, 0), 0, C)
s2 = echant(herbe, uv(2300.0, (0.5, 0.2), 150), 150, C)
sn = echant(normale, uv(200.0, None, 300), 300, K)
so = echant(orm, uv(200.0, None, 450), 450, K)
c1 = custom(m, COULEUR, ['A', 'B', 'M1', 'M2'], -400, -100)
mel.connect_material_expressions(sa, 'RGB', c1, 'A'); mel.connect_material_expressions(sb, 'RGB', c1, 'B')
mel.connect_material_expressions(s1, 'G', c1, 'M1'); mel.connect_material_expressions(s2, 'R', c1, 'M2')
c2 = custom(m, NORMALE, ['N'], -400, 250)
mel.connect_material_expressions(sn, 'RGB', c2, 'N')
rug = E(unreal.MaterialExpressionMultiply, -600, 450); rug.set_editor_property('const_b', 0.3)
mel.connect_material_expressions(so, 'G', rug, 'A')
rug2 = E(unreal.MaterialExpressionAdd, -450, 450); rug2.set_editor_property('const_b', 0.72)
mel.connect_material_expressions(rug, '', rug2, 'A')
mel.connect_material_property(c1, '', unreal.MaterialProperty.MP_BASE_COLOR)
# (pas de relief : le terre-plein n'a pas de tangentes utilisables, la normale partait de travers et reflétait le ciel)
mel.connect_material_property(rug2, '', unreal.MaterialProperty.MP_ROUGHNESS)
mel.recompile_material(m); biblio.save_loaded_asset(m)
gazon = m
log('M_Casa_Gazon')

# sur le terre-plein (emplacement de M_1uh6xkr = median_lawn.jpg)
sm = unreal.load_asset('/Game/Casa/ReperesTraites/SM_sys_median_corps')
if sm:
    mats = sm.get_editor_property('static_materials'); n = 0
    for i in range(len(mats)):
        s = mats[i]
        nom = str(s.get_editor_property('material_slot_name')).split('.')[0]
        mi = s.get_editor_property('material_interface')
        log('  emplacement', nom, mi.get_name() if mi else None)
        if nom == 'M_1uh6xkr' or (mi and mi.get_name() == 'M_1uh6xkr'):
            s.set_editor_property('material_interface', gazon); mats[i] = s; n += 1
    sm.set_editor_property('static_materials', mats); biblio.save_loaded_asset(sm, False)
    log('terre-plein : %d emplacement(s) de gazon remplacé(s)' % n)

# ------------------------------------------------------------ touffes d'herbe
b = nouveau('M_Casa_Brins')
b.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
b.set_editor_property('two_sided', True)
b.set_editor_property('tangent_space_normal', False)   # normale du sol : les brins éclairés comme la pelouse
b.set_editor_property('opacity_mask_clip_value', 0.4)
ts = mel.create_material_expression(b, unreal.MaterialExpressionTextureSampleParameter2D, -700, 0)
ts.set_editor_property('parameter_name', 'Texture')
teinte = mel.create_material_expression(b, unreal.MaterialExpressionVectorParameter, -700, -200)
teinte.set_editor_property('parameter_name', 'Teinte'); teinte.set_editor_property('default_value', unreal.LinearColor(0.62, 0.68, 0.5, 1))
mul = mel.create_material_expression(b, unreal.MaterialExpressionMultiply, -350, -100)
mel.connect_material_expressions(ts, 'RGB', mul, 'A'); mel.connect_material_expressions(teinte, '', mul, 'B')
mel.connect_material_property(mul, '', unreal.MaterialProperty.MP_BASE_COLOR)
mel.connect_material_property(ts, 'A', unreal.MaterialProperty.MP_OPACITY_MASK)
haut = mel.create_material_expression(b, unreal.MaterialExpressionConstant3Vector, -350, 150)
haut.set_editor_property('constant', unreal.LinearColor(0, 0, 1, 1))
mel.connect_material_property(haut, '', unreal.MaterialProperty.MP_NORMAL)
r = mel.create_material_expression(b, unreal.MaterialExpressionConstant, -350, 250); r.set_editor_property('r', 0.85)
mel.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
b.set_editor_property('used_with_instanced_static_meshes', True)
b.set_editor_property('used_with_nanite', True)
mel.recompile_material(b); biblio.save_loaded_asset(b)
log('M_Casa_Brins')

params = unreal.ImportAssetParameters(); params.is_automated = True; params.replace_existing = True
g = unreal.InterchangeManager.get_interchange_manager_scripted()
for i in range(4):
    nom = 'SM_Brins_%d' % i
    tx = texture(JEU + r'\assets\plants\grass_patch_%d_Image_0.png' % i, 'T_Brins_%d' % i)
    mi = '/Game/Casa/Materiaux/MI_Brins_%d' % i
    if biblio.does_asset_exist(mi): biblio.delete_asset(mi)
    inst = outils.create_asset('MI_Brins_%d' % i, '/Game/Casa/Materiaux', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    inst.set_editor_property('parent', b)
    mel.set_material_instance_texture_parameter_value(inst, 'Texture', tx)
    biblio.save_loaded_asset(inst)
    tmp = '/Game/Casa/Modeles/_brins_%d' % i
    objs = g.import_asset(tmp, unreal.InterchangeManager.create_source_data(JEU + r'\assets\plants\grass_patch_%d.glb' % i), params) or []
    for o in objs:
        if isinstance(o, unreal.StaticMesh):
            cible = '/Game/Casa/Modeles/' + nom
            if biblio.does_asset_exist(cible): biblio.delete_asset(cible)
            biblio.rename_asset(o.get_path_name().split('.')[0], cible)
            sm = unreal.load_asset(cible)
            try: sm.get_editor_property('nanite_settings').enabled = False
            except Exception: pass
            for k in range(len(sm.get_editor_property('static_materials'))): sm.set_material(k, inst)
            biblio.save_loaded_asset(sm)
            log(nom, sm.get_bounds())
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log('gazon fini')
