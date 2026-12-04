# (2026-11-16) Chaque tuile (et certains repères) existait en 4-5 acteurs identiques dans le niveau (réimports successifs) :
# on garde un seul acteur par (étiquette, maillage, position au cm près). Écrit export_unreal/dedoublonner.txt.
#   UnrealEditor.exe C:\dev\Casa\Casa.uproject -ExecCmds="py C:/dev/game/tools/unreal/dedoublonner.py"
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal
J = []
try:
    import import_ville as iv
    iv.faire_niveau(); iv.tout_charger()
    vus = {}; doubles = []
    for a in iv.acteurs.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor): continue
        if not iv.regles.gere(a): continue          # (2026-11-30) jamais un acteur posé à la main (tools/independants)
        c = a.static_mesh_component; sm = c.static_mesh
        p = a.get_actor_location()
        cle = (a.get_actor_label(), sm.get_path_name() if sm else None, round(p.x), round(p.y), round(p.z))
        if cle in vus: doubles.append(a)
        else: vus[cle] = a
    par = {}
    for a in doubles: par[a.get_actor_label()] = par.get(a.get_actor_label(), 0) + 1
    for a in doubles: iv.acteurs.destroy_actor(a)
    J.append('%d acteurs en double supprimés (%d étiquettes), %d gardés' % (len(doubles), len(par), len(vus)))
    J += ['  %s x%d' % kv for kv in sorted(par.items(), key=lambda kv: -kv[1])[:40]]
    iv.sauver(); J.append('sauvé')
except Exception:
    import traceback; J.append(traceback.format_exc())
open(r'C:\dev\game\export_unreal\dedoublonner.txt', 'w', encoding='utf8').write('\n'.join(J))
unreal.SystemLibrary.quit_editor()
