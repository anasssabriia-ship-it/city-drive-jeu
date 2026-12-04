# Test de bout en bout (2026-11-30) : enlève l'immeuble du catalogue ajouté par le test (éditeur). Le reste (A, B, R) est
# remis par les imports une fois editions.json remis comme avant le test (voir run_test.ps1).
import os, sys, json, traceback
os.environ['CASA_ETAPES'] = 'aucune'
sys.path.insert(0, r'C:\dev\game\tools\unreal')
import unreal
J = []
try:
    import import_ville as iv
    iv.faire_niveau(); iv.tout_charger()
    E = json.load(open(r'C:\dev\game\tools\independants\journaux\test_etat.json', encoding='utf8'))
    for a in iv.acteurs.get_all_level_actors():
        if a.get_name() == E['ajout']['nom']: iv.acteurs.destroy_actor(a); J.append('ajout de test enlevé')
    iv.sauver()
except Exception: J.append(traceback.format_exc())
open(r'C:\dev\game\tools\independants\journaux\test_retablir.txt', 'w', encoding='utf8').write('\n'.join(J))
unreal.SystemLibrary.quit_editor()
