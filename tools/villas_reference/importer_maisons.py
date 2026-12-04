# Réimport des 50 maisons à grandes fenêtres (tools/villas_reference/maisons/maison_NN.glb) dans les SM_Maison_NN existants
# (/Game/Casa/VillasCotieresVille/Modeles), mêmes matériaux par emplacement que l'import de Codex (importer_modeles.py) ;
# la menuiserie (ct_menuiserie) reçoit le bois sombre ct_bois_2. Les portails ne sont pas touchés.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/villas_reference/importer_maisons.py
import unreal, json
from pathlib import Path
ICI = Path(r'C:\dev\game\tools\villas_reference'); dossier = '/Game/Casa/VillasCotieresVille'
canon = json.loads(Path(r'C:\dev\game\resultats_codex\catalogue_50_villas_cotieres\import_unreal.json').read_text())['shared_materials']
canon['ct_menuiserie'] = canon['ct_bois_2']
mgr = unreal.InterchangeManager.get_interchange_manager_scripted(); out = []
for i in range(1, 51):
    rec = ICI / 'maisons' / ('modele_%02d.json' % i)
    if not rec.exists(): out.append('%02d absent' % i); continue
    pal = json.loads(rec.read_text())['palette']; cible = dossier + '/Modeles/SM_Maison_%02d' % i; m = unreal.load_asset(cible)
    p = unreal.ImportAssetParameters(); p.is_automated = True; p.override_pipelines.append(unreal.SoftObjectPath('/Game/Casa/Pipelines/P_sansmat_simple'))
    if m: p.reimport_asset = m; p.reimport_source_index = 0
    objs = mgr.import_asset(dossier + '/Imports/Maison%02d' % i, mgr.create_source_data(str(ICI / 'maisons' / ('maison_%02d.glb' % i))), p)
    ms = [o for o in objs if isinstance(o, unreal.StaticMesh)]
    if len(ms) != 1: out.append('%02d RATÉ %d' % (i, len(ms))); continue
    m = ms[0]
    if m.get_path_name().split('.')[0] != cible: unreal.EditorAssetLibrary.rename_asset(m.get_path_name(), cible); m = unreal.load_asset(cible)
    slots = m.get_editor_property('static_materials'); manque = []
    for k in range(len(slots)):
        s = slots[k]; role = str(s.material_slot_name); key = role + ('|' + pal if role in ('stuc_blanc', 'enduit_sable') else '')
        mat = unreal.load_asset(canon[key]) if key in canon else None
        if not mat: manque.append(key); continue
        s.set_editor_property('material_interface', mat); slots[k] = s
    m.set_editor_property('static_materials', slots)
    ns = m.get_editor_property('nanite_settings'); ns.set_editor_property('enabled', False); m.set_editor_property('nanite_settings', ns)
    m.get_editor_property('body_setup').set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    unreal.EditorAssetLibrary.save_loaded_asset(m, False); out.append('%02d ok %s' % (i, ('MANQUE ' + ','.join(manque)) if manque else ''))
(ICI / 'importer_maisons.txt').write_text('\n'.join(out), encoding='utf8')
