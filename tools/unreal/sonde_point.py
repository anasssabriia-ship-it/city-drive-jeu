# Liste ce qui se trouve autour d'un point du niveau (acteurs et instances), pour trouver l'origine d'un objet vu en capture.
#   CASA_POINT="-453360,345040,2500" UnrealEditor.exe Casa.uproject -ExecCmds="py C:/dev/game/tools/unreal/sonde_point.py"
import os, sys
os.environ['CASA_ETAPES'] = 'aucune'; os.environ['CASA_REFAIRE'] = '0'
sys.path.insert(0, r'C:\dev\game\tools\unreal')
import unreal
x, y, r = [float(v) for v in os.environ.get('CASA_POINT', '-453360,345040,2500').split(',')]
L = []
try:
    import import_ville as iv
    iv.faire_niveau(); iv.tout_charger()
    for a in iv.acteurs.get_all_level_actors():
        o, e = a.get_actor_bounds(False)
        if not (o.x - e.x - r < x < o.x + e.x + r and o.y - e.y - r < y < o.y + e.y + r): continue
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            m = c.get_editor_property('static_mesh'); nm = m.get_name() if m else None
            if isinstance(c, unreal.InstancedStaticMeshComponent):
                n = 0
                for i in range(c.get_instance_count()):
                    t = c.get_instance_transform(i, True).translation
                    if abs(t.x - x) < r and abs(t.y - y) < r: n += 1
                if n: L.append('ISM %s | %s | %d instances proches' % (a.get_actor_label(), nm, n))
            else:
                L.append('SM %s | %s | ext %.0f %.0f %.0f | mats %s' % (a.get_actor_label(), nm, e.x, e.y, e.z, [mm.get_name() for mm in c.get_materials() if mm][:4]))
except Exception:
    import traceback; L.append(traceback.format_exc())
open(r'C:\dev\game\tools\unreal\sonde_point.txt', 'w', encoding='utf8').write('\n'.join(L))
unreal.SystemLibrary.quit_editor()
