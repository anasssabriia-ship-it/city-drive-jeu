# Marquages lissés (2026-11-16) : après l'import des GLB de tools/marquages_lisses (Reperes/SM_marquages_lisses_m_*),
# - leurs emplacements de matériau reçoivent M_r8jhh8 (le matériau des marquages des tuiles), sans collision, sans Nanite ;
# - dans les 269 tuiles retracées, l'emplacement M_r8jhh8 (anciens marquages) reçoit M_Casa_Invisible (masqué).
# NB : un réimport de tuile + reparer_tuile.py remet M_r8jhh8 : relancer ce script ensuite.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/marquages_lisses.py
import json, os, re, unreal
biblio = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary
DOSSIER = os.environ.get('CASA_MARQ', 'assets/marquages_lisses')          # (ou assets/marquages_arrondis)
J = json.load(open(os.path.join(r'C:\dev\game', DOSSIER, 'tuiles.json')))
INV = '/Game/Casa/Materiaux/M_Casa_Invisible'
if not unreal.load_asset(INV):          # (does_asset_exist : faux au démarrage du commandlet, registre pas encore lu)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset('M_Casa_Invisible', '/Game/Casa/Materiaux', unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 0); c.set_editor_property('r', 0.)
    mel.connect_material_property(c, '', unreal.MaterialProperty.MP_OPACITY_MASK)
    mel.recompile_material(m); biblio.save_loaded_asset(m)
inv = unreal.load_asset(INV); marq = unreal.load_asset('/Game/Casa/Materiaux/M_r8jhh8')
nom = lambda t: 'SM_' + re.sub(r'[^A-Za-z0-9_]', '_', t)          # (tile_-4_-1 -> SM_tile__4__1, comme import_ville.nom_asset)
n_t = 0; manquantes = []
for t in J['tuiles']:
    sm = unreal.load_asset('/Game/Casa/Tuiles/' + nom(t))
    if not sm: manquantes.append(t); continue
    mats = sm.get_editor_property('static_materials'); ch = False
    for i in range(len(mats)):
        s = mats[i]
        if str(s.get_editor_property('material_slot_name')).split('.')[0] == 'M_r8jhh8':
            s.set_editor_property('material_interface', inv); mats[i] = s; ch = True
    if ch: sm.set_editor_property('static_materials', mats); biblio.save_loaded_asset(sm, False); n_t += 1
n_m = 0
for g in J['glb']:
    sm = unreal.load_asset('/Game/Casa/Reperes/' + nom(os.path.basename(DOSSIER) + '_' + os.path.basename(g)[:-4]))
    if not sm: continue
    mats = sm.get_editor_property('static_materials')
    for i in range(len(mats)): s = mats[i]; s.set_editor_property('material_interface', marq); mats[i] = s
    sm.set_editor_property('static_materials', mats)
    ns = sm.get_editor_property('nanite_settings'); ns.enabled = False; sm.set_editor_property('nanite_settings', ns)
    bs = sm.get_editor_property('body_setup')
    if bs: bs.set_editor_property('collision_reponse', unreal.BodyCollisionResponse.BODY_COLLISION_DISABLED); sm.set_editor_property('body_setup', bs)
    biblio.save_loaded_asset(sm, False); n_m += 1
open(r'C:\dev\game\export_unreal\marquages_lisses.txt', 'w').write('%d tuiles masquées, %d marquages réglés, manquantes %s' % (n_t, n_m, manquantes[:10]))
