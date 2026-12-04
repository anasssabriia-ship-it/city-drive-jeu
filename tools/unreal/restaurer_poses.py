# (2026-11-16) dedoublonner.py comparait étiquette + maillage + POSITION : des repères posés plusieurs fois au même point
# mais avec une autre rotation / échelle (ex. bâtiments Godot dont la géométrie est autour de l'origine) ont été pris pour
# des doublons et supprimés. On repose, depuis le manifeste (comme import_ville.faire_tuiles / faire_reperes), chaque
# tuile et chaque repère dont la transformation exacte n'existe plus dans le niveau. Rien n'est réimporté.
#   UnrealEditor.exe C:\dev\Casa\Casa.uproject -ExecCmds="py C:/dev/game/tools/unreal/restaurer_poses.py"
import os, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal
J = []
try:
    import import_ville as iv
    iv.faire_niveau(); iv.tout_charger()
    def cle(sm_nom, T):
        m = unreal.MathLibrary.conv_transform_to_matrix(T)
        vals = [m.x_plane.x, m.x_plane.y, m.x_plane.z, m.y_plane.x, m.y_plane.y, m.y_plane.z, m.z_plane.x, m.z_plane.y, m.z_plane.z, m.w_plane.x, m.w_plane.y, m.w_plane.z]
        return (sm_nom,) + tuple(round(v, 2 if i < 9 else 0) for i, v in enumerate(vals))
    existants = set()
    for a in iv.acteurs.get_all_level_actors():
        if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh:
            existants.add(cle(a.static_mesh_component.static_mesh.get_name(), a.get_actor_transform()))
    attendus = []
    for t in iv.man['tuiles']:
        pass
        nom = 'SM_' + iv.nom_asset(os.path.basename(t['fichier'])[:-4])
        attendus.append((iv.RACINE + '/Tuiles/' + nom, nom, iv.transform_unreal(origine=t['origine']), 'Tuiles'))
    for r in iv.man['reperesTraites']:
        pass
        nom = 'SM_' + iv.nom_asset(os.path.basename(r['fichier'])[:-4])
        attendus.append((iv.RACINE + '/ReperesTraites/' + nom, nom, iv.transform_unreal(origine=r['origine']), 'Reperes'))
    for r in iv.man['reperes']:
        pass
        nom = 'SM_' + iv.nom_asset(r['url'].replace('assets/', '').replace('.glb', '').replace('/', '_'))
        attendus.append((iv.RACINE + '/Reperes/' + nom, nom, iv.transform_unreal(r['matrice']), 'Reperes'))
    poses = 0; absents = 0; deja = 0
    for chemin, nom, T, dossier in attendus:
        sm = unreal.load_asset(chemin)
        if not sm: absents += 1; continue
        k = cle(sm.get_name(), T)
        if k in existants: deja += 1; continue
        iv.poser(sm, T, dossier, nom); existants.add(k); poses += 1
    J.append('%d attendus : %d déjà là, %d reposés, %d maillages absents' % (len(attendus), deja, poses, absents))
    iv.sauver(); J.append('sauvé')
except Exception:
    J.append(traceback.format_exc())
open(r'C:\dev\game\export_unreal\restaurer_poses.txt', 'w', encoding='utf8').write('\n'.join(J))
unreal.SystemLibrary.quit_editor()
