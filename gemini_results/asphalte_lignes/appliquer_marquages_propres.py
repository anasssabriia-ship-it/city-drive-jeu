"""Applique les marquages routiers nettoyes (ZERO doublon, ZERO trottoir, materiau peinture usee M_r8jhh8)
dans /Game/Casa/Reperes et Maps/Casa (World Partition) :
  1) Reimporte les GLB nettoyes (zones + gemini + lisses) via import_ville.importer_glb (meme repere exact!).
  2) Assigne M_r8jhh8 (M_Casa_Marquage), desactive Nanite et la collision sur chaque StaticMesh.
  3) Charge uniquement les acteurs de marquages World Partition dans Maps/Casa :
     - SUPPRIME les 83 acteurs doublons SM_marquages_arrondis_* !
     - Remplace proprement les acteurs SM_marquages_lisses_*, SM_marquages_gemini_*, et les 8 zones SM_*_marquages
       (sans ombre portee CastShadow=False, materiau M_r8jhh8).
  4) Sauvegarde Maps/Casa et tous les packages modifies.
"""
import os, sys, json, traceback
os.environ['CASA_ETAPES'] = 'aucune'
os.environ['CASA_REFAIRE'] = '0'
sys.path.insert(0, r'C:\dev\game\tools\unreal')
import unreal
import import_ville as iv

MANIFEST = r'C:\Users\anass\.gemini\antigravity-cli\brain\5a871494-13b6-43e6-8d8c-e101fbe994bd\scratch\marquages_propres\manifest_propres.json'
AUDIT_WP = r'C:\dev\game\gemini_results\asphalte_lignes\audit_wp.json'
lib = unreal.EditorAssetLibrary

def log(m):
    unreal.log('[marq-propres] ' + str(m))

try:
    iv.REFAIRE = True
    iv.faire_niveau()

    man = json.load(open(MANIFEST, encoding='utf8'))
    aw = json.load(open(AUDIT_WP, encoding='utf8'))
    wp_lisses_set = {x['sm'] for x in aw['loaded_marq_list'] if x['sm'].startswith('SM_marquages_lisses_')}
    log(f'Acteurs WP lisses existants: {len(wp_lisses_set)}')

    marq_mat = unreal.load_asset('/Game/Casa/Materiaux/M_r8jhh8')
    if not marq_mat:
        raise RuntimeError('M_r8jhh8 introuvable')

    # Construire la liste des GLB a reimporter (8 zones + 1 gemini + tous les lisses presents dans WP)
    to_import = []
    for k, v in man['zones'].items():
        to_import.append((k, v['out'], v['after']))
    for k, v in man['gemini'].items():
        to_import.append((k, v['out'], v['after']))
    for k, v in man['lisses'].items():
        if k in wp_lisses_set:
            to_import.append((k, v['out'], v['after']))

    log(f'Verification / reimport differentiel de {len(to_import)} StaticMeshes de marquages nettoyes...')
    imported_sms = {}
    n_skip = 0
    for idx, (nom, glb_path, tri_count) in enumerate(to_import):
        if tri_count == 0:
            imported_sms[nom] = None
            continue
        existing = unreal.load_asset('/Game/Casa/Reperes/' + nom)
        if existing and isinstance(existing, unreal.StaticMesh):
            try:
                cur_tris = existing.get_num_triangles(0)
            except Exception:
                cur_tris = -1
            if cur_tris == tri_count:
                n_skip += 1
                continue
        dossier_tmp = '/Game/Casa/Reperes/_import/' + nom
        if lib.does_directory_exist(dossier_tmp):
            lib.delete_directory(dossier_tmp)
        sm = iv.importer_glb(glb_path, '/Game/Casa/Reperes', nom, avec_materiaux=False, nanite=False)
        if not sm:
            log(f'  ERREUR import {nom}')
            continue
        mats = sm.get_editor_property('static_materials')
        for i in range(len(mats)):
            s = mats[i]
            s.set_editor_property('material_interface', marq_mat)
            mats[i] = s
        sm.set_editor_property('static_materials', mats)
        ns = sm.get_editor_property('nanite_settings')
        ns.enabled = False
        sm.set_editor_property('nanite_settings', ns)
        bs = sm.get_editor_property('body_setup')
        if bs:
            bs.set_editor_property('collision_reponse', unreal.BodyCollisionResponse.BODY_COLLISION_DISABLED)
            sm.set_editor_property('body_setup', bs)
        lib.save_loaded_asset(sm, False)
        imported_sms[nom] = sm
    log(f'Reimport differentiel termine : {len(imported_sms)} mis a jour, {n_skip} deja identiques')

    # Charger UNIQUEMENT les acteurs modifies (ou d'eventuels arrondis restants) dans World Partition
    descs = unreal.WorldPartitionBlueprintLibrary.get_actor_descs()
    target_guids = []
    for d in descs:
        lbl = str(d.label)
        if lbl.startswith('SM_marquages_arrondis') or lbl in imported_sms:
            target_guids.append(d.guid)
    log(f'Chargement de {len(target_guids)} acteurs marquages dans World Partition...')
    if target_guids:
        unreal.WorldPartitionBlueprintLibrary.load_actors(target_guids)

    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    all_loaded = sub.get_all_level_actors()
    n_del_arr = 0
    n_del_old = 0
    for a in all_loaded:
        lbl = a.get_actor_label()
        if lbl.startswith('SM_marquages_arrondis'):
            sub.destroy_actor(a)
            n_del_arr += 1
        elif lbl in imported_sms:
            sub.destroy_actor(a)
            n_del_old += 1

    log(f'Supprime {n_del_arr} acteurs doublons SM_marquages_arrondis_* + {n_del_old} anciens acteurs marquages')

    # Poser les acteurs nettoyes a la transformation identite exacte de import_ville
    ident = iv.transform_unreal([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])
    n_spawn = 0
    for nom, sm in imported_sms.items():
        if sm is None:
            continue
        act = iv.poser(sm, ident, 'Reperes', nom)
        if act and isinstance(act, unreal.StaticMeshActor) and act.static_mesh_component:
            smc = act.static_mesh_component
            smc.set_editor_property('cast_shadow', False)
            smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            for i in range(smc.get_num_materials()):
                smc.set_material(i, marq_mat)
        n_spawn += 1

    log(f'Pose {n_spawn} acteurs marquages nettoyes (CastShadow=False, M_r8jhh8, ZERO doublon)')
    iv.sauver()
    log('MARQUAGES_PROPRES_OK')
except Exception:
    unreal.log_error(traceback.format_exc())
