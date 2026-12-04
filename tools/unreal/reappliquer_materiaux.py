# Réapplique la table des matériaux (MI M_xxx) aux emplacements des tuiles et repères traités (2026-11-12).
# Recréer les matériaux (CASA_REFAIRE_ETAPES=materiaux) après l'import des tuiles coupe les liens : les
# emplacements retombent sur le matériau par défaut (damier WorldGrid). Commandlet :
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/reappliquer_materiaux.py
import json, os, time
import unreal
EXPORT = os.environ.get('CASA_EXPORT', r'C:\dev\game\export_unreal')
table = json.load(open(os.path.join(EXPORT, 'manifeste.json'), encoding='utf8'))['materiaux']
reg = unreal.AssetRegistryHelpers.get_asset_registry()
biblio = unreal.EditorAssetLibrary
t0 = time.time(); mis = {}; n_mesh = n_slot = 0; absents = set()
for dossier in ('/Game/Casa/Tuiles', '/Game/Casa/ReperesTraites', '/Game/Casa/Reperes', '/Game/Casa/Modeles'):
    for a in reg.get_assets_by_path(dossier, True):
        if str(a.asset_class_path.asset_name) != 'StaticMesh': continue
        sm = a.get_asset(); mats = sm.get_editor_property('static_materials'); change = False
        for i in range(len(mats)):
            s = mats[i]   # (copie : on la remet dans le tableau après modification)
            base = str(s.get_editor_property('material_slot_name')).split('.')[0]
            if base not in table: continue
            if base not in mis: mis[base] = unreal.load_asset('/Game/Casa/Materiaux/' + base)
            mi = mis[base]
            if not mi: absents.add(base); continue
            if s.get_editor_property('material_interface') != mi:
                s.set_editor_property('material_interface', mi); mats[i] = s; change = True; n_slot += 1
        if change:
            sm.set_editor_property('static_materials', mats); biblio.save_loaded_asset(sm, False); n_mesh += 1
            if n_mesh % 25 == 0: unreal.log('[casa] %5.0f s  %d meshes, %d emplacements' % (time.time() - t0, n_mesh, n_slot))
unreal.log('[casa] %5.0f s  fini : %d meshes, %d emplacements réappliqués, MI absentes %s' % (time.time() - t0, n_mesh, n_slot, sorted(absents)[:20]))
