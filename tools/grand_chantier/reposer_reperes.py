# Éditeur complet (pose d'acteurs) — 2026-11-24 : repose des repères du manifeste SANS les réimporter (CASA_REPOSER = urls,
# acteurs posés à leurs matrices) et retire des acteurs (CASA_SUPPRIMER = étiquettes). Sert au retour du Morocco Mall
# d'origine (SM_godot_aksal_mall_3d_v2) et au retrait de SM_morocco_mall_mall.
#   UnrealEditor.exe C:\dev\Casa\Casa.uproject -ExecCmds="py C:/dev/game/tools/grand_chantier/reposer_reperes.py"
import os, sys, traceback
os.environ['CASA_ETAPES'] = 'aucune'; os.environ['CASA_REFAIRE'] = '0'
sys.path.insert(0, r'C:\dev\game\tools\unreal')
import unreal
out = []
try:
    import import_ville as iv
    iv.REFAIRE = True; iv.faire_niveau(); iv.tout_charger()
    sup = [x for x in os.environ.get('CASA_SUPPRIMER', '').split(',') if x]
    for a in iv.acteurs.get_all_level_actors():
        if a.get_actor_label() in sup: out.append('supprimé ' + a.get_actor_label()); iv.acteurs.destroy_actor(a)
    for url in [x for x in os.environ.get('CASA_REPOSER', '').split(',') if x]:
        nom = 'SM_' + iv.nom_asset(url.replace('assets/', '').replace('.glb', '').replace('/', '_'))
        sm = unreal.load_asset(iv.RACINE + '/Reperes/' + nom)
        if not sm: out.append('ABSENT ' + nom); continue
        # (2026-11-30) acteurs gérés seulement, editions.json respecté (tools/independants)
        n, sautes = iv.reposer(nom, sm, 'Reperes', [(iv.regles.id_repere(url, r['matrice']), iv.transform_unreal(r['matrice'])) for r in iv.man['reperes'] if r['url'] == url])
        out.append('reposé %s x%d (supprimés à la main : %d)' % (nom, n, sautes))
    iv.sauver(); out.append('sauvé')
except Exception: out.append(traceback.format_exc())
open(r'C:\dev\game\tools\grand_chantier\reposer_reperes.txt', 'w', encoding='utf8').write('\n'.join(out))
unreal.SystemLibrary.quit_editor()
