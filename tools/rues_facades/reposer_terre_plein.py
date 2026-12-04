# Repose l'acteur du corps des terre-pleins (SM_sys_median_corps, toute la ville) supprimé par erreur dans l'éditeur le
# 2026-12-01 à 10 h 53 (__ExternalActors__/Maps/Casa/5/2X vidé ; l'utilisateur pensait supprimer un petit bout de trottoir).
# Même chaîne que la pose d'origine : import_ville.py (manifeste export_unreal_systemes, repère traité sys_median_corps,
# transform_unreal(origine)), via regles.poser_avec_editions (editions.json respecté). Le maillage existant est gardé tel
# quel (version arrondie de terre_plein_import.py, gazon de gazon_boulevards.py) : pas de réimport ni de table de matériaux.
# À lancer DANS l'éditeur, avec CASA_EXPORT=C:\dev\game\export_unreal_systemes :
#   UnrealEditor.exe Casa.uproject -ExecCmds="py C:/dev/game/tools/rues_facades/reposer_terre_plein.py" -unattended
import os, unreal
os.environ.setdefault('CASA_EXPORT', r'C:\dev\game\export_unreal_systemes')
import sys; sys.path.insert(0, r'C:\dev\game\tools\unreal')
import import_ville as iv
import regles
out = []
NOM = 'SM_sys_median_corps'
r = next(x for x in iv.man['reperesTraites'] if os.path.basename(x['fichier']) == 'sys_median_corps.glb')
sm = unreal.load_asset(iv.RACINE + '/ReperesTraites/' + NOM)
deja = []
try:
    for d in unreal.WorldPartitionBlueprintLibrary.get_actor_descs():
        lab = str(d.get_editor_property('label')) if hasattr(d, 'get_editor_property') else ''
        if lab == NOM: deja.append(lab)
except Exception as e: out.append('(descripteurs : %s)' % e)
out.append('maillage %s ; acteurs existants %d' % (sm.get_path_name() if sm else None, len(deja)))
if sm and not deja:
    o = r['origine']
    ident = '%s@%.1f,%.1f,%.1f' % (r['fichier'], o[0], o[1], o[2])
    n, s = regles.poser_avec_editions(iv.poser, sm, [(ident, iv.transform_unreal(origine=o))], 'Reperes', NOM)
    iv.sauver()
    out.append('posés %d, sautés (editions.json) %d, id %s, transform %s' % (n, s, ident, iv.transform_unreal(origine=o).translation))
open(r'C:\dev\game\tools\rues_facades\reposer_terre_plein.txt', 'w', encoding='utf8').write('\n'.join(out))
unreal.SystemLibrary.quit_editor()
