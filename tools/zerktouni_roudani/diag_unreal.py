# Diagnostic (2026-12-04) : acteurs du niveau dont les bornes couvrent les îlots 4 / 5 et les croissants 6 / 7 (tracés de
# l'utilisateur) -> tools/zerktouni_roudani/diag_unreal.txt. Éditeur fermé, puis :
#   UnrealEditor.exe C:\dev\Casa\Casa.uproject -ExecCmds="py C:/dev/game/tools/zerktouni_roudani/diag_unreal.py" -unattended -nosplash
import os, sys, traceback
os.environ['CASA_ETAPES'] = 'aucune'; os.environ['CASA_REFAIRE'] = '0'
sys.path.insert(0, r'C:\dev\game\tools\unreal')
import unreal
out = []
PTS = {'ilot4': (-570, 72), 'ilot5': (-612, 70), 'crois6': (-579.5, 52.5), 'crois7': (-216.5, -107.5)}
try:
    import import_ville as iv
    iv.faire_niveau(); iv.tout_charger()
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        try: o, e = a.get_actor_bounds(False)
        except Exception: continue
        for k, (x, z) in PTS.items():
            X, Y = x * 100, z * 100
            if abs(X - o.x) <= e.x + 50 and abs(Y - o.y) <= e.y + 50:
                desc = []
                for c in a.get_components_by_class(unreal.StaticMeshComponent):
                    sm = c.get_editor_property('static_mesh'); n = c.get_num_materials() if sm else 0
                    mats = [c.get_material(i).get_name() if c.get_material(i) else '-' for i in range(n)]
                    inst = c.get_instance_count() if isinstance(c, unreal.InstancedStaticMeshComponent) else ''
                    desc.append('%s%s %s' % (sm.get_path_name() if sm else None, (' x%d' % inst) if inst != '' else '', mats[:6]))
                out.append('%s | %s | %s | taille %.0fx%.0f m | z %.1f..%.1f | %s | %s' % (k, a.get_actor_label(), a.get_class().get_name(), e.x / 50, e.y / 50,
                           (o.z - e.z) / 100, (o.z + e.z) / 100, a.get_folder_path(), ' ; '.join(desc[:8])))
except Exception:
    out.append(traceback.format_exc())
open(r'C:\dev\game\tools\zerktouni_roudani\diag_unreal.txt', 'w', encoding='utf-8').write('\n'.join(out) + '\nFINI\n')
unreal.SystemLibrary.quit_editor()
