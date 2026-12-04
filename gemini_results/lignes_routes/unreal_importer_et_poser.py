# Import + pose légère dans Unreal (2026-11-28) pour les lignes de routes retracées (Gemini).
# Ne charge QUE les 3 acteurs concernés dans World Partition (évite le OOM de tout_charger() sur 2492 acteurs),
# applique M_r8jhh8, désactive Nanite et toute collision, pose des acteurs neufs à l'origine et sauvegarde.
import os, sys, json, re, traceback
from pathlib import Path

os.environ['CASA_ETAPES'] = 'aucune'
os.environ['CASA_REFAIRE'] = '0'
sys.path.insert(0, r'C:\dev\game\tools\unreal')
sys.path.insert(0, r'C:\dev\game\tools\mur_foret')

import unreal
import import_ville as iv
import empreintes as emp

journal = []
def log(*a):
    msg = ' '.join(str(x) for x in a)
    journal.append(msg)
    unreal.log('[gemini_lignes] ' + msg)

OUT_TXT = Path(r'C:\dev\game\gemini_results\lignes_routes\import_poser.txt')
URLS_FILE = Path(r'C:\dev\game\gemini_results\lignes_routes\urls_import.txt')

try:
    iv.REFAIRE = True
    iv.faire_niveau()
    lib = unreal.EditorAssetLibrary
    marq = unreal.load_asset('/Game/Casa/Materiaux/M_r8jhh8')
    if not marq:
        raise RuntimeError('Materiau /Game/Casa/Materiaux/M_r8jhh8 introuvable')

    urls = [u.strip() for u in URLS_FILE.read_text(encoding='utf8').strip().split(',') if u.strip()]
    empreintes = emp.charger()
    nouvelles = {}
    a_poser = []

    for url in urls:
        nom = 'SM_' + iv.nom_asset(url.replace('assets/', '').replace('.glb', '').replace('/', '_'))
        h = emp.calculer(url, iv.man)
        if h is not None:
            nouvelles[url] = h
        dossier_mat = iv.RACINE + '/Reperes/_import/' + nom
        if lib.does_directory_exist(dossier_mat):
            lib.delete_directory(dossier_mat)
        glb_path = os.path.join(iv.JEU, url)
        sm = iv.importer_glb(glb_path, iv.RACINE + '/Reperes', nom, avec_materiaux=True, nanite=False)
        if not sm:
            raise RuntimeError('Import echoue pour ' + url)

        # Appliquer M_r8jhh8, couper Nanite et toute collision
        mats = sm.get_editor_property('static_materials')
        for i in range(len(mats)):
            s = mats[i]
            s.set_editor_property('material_interface', marq)
            mats[i] = s
        sm.set_editor_property('static_materials', mats)

        ns = sm.get_editor_property('nanite_settings')
        ns.enabled = False
        sm.set_editor_property('nanite_settings', ns)

        bs = sm.get_editor_property('body_setup')
        if bs:
            bs.set_editor_property('agg_geom', unreal.KAggregateGeom())
            bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
            bs.set_editor_property('collision_reponse', unreal.BodyCollisionResponse.BODY_COLLISION_DISABLED)
            sm.set_editor_property('body_setup', bs)

        lib.save_loaded_asset(sm, False)
        bb = sm.get_bounding_box()
        log(f'IMPORTE {nom} | Z=[{bb.min.z:.2f}, {bb.max.z:.2f}] cm | X=[{bb.min.x:.0f}, {bb.max.x:.0f}] Y=[{bb.min.y:.0f}, {bb.max.y:.0f}]')
        a_poser.append((nom, sm))

    # Charger UNIQUEMENT les acteurs World Partition correspondant à nos 3 noms
    cibles = {nom for nom, _ in a_poser}
    wp = unreal.WorldPartitionBlueprintLibrary
    descs = wp.get_actor_descs()
    guids = []
    for d in descs:
        lbl = str(d.get_editor_property('label'))
        if lbl in cibles:
            guids.append(d.guid)
            log(f'WP_DESC trouve: {lbl} ({d.guid})')
    if guids:
        wp.load_actors(guids)
        log(f'WP_LOAD charge {len(guids)} acteur(s) sur {len(descs)}')
    else:
        log(f'WP_LOAD aucun acteur preexistant parmi {len(descs)} descs')

    # Supprimer les anciennes copies des 3 acteurs et poser les neufs à l'identité
    detruits = 0
    for a in iv.acteurs.get_all_level_actors():
        if a.get_actor_label() in cibles:
            iv.acteurs.destroy_actor(a)
            detruits += 1
    log(f'DETRUITS {detruits} ancien(s) acteur(s)')

    t_id = iv.transform_unreal([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])
    for nom, sm in a_poser:
        act = iv.poser(sm, t_id, 'Reperes', nom)
        log(f'POSE {nom} -> {act.get_name()} loc={act.get_actor_location()}')

    iv.sauver()
    log('SAUVE_OK')

    try:
        empreintes = emp.charger()
        empreintes.update(nouvelles)
        json.dump(empreintes, open(emp.FICHIER, 'w', encoding='utf8'), indent=0, sort_keys=True)
        log('EMPREINTES_OK')
    except Exception:
        log('EMPREINTES_WARN', traceback.format_exc())

    # Verification sans collision globale
    import runpy
    runpy.run_path(r'C:\dev\game\tools\trottoirs\sans_collision.py')
    log('SANS_COLLISION_OK')

except Exception:
    log('ERREUR:\n' + traceback.format_exc())

OUT_TXT.write_text('\n'.join(journal), encoding='utf8')
unreal.SystemLibrary.quit_editor()
