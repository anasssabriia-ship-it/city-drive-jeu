"""Import cible dans Unreal (World Partition) des 18 StaticMeshes deja poses en jeu
correspondant aux 4 immeubles de notre lot presents dans Bourgogne 4 :
  - beige_climatiseurs (+ _c1, _c2, beige_court, beige_court_c1, beige_court_c2)
  - pluriel (+ _c1, _c2, _c3)
  - quatre_couleurs (+ _c1, _c2, _c3)
  - saham (+ _c1, _c2, _c3)
Ne charge QUE les acteurs World Partition de ces 18 labels (aucun OOM), reimporte les GLB
avec materiaux PBR + Nanite + collision complexe exacte, repose les 49 instances aux matrices
exactes de export_unreal/manifeste.json, sauvegarde et met a jour import_empreintes.json."""
import os
import sys
import json
import traceback
from pathlib import Path

os.environ['CASA_ETAPES'] = 'aucune'
os.environ['CASA_REFAIRE'] = '0'
sys.path.insert(0, r'C:\dev\game\tools\unreal')
sys.path.insert(0, r'C:\dev\game\tools\mur_foret')

import unreal
import import_ville as iv
import empreintes as emp

OUT_TXT = Path(r'C:\dev\game\gemini_results\immeubles_refaits\import_unreal_v5.txt')

URLS = [
    'assets/bourgonne/beige_climatiseurs.glb',
    'assets/bourgogne4/beige_climatiseurs_c1.glb',
    'assets/bourgogne4/beige_climatiseurs_c2.glb',
    'assets/bourgogne4/beige_court.glb',
    'assets/bourgogne4/beige_court_c1.glb',
    'assets/bourgogne4/beige_court_c2.glb',
    'assets/bourgonne/pluriel.glb',
    'assets/bourgogne4/pluriel_c1.glb',
    'assets/bourgogne4/pluriel_c2.glb',
    'assets/bourgogne4/pluriel_c3.glb',
    'assets/bourgonne/quatre_couleurs.glb',
    'assets/bourgogne4/quatre_couleurs_c1.glb',
    'assets/bourgogne4/quatre_couleurs_c2.glb',
    'assets/bourgogne4/quatre_couleurs_c3.glb',
    'assets/bourgonne/saham.glb',
    'assets/bourgogne4/saham_c1.glb',
    'assets/bourgogne4/saham_c2.glb',
    'assets/bourgogne4/saham_c3.glb',
]

journal = []
def log(*a):
    msg = ' '.join(str(x) for x in a)
    journal.append(msg)
    unreal.log('[gemini_immeubles] ' + msg)


def collision_exacte(sm):
    bs = sm.get_editor_property('body_setup')
    ns = sm.get_editor_property('nanite_settings')
    if ns.enabled:
        ns.fallback_relative_error = 0.0
        ns.fallback_percent_triangles = 1.0
        sm.set_editor_property('nanite_settings', ns)
    if bs:
        bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        sm.set_editor_property('body_setup', bs)
    unreal.EditorAssetLibrary.save_loaded_asset(sm, False)


def matches_label(lbl, cibles):
    if lbl in cibles:
        return True
    for c in cibles:
        if lbl.startswith(c + '_') and lbl[len(c) + 1:].isdigit():
            return True
    return False


try:
    iv.REFAIRE = True
    iv.faire_niveau()
    lib = unreal.EditorAssetLibrary
    empreintes = emp.charger()
    nouvelles = {}
    a_poser = []

    # 1. Reimporter les 18 StaticMeshes AVANT de charger les acteurs World Partition (rapide et sans fuite memoire)
    for url in URLS:
        nom = 'SM_' + iv.nom_asset(url.replace('assets/', '').replace('.glb', '').replace('/', '_'))
        glb_path = os.path.join(iv.JEU, url)
        if not os.path.exists(glb_path):
            raise FileNotFoundError('GLB introuvable: ' + glb_path)
        h = emp.calculer(url, iv.man)
        if h is not None:
            nouvelles[url] = h
        dossier_mat = iv.RACINE + '/Reperes/_import/' + nom
        if lib.does_directory_exist(dossier_mat):
            lib.delete_directory(dossier_mat)
        sm = iv.importer_glb(glb_path, iv.RACINE + '/Reperes', nom, avec_materiaux=True, nanite=iv.NANITE)
        if not sm:
            raise RuntimeError('Import echoue pour ' + url)
        collision_exacte(sm)
        bb = sm.get_bounding_box()
        mats_man = [r['matrice'] for r in iv.man['reperes'] if r['url'] == url]
        transforms = [iv.transform_unreal(m16) for m16 in mats_man]
        log(f'IMPORTE {nom:38s} | {len(transforms):2d} inst | bbox=({bb.max.x-bb.min.x:.0f}x{bb.max.y-bb.min.y:.0f}x{bb.max.z-bb.min.z:.0f} cm)')
        a_poser.append((nom, sm, transforms))

    # 2. Charger UNIQUEMENT les acteurs World Partition des 18 labels cibles
    cibles = {nom for nom, _, _ in a_poser}
    wp = unreal.WorldPartitionBlueprintLibrary
    descs = wp.get_actor_descs()
    guids = []
    for d in descs:
        lbl = str(d.get_editor_property('label'))
        if matches_label(lbl, cibles):
            guids.append(d.guid)
    if guids:
        wp.load_actors(guids)
    log(f'WP_LOAD charge {len(guids)} acteur(s) sur {len(descs)} descs')

    # 3. Detruire les anciens acteurs et reposer exactement toutes les instances du manifeste
    detruits = 0
    for a in list(iv.acteurs.get_all_level_actors()):
        if matches_label(a.get_actor_label(), cibles):
            iv.acteurs.destroy_actor(a)
            detruits += 1
    log(f'DETRUITS {detruits} ancien(s) acteur(s)')

    poses = 0
    for nom, sm, transforms in a_poser:
        for t in transforms:
            iv.poser(sm, t, 'Reperes', nom)
            poses += 1
        if transforms:
            log(f'REPOSE {nom:38s} : {len(transforms):2d} acteur(s)')
    log(f'TOTAL_POSES {poses}')

    iv.sauver()
    log('SAUVE_OK')

    try:
        empreintes = emp.charger()
        empreintes.update(nouvelles)
        json.dump(empreintes, open(emp.FICHIER, 'w', encoding='utf8'), indent=0, sort_keys=True)
        log('EMPREINTES_OK')
    except Exception:
        log('EMPREINTES_WARN ' + traceback.format_exc())

except Exception:
    log('ERREUR:\n' + traceback.format_exc())

OUT_TXT.write_text('\n'.join(journal), encoding='utf8')
unreal.SystemLibrary.quit_editor()
