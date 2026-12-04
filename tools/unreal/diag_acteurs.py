import os, sys
os.environ['CASA_ETAPES'] = 'aucune'; os.environ['CASA_REFAIRE'] = '0'
sys.path.insert(0, r'C:\dev\game\tools\unreal')
import unreal
L = []
try:
    import import_ville as iv
    iv.faire_niveau(); iv.tout_charger()
    for a in iv.acteurs.get_all_level_actors():
        lab = a.get_actor_label()
        if any(k in lab for k in ('escalier', 'mur_vegetalise', 'mur_blanc', 'tile__5__2')):
            t = a.get_actor_transform()
            c = a.get_component_by_class(unreal.StaticMeshComponent); m = c.get_editor_property('static_mesh') if c else None
            L.append('%s | %s | mesh %s | visible %s | z %.0f' % (lab, a.get_class().get_name(), m.get_path_name() if m else None, c.is_visible() if c else None, t.translation.z))
except Exception as e:
    import traceback; L.append(traceback.format_exc())
open(r'C:\dev\game\tools\unreal\diag_acteurs.txt', 'w', encoding='utf8').write('\n'.join(L))
unreal.SystemLibrary.quit_editor()
