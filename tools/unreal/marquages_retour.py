# (2026-11-16, l'utilisateur : « les lignes sont mal faites, reviens à la version précédente ») : M_r8jhh8 remis sur les
# tuiles (anciens marquages) ; les acteurs SM_marquages_lisses_* sont supprimés par import_unreal (CASA_SUPPRIMER).
import json, re, unreal
J = json.load(open(r'C:\dev\game\assets\marquages_lisses\tuiles.json')); marq = unreal.load_asset('/Game/Casa/Materiaux/M_r8jhh8'); n = 0
for t in J['tuiles']:
    sm = unreal.load_asset('/Game/Casa/Tuiles/SM_' + re.sub(r'[^A-Za-z0-9_]', '_', t))
    if not sm: continue
    mats = sm.get_editor_property('static_materials'); ch = False
    for i in range(len(mats)):
        s = mats[i]
        if str(s.get_editor_property('material_slot_name')).split('.')[0] == 'M_r8jhh8' and s.get_editor_property('material_interface') != marq:
            s.set_editor_property('material_interface', marq); mats[i] = s; ch = True
    if ch: sm.set_editor_property('static_materials', mats); unreal.EditorAssetLibrary.save_loaded_asset(sm, False); n += 1
open(r'C:\dev\game\export_unreal\marquages_retour.txt', 'w').write('%d tuiles : anciens marquages remis' % n)
