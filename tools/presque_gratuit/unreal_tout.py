# « Points presque gratuits » dans Unreal (2026-11-23) — commandlet, APRÈS l'import des repères
# (mur_foret/import_unreal.py avec assets/presque_gratuit/*.glb) :
#  - textures (textures.py) -> /Game/Casa/PresqueGratuit ;
#  - M_Trottoir_Briques : briques 20 x 10 cm en coordonnées du monde, jaunes ; par cases de 120 m tirées au hasard (1 sur 5)
#    damier rouge / blanc. Le matériau des trottoirs des tuiles (M_8i8j9i) en devient l'enfant (aucun réimport de tuile) ;
#  - M_Ecume (translucide) : lignes de vagues qui avancent vers la côte et mousse au bord ; M_Gerbe : gerbes contre le mur
#    (atlas 4 x 4, phase par plan en UV1) ; Nanite coupé sur ces deux maillages (pas de translucide en Nanite) ;
#  - M_Piscine / M_Margelle + modèles SM_Piscine_A/B dans /Game/Casa/Modeles (instances median_piscine) ;
#  - M_SolFriche (comme M_SolElHank, brun) et M_Allee (briques beiges) sur les repères friches / allées du parc ;
#  - tuile tile_-1_0 réimportée (restes de trottoir neutralisés, tools/trottoirs/neutraliser.py), matériaux conservés.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/presque_gratuit/unreal_tout.py
import unreal, os
from pathlib import Path
E = unreal.MaterialEditingLibrary; lib = unreal.EditorAssetLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()
ICI = Path(r'C:\dev\game\tools\presque_gratuit'); D = '/Game/Casa/PresqueGratuit'; out = []
def log(*a): out.append(' '.join(str(x) for x in a))
def texture(nom, normale=False, donnees=False):
    t = unreal.AssetImportTask(); t.filename = str(ICI / 'textures' / (nom + '.png')); t.destination_path = D; t.destination_name = nom
    t.replace_existing = True; t.automated = True; t.save = True; tools.import_asset_tasks([t]); tx = unreal.load_asset(D + '/' + nom)
    if tx and normale: tx.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP); tx.set_editor_property('srgb', False)
    if tx and donnees: tx.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS); tx.set_editor_property('srgb', False)
    if tx: lib.save_loaded_asset(tx, False)
    log('texture', nom, bool(tx)); return tx
def materiau(nom):
    m = unreal.load_asset(D + '/' + nom) or tools.create_asset(nom, D, unreal.Material, unreal.MaterialFactoryNew())
    E.delete_all_material_expressions(m); return m
def X(m, cls, x, y, **pr):
    e = E.create_material_expression(m, cls, x, y)
    for k, v in pr.items(): e.set_editor_property(k, v)
    return e
def C(m, v, x, y):
    if isinstance(v, (int, float)): e = X(m, unreal.MaterialExpressionConstant, x, y); e.set_editor_property('r', float(v)); return e
    e = X(m, unreal.MaterialExpressionConstant3Vector, x, y); e.set_editor_property('constant', unreal.LinearColor(v[0], v[1], v[2], 1)); return e
def op(m, cls, a, b, x, y, pa='', pb=''):
    e = X(m, cls, x, y); E.connect_material_expressions(a, pa, e, 'A'); E.connect_material_expressions(b, pb, e, 'B'); return e
def un(m, cls, a, x, y, pa=''):
    e = X(m, cls, x, y); E.connect_material_expressions(a, pa, e, ''); return e
def fin(m): E.recompile_material(m); lib.save_loaded_asset(m, False); log('matériau', m.get_name())
def uv_monde(m, metres, x, y):
    wp = X(m, unreal.MaterialExpressionWorldPosition, x, y)
    rg = X(m, unreal.MaterialExpressionComponentMask, x + 150, y, r=True, g=True, b=False, a=False); E.connect_material_expressions(wp, '', rg, '')
    return op(m, unreal.MaterialExpressionDivide, rg, C(m, metres * 100.0, x + 150, y + 80), x + 300, y), rg

TB = texture('T_Trottoir_Briques', donnees=True); TBN = texture('T_Trottoir_Briques_N', normale=True)
TE = texture('T_Ecume'); TG = texture('T_Gerbe'); TP = texture('T_Piscine')

# ---------------- trottoirs en briques
m = materiau('M_Trottoir_Briques')
uv, rg = uv_monde(m, 2.0, -1600, 0)
t = X(m, unreal.MaterialExpressionTextureSample, -1200, 0, texture=TB, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS); E.connect_material_expressions(uv, '', t, 'UVs')
tn = X(m, unreal.MaterialExpressionTextureSample, -1200, 400, texture=TBN, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL); E.connect_material_expressions(uv, '', tn, 'UVs')
# case de 120 m tirée au hasard : frac(sin(dot(floor(xy / 120 m), (12.9898, 78.233))) * 43758.5)
cell = un(m, unreal.MaterialExpressionFloor, op(m, unreal.MaterialExpressionDivide, rg, C(m, 12000.0, -1400, 300), -1300, 260), -1150, 260)
k2 = X(m, unreal.MaterialExpressionConstant2Vector, -1150, 340, r=12.9898, g=78.233)
dt = op(m, unreal.MaterialExpressionDotProduct, cell, k2, -1000, 260)
sn = X(m, unreal.MaterialExpressionSine, -850, 260, period=6.2831853); E.connect_material_expressions(dt, '', sn, '')
hs = un(m, unreal.MaterialExpressionFrac, op(m, unreal.MaterialExpressionMultiply, sn, C(m, 43758.5453, -850, 340), -700, 260), -560, 260)
rw = un(m, unreal.MaterialExpressionSaturate, op(m, unreal.MaterialExpressionMultiply, op(m, unreal.MaterialExpressionSubtract, hs, C(m, 0.8, -560, 340), -430, 260), C(m, 200.0, -430, 340), -300, 260), -180, 260)
jaune = C(m, (0.62, 0.40, 0.07), -800, -200); rouge = C(m, (0.42, 0.035, 0.03), -800, -120); blanc = C(m, (0.72, 0.71, 0.68), -800, -40)
rb = X(m, unreal.MaterialExpressionLinearInterpolate, -600, -100); E.connect_material_expressions(blanc, '', rb, 'A'); E.connect_material_expressions(rouge, '', rb, 'B'); E.connect_material_expressions(t, 'G', rb, 'Alpha')
cl = X(m, unreal.MaterialExpressionLinearInterpolate, -450, -150); E.connect_material_expressions(jaune, '', cl, 'A'); E.connect_material_expressions(rb, '', cl, 'B'); E.connect_material_expressions(rw, '', cl, 'Alpha')
bc = op(m, unreal.MaterialExpressionMultiply, cl, t, -250, -100, pb='R')
E.connect_material_property(bc, '', unreal.MaterialProperty.MP_BASE_COLOR); E.connect_material_property(tn, 'RGB', unreal.MaterialProperty.MP_NORMAL)
E.connect_material_property(C(m, 0.85, -250, 100), '', unreal.MaterialProperty.MP_ROUGHNESS); fin(m)
mt = unreal.load_asset('/Game/Casa/Materiaux/M_8i8j9i')
log('M_8i8j9i', mt.get_class().get_name() if mt else None)
if isinstance(mt, unreal.MaterialInstanceConstant):
    mt.set_editor_property('parent', m); lib.save_loaded_asset(mt, False); log('M_8i8j9i -> parent M_Trottoir_Briques')

# ---------------- écume
m = materiau('M_Ecume'); m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property('two_sided', True)
tc = X(m, unreal.MaterialExpressionTextureCoordinate, -1600, 0)
u = X(m, unreal.MaterialExpressionComponentMask, -1450, -60, r=True, g=False, b=False, a=False); E.connect_material_expressions(tc, '', u, '')
v = X(m, unreal.MaterialExpressionComponentMask, -1450, 60, r=False, g=True, b=False, a=False); E.connect_material_expressions(tc, '', v, '')
tm = X(m, unreal.MaterialExpressionTime, -1450, 200)
ph = op(m, unreal.MaterialExpressionAdd, op(m, unreal.MaterialExpressionMultiply, v, C(m, 3.0, -1300, 120), -1200, 80), op(m, unreal.MaterialExpressionMultiply, tm, C(m, 0.10, -1300, 260), -1200, 220), -1050, 140)
fr = un(m, unreal.MaterialExpressionFrac, ph, -920, 140)
c2 = op(m, unreal.MaterialExpressionMultiply, fr, fr, -800, 140); c4 = op(m, unreal.MaterialExpressionMultiply, c2, c2, -680, 140); c8 = op(m, unreal.MaterialExpressionMultiply, c4, c4, -560, 140)
uvf = X(m, unreal.MaterialExpressionAppendVector, -1100, -150); E.connect_material_expressions(op(m, unreal.MaterialExpressionMultiply, u, C(m, 4.0, -1300, -160), -1200, -160), '', uvf, 'A'); E.connect_material_expressions(op(m, unreal.MaterialExpressionAdd, op(m, unreal.MaterialExpressionMultiply, v, C(m, 3.0, -1300, -60), -1200, -60), op(m, unreal.MaterialExpressionMultiply, tm, C(m, 0.05, -1300, 300), -1200, 300), -1150, -60), '', uvf, 'B')
tx = X(m, unreal.MaterialExpressionTextureSample, -900, -150, texture=TE); E.connect_material_expressions(uvf, '', tx, 'UVs')
bord = un(m, unreal.MaterialExpressionSaturate, op(m, unreal.MaterialExpressionSubtract, C(m, 1.0, -800, 300), op(m, unreal.MaterialExpressionMultiply, v, C(m, 7.0, -900, 380), -800, 380), -680, 320), -560, 320)
vag = op(m, unreal.MaterialExpressionAdd, op(m, unreal.MaterialExpressionMultiply, c8, C(m, 1.6, -560, 220), -440, 180), op(m, unreal.MaterialExpressionMultiply, bord, C(m, 1.4, -440, 380), -330, 320), -300, 220)
fondu = un(m, unreal.MaterialExpressionOneMinus, v, -440, 460)
op_ = un(m, unreal.MaterialExpressionSaturate, op(m, unreal.MaterialExpressionMultiply, op(m, unreal.MaterialExpressionMultiply, vag, tx, -200, 100, pb='A'), fondu, -80, 200), 40, 200)
E.connect_material_property(C(m, (0.92, 0.95, 0.96), 0, -100), '', unreal.MaterialProperty.MP_BASE_COLOR)
E.connect_material_property(op_, '', unreal.MaterialProperty.MP_OPACITY); E.connect_material_property(C(m, 0.6, 0, 300), '', unreal.MaterialProperty.MP_ROUGHNESS); fin(m)

# ---------------- gerbes (atlas 4 x 4, ~16 images sur 1,3 s, puis rien jusqu'à la suivante ~4,5 s)
m = materiau('M_Gerbe'); m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property('two_sided', True)
t0 = X(m, unreal.MaterialExpressionTextureCoordinate, -1600, 0)
t1 = X(m, unreal.MaterialExpressionTextureCoordinate, -1600, 200, coordinate_index=1)
p1 = X(m, unreal.MaterialExpressionComponentMask, -1450, 200, r=True, g=False, b=False, a=False); E.connect_material_expressions(t1, '', p1, '')
tm = X(m, unreal.MaterialExpressionTime, -1450, 300)
f = un(m, unreal.MaterialExpressionFrac, op(m, unreal.MaterialExpressionAdd, op(m, unreal.MaterialExpressionMultiply, tm, C(m, 0.22, -1350, 380), -1250, 320), p1, -1150, 260), -1050, 260)
img = un(m, unreal.MaterialExpressionFloor, op(m, unreal.MaterialExpressionMultiply, f, C(m, 55.0, -1050, 340), -950, 260), -850, 260)
vis = un(m, unreal.MaterialExpressionSaturate, op(m, unreal.MaterialExpressionSubtract, C(m, 16.0, -850, 340), img, -750, 300), -650, 300)
im16 = op(m, unreal.MaterialExpressionFmod, img, C(m, 16.0, -750, 200), -650, 200)
col = op(m, unreal.MaterialExpressionFmod, im16, C(m, 4.0, -600, 120), -500, 120)
row = un(m, unreal.MaterialExpressionFloor, op(m, unreal.MaterialExpressionDivide, im16, C(m, 4.0, -600, 220), -500, 220), -400, 220)
cr = X(m, unreal.MaterialExpressionAppendVector, -300, 160); E.connect_material_expressions(col, '', cr, 'A'); E.connect_material_expressions(row, '', cr, 'B')
uva = op(m, unreal.MaterialExpressionDivide, op(m, unreal.MaterialExpressionAdd, t0, cr, -200, 60), C(m, 4.0, -200, 160), -100, 60)
tg = X(m, unreal.MaterialExpressionTextureSample, 0, 60, texture=TG); E.connect_material_expressions(uva, '', tg, 'UVs')
E.connect_material_property(C(m, (0.95, 0.97, 0.98), 150, -100), '', unreal.MaterialProperty.MP_BASE_COLOR)
E.connect_material_property(op(m, unreal.MaterialExpressionMultiply, op(m, unreal.MaterialExpressionMultiply, tg, vis, 150, 60, pa='A'), C(m, 0.9, 150, 160), 280, 60), '', unreal.MaterialProperty.MP_OPACITY); fin(m)

# ---------------- piscine, margelle, friche, allée
m = materiau('M_Piscine'); tc = X(m, unreal.MaterialExpressionTextureCoordinate, -800, 0)
pn = X(m, unreal.MaterialExpressionPanner, -650, 0, speed_x=0.02, speed_y=0.015); E.connect_material_expressions(tc, '', pn, 'Coordinate')
tp = X(m, unreal.MaterialExpressionTextureSample, -450, 0, texture=TP); E.connect_material_expressions(pn, '', tp, 'UVs')
E.connect_material_property(tp, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR); E.connect_material_property(op(m, unreal.MaterialExpressionMultiply, tp, C(m, 0.12, -450, 200), -250, 120, pa='RGB'), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
E.connect_material_property(C(m, 0.05, -250, 250), '', unreal.MaterialProperty.MP_ROUGHNESS); E.connect_material_property(C(m, 0.9, -250, 320), '', unreal.MaterialProperty.MP_SPECULAR); fin(m)
m = materiau('M_Margelle'); E.connect_material_property(C(m, (0.80, 0.78, 0.72), -300, 0), '', unreal.MaterialProperty.MP_BASE_COLOR); E.connect_material_property(C(m, 0.7, -300, 120), '', unreal.MaterialProperty.MP_ROUGHNESS); fin(m)
m = materiau('M_Allee'); tc = X(m, unreal.MaterialExpressionTextureCoordinate, -800, 0)
ta = X(m, unreal.MaterialExpressionTextureSample, -600, 0, texture=TB, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS); E.connect_material_expressions(tc, '', ta, 'UVs')
E.connect_material_property(op(m, unreal.MaterialExpressionMultiply, C(m, (0.62, 0.50, 0.34), -600, -150), ta, -350, -50, pb='R'), '', unreal.MaterialProperty.MP_BASE_COLOR)
E.connect_material_property(C(m, 0.9, -350, 120), '', unreal.MaterialProperty.MP_ROUGHNESS); fin(m)
m = materiau('M_SolFriche'); tc = X(m, unreal.MaterialExpressionTextureCoordinate, -800, 0)
tf = X(m, unreal.MaterialExpressionTextureSample, -600, 0, texture=unreal.load_asset('/Game/Casa/ElHank/T_SolElHank_C')); E.connect_material_expressions(tc, '', tf, 'UVs')
tfn = X(m, unreal.MaterialExpressionTextureSample, -600, 300, texture=unreal.load_asset('/Game/Casa/ElHank/T_SolElHank_N'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL); E.connect_material_expressions(tc, '', tfn, 'UVs')
E.connect_material_property(op(m, unreal.MaterialExpressionMultiply, tf, C(m, (0.46, 0.33, 0.21), -600, -150), -350, -50, pa='RGB'), '', unreal.MaterialProperty.MP_BASE_COLOR)
E.connect_material_property(tfn, 'RGB', unreal.MaterialProperty.MP_NORMAL); E.connect_material_property(C(m, 0.95, -350, 150), '', unreal.MaterialProperty.MP_ROUGHNESS); fin(m)

# ---------------- affectation aux maillages
M = {n: unreal.load_asset(D + '/' + n) for n in ('M_Ecume', 'M_Gerbe', 'M_Piscine', 'M_Margelle', 'M_Allee', 'M_SolFriche')}
def affecter(chemin, table, sans_nanite=False):
    sm = unreal.load_asset(chemin)
    if not sm: log('ABSENT', chemin); return
    sl = sm.get_editor_property('static_materials')
    for i, s in enumerate(sl):
        nom = str(s.get_editor_property('material_slot_name')).lower()
        for k, mat in table.items():
            if k in nom: s.set_editor_property('material_interface', M[mat]); sl[i] = s
    sm.set_editor_property('static_materials', sl)
    if sans_nanite:
        ns = sm.get_editor_property('nanite_settings'); ns.enabled = False; sm.set_editor_property('nanite_settings', ns)
    sm.set_editor_property('body_setup', sm.get_editor_property('body_setup'))
    lib.save_loaded_asset(sm, False); log('affecté', chemin, [str(s.get_editor_property('material_slot_name')) for s in sl])
R = '/Game/Casa/Reperes/SM_presque_gratuit_'
affecter(R + 'ecume', {'ecume': 'M_Ecume'}, True); affecter(R + 'gerbes', {'gerbe': 'M_Gerbe'}, True)
affecter(R + 'friches', {'friche': 'M_SolFriche'}); affecter(R + 'allees_parc', {'allee': 'M_Allee'})
# modèles des piscines
params = unreal.ImportAssetParameters(); params.is_automated = True; params.replace_existing = True
params.override_pipelines.append(unreal.SoftObjectPath('/Game/Casa/Pipelines/P_sansmat_simple'))
g = unreal.InterchangeManager.get_interchange_manager_scripted()
for nom in ('SM_Piscine_A', 'SM_Piscine_B'):
    objs = g.import_asset('/Game/Casa/Modeles', unreal.InterchangeManager.create_source_data(str(ICI / 'modeles' / (nom + '.glb'))), params) or []
    sms = [o for o in objs if isinstance(o, unreal.StaticMesh)]
    if sms and sms[0].get_path_name().split('.')[0] != '/Game/Casa/Modeles/' + nom:
        if lib.does_asset_exist('/Game/Casa/Modeles/' + nom) and sms[0].get_name() != nom: lib.delete_asset('/Game/Casa/Modeles/' + nom)
        lib.rename_asset(sms[0].get_path_name().split('.')[0], '/Game/Casa/Modeles/' + nom)
    affecter('/Game/Casa/Modeles/' + nom, {'piscine': 'M_Piscine', 'margelle': 'M_Margelle'}, True)
# tuile tile_-1_0 sans les restes de trottoir
sm = unreal.load_asset('/Game/Casa/Tuiles/SM_tile__1_0')
if sm:
    avant = {str(s.material_slot_name): s.material_interface for s in sm.get_editor_property('static_materials')}
    sm.get_editor_property('asset_import_data').scripted_add_filename(r'C:\dev\game\export_unreal\tuiles\tile_-1_0.glb', 0, '')
    p = unreal.ImportAssetParameters(); p.is_automated = True; p.override_pipelines.append(unreal.SoftObjectPath('/Game/Casa/Pipelines/P_sansmat_simple'))
    ok = g.reimport_asset(sm, p); sl = sm.get_editor_property('static_materials'); manque = []
    for i, s in enumerate(sl):
        n = str(s.material_slot_name); b = n.rstrip('0123456789').rstrip('_.')
        mm = avant.get(n) or avant.get(b)
        if mm: s.set_editor_property('material_interface', mm); sl[i] = s
        else: manque.append(n)
    sm.set_editor_property('static_materials', sl); lib.save_loaded_asset(sm, False); log('tuile tile_-1_0 réimportée', ok, 'emplacements sans matériau', manque)
else: log('SM_tile__1_0 ABSENT')
Path(r'C:\dev\game\tools\presque_gratuit\unreal_tout.txt').write_text('\n'.join(out), encoding='utf8')
