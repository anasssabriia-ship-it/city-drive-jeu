# (2026-11-15) Après la réimportation d'une tuile, ses acteurs gardent un maillage vide (sol absent et sans collision en
# jeu : trous, « murs »). On les remplace par des acteurs neufs, à l'origine de la tuile (manifeste).
#   CASA_TUILES=SM_tile__6__3,...  UnrealEditor.exe C:\dev\Casa\Casa.uproject -ExecCmds="py C:/dev/game/tools/unreal/reposer_tuiles.py"
import os, sys, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unreal
journal = []
try:
    import import_ville as iv
    iv.REFAIRE = True
    iv.faire_niveau()
    noms = [n for n in os.environ.get('CASA_TUILES', '').split(',') if n]
    iv.tout_charger()
    for t in iv.man['tuiles']:
        nom = 'SM_' + iv.nom_asset(os.path.basename(t['fichier'])[:-4])
        if nom not in noms: continue
        sm = unreal.load_asset(iv.RACINE + '/Tuiles/' + nom)
        vieux = iv.geres([a for a in iv.acteurs.get_all_level_actors() if a.get_actor_label() == nom])   # (2026-11-30) gérés seulement
        for a in vieux: iv.acteurs.destroy_actor(a)
        iv.poser(sm, iv.transform_unreal(origine=t['origine']), 'Tuiles', nom)
        journal.append('%s : %d ancien(s) acteur(s) remplacé(s)' % (nom, len(vieux)))
    iv.sauver(); journal.append('sauvé')
except Exception:
    journal.append(traceback.format_exc())
open(r'C:\dev\game\export_unreal\reposer_tuiles.txt', 'w', encoding='utf8').write('\n'.join(journal))
unreal.SystemLibrary.quit_editor()
