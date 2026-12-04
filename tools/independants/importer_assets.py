# Bâtiments indépendants (2026-11-30) — 1er temps, SANS niveau (commandlet, ~rapide) :
#   1) matériaux des blocs (assets/independants/materiaux_blocs.glb, avec textures) -> /Game/Casa/Batiments/_Materiaux
#   2) un glb par tuile (un nœud par bâtiment), importé SANS fusion : un StaticMesh par bâtiment,
#      /Game/Casa/Batiments/<tuile>/BAT_<tuile>_<n> ; emplacements M_xxx -> table (/Game/Casa/Materiaux), zb_* / cafe_* ->
#      _Materiaux ; collision complexe = simple (comme les tuiles), sans Nanite (comme les tuiles)
#   3) catalogue glissable /Game/Casa/Catalogue/<numéro>_<nom> (immeubles Z/B + modules P du quartier populaire)
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/independants/importer_assets.py
#   CASA_INDEP_ETAPES=materiaux,batiments,catalogue (défaut : les trois) ; CASA_INDEP_REFAIRE=1 : réimporte les glb de bâtiments
import os, sys, json, time, traceback
os.environ['CASA_ETAPES'] = 'aucune'
sys.path.insert(0, r'C:\dev\game\tools\unreal'); sys.path.insert(0, r'C:\dev\game\tools\independants')
import unreal
J = r'C:\dev\game'; RAC = '/Game/Casa/Batiments'; CAT = '/Game/Casa/Catalogue'
lib = unreal.EditorAssetLibrary; journal = []; t0 = time.time()
def log(*a): journal.append('%5.0f s  %s' % (time.time() - t0, ' '.join(str(x) for x in a))); unreal.log('[independants] ' + journal[-1])
ETAPES = os.environ.get('CASA_INDEP_ETAPES', 'materiaux,batiments,catalogue').split(',')

def pipeline_separes():
    """Pipeline Interchange sans fusion des maillages (un StaticMesh par nœud), sans matériaux ni Nanite."""
    chemin = '/Game/Casa/Pipelines/P_sansmat_simple_separes'
    p = unreal.load_asset(chemin)
    if p is None: p = unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset(chemin.split('/')[-1], '/Game/Casa/Pipelines', unreal.load_asset('/Interchange/Pipelines/DefaultAssetsPipeline'))
    mp = p.get_editor_property('mesh_pipeline')
    mp.set_editor_property('combine_static_meshes_behavior', unreal.InterchangeCombineStaticMeshesBehavior.DO_NOT_COMBINE)
    mp.set_editor_property('import_skeletal_meshes', False); mp.set_editor_property('build_nanite', False)
    p.get_editor_property('common_meshes_properties').set_editor_property('import_lods', False)
    p.get_editor_property('common_meshes_properties').set_editor_property('recompute_normals', False)
    matp = p.get_editor_property('material_pipeline'); matp.set_editor_property('import_materials', False)
    try: matp.get_editor_property('texture_pipeline').set_editor_property('import_textures', False)
    except Exception as e: log('(textures :', e, ')')
    try: p.set_editor_property('import_offset_translation', unreal.Vector(0, 0, 0))
    except Exception: pass
    lib.save_loaded_asset(p); return chemin

def importer(fichier, dossier, pipeline):
    params = unreal.ImportAssetParameters(); params.is_automated = True; params.replace_existing = True
    params.override_pipelines.append(unreal.SoftObjectPath(pipeline))
    g = unreal.InterchangeManager.get_interchange_manager_scripted()
    return g.import_asset(dossier, unreal.InterchangeManager.create_source_data(fichier), params) or []

def materiaux_blocs():
    """{nom glTF (zb_white...): MaterialInterface} : matériau de l'emplacement du maillage porteur_<nom> importé dans
    /Game/Casa/Batiments/_Materiaux (Interchange renomme les matériaux qui ont le nom d'une texture : zb_white1...)."""
    out = {}
    for a in lib.list_assets(RAC + '/_Materiaux', recursive=True, include_folder=False):
        o = unreal.load_asset(a.split('.')[0])
        if isinstance(o, unreal.StaticMesh):            # (maillage porteur fusionné : un emplacement par matériau, nommé comme lui)
            for m in o.get_editor_property('static_materials'):
                n = str(m.get_editor_property('material_slot_name')); mi = m.get_editor_property('material_interface')
                if mi: out[n] = mi
    return out

def assigner(s, mats_b, manq):
    """Emplacements M_xxx -> table (/Game/Casa/Materiaux), zb_* / cafe_* -> matériaux des blocs ; collision complexe."""
    s.modify()                                           # (sinon le paquet n'est pas marqué modifié : rien d'enregistré)
    sl = s.get_editor_property('static_materials')
    for j in range(len(sl)):
        m = sl[j]; base = str(m.get_editor_property('material_slot_name')).split('.')[0]
        mi = unreal.load_asset('/Game/Casa/Materiaux/' + base) if base.startswith('M_') else mats_b.get(base)
        if mi: m.set_editor_property('material_interface', mi); sl[j] = m
        else: manq.add(base)
    s.set_editor_property('static_materials', sl); collision_complexe(s)

def collision_complexe(sm):
    ns = sm.get_editor_property('nanite_settings')      # (Nanite : la collision vient du repli, gardé complet ; cf. import_unreal.py)
    if ns.enabled: ns.fallback_relative_error = 0.0; ns.fallback_percent_triangles = 1.0; sm.set_editor_property('nanite_settings', ns)
    bs = sm.get_editor_property('body_setup')
    if bs: bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); sm.set_editor_property('body_setup', bs)

try:
    import import_ville as iv
    man = json.load(open(os.path.join(J, 'assets/independants/batiments.json'), encoding='utf8'))
    if 'materiaux' in ETAPES:
        if not lib.does_directory_exist(RAC + '/_Materiaux') or os.environ.get('CASA_INDEP_REFAIRE') == '1':
            importer(os.path.join(J, 'assets/independants/materiaux_blocs.glb'), RAC + '/_Materiaux', iv.pipeline(True, False))
        log('matériaux des blocs :', sorted(materiaux_blocs()))
    if 'batiments' in ETAPES:
        mats_b = materiaux_blocs(); pip = pipeline_separes()
        for t in man['quartier']:
            ids = [b['id'] for b in man['batiments'] if b['tuile'] == t]
            dossier = RAC + '/' + iv.nom_asset(t)
            manquants = [i for i in ids if not lib.does_asset_exist(dossier + '/' + iv.nom_asset(i))]
            if not manquants and os.environ.get('CASA_INDEP_REFAIRE') != '1': log(t, ': %d bâtiments déjà importés' % len(ids)); continue
            tmp = RAC + '/_import/' + iv.nom_asset(t)
            if lib.does_directory_exist(tmp): lib.delete_directory(tmp)
            objs = importer(os.path.join(J, 'assets/independants/%s/batiments_%s.glb' % (t, t)), tmp, pip)
            sms = [o for o in objs if isinstance(o, unreal.StaticMesh)]
            if not sms: sms = [o for o in (unreal.load_asset(a.split('.')[0]) for a in lib.list_assets(tmp, recursive=True, include_folder=False)) if isinstance(o, unreal.StaticMesh)]
            log(t, ': %d StaticMesh importés (%d bâtiments), ex. %s' % (len(sms), len(ids), [s.get_name() for s in sms[:3]]))
            par_nom = {}
            for s in sms:
                n = s.get_name()
                if n.startswith('SM_'): n = n[3:]
                par_nom[n] = s
            absents = []; manq_mat = set(); renommer = []
            with unreal.ScopedSlowTask(len(ids), 'Bâtiments ' + t) as tache:
                for k, i in enumerate(ids):
                    tache.enter_progress_frame(1)
                    s = par_nom.get(iv.nom_asset(i)) or par_nom.get(i)
                    if s is None: absents.append(i); continue
                    assigner(s, mats_b, manq_mat)
                    cible = dossier + '/' + iv.nom_asset(i)
                    if lib.does_asset_exist(cible): lib.delete_asset(cible)
                    renommer.append(unreal.AssetRenameData(asset=s, new_package_path=dossier, new_name=iv.nom_asset(i)))
                    if (k + 1) % 200 == 0: log('  ', k + 1, '/', len(ids))
            # (le renommage coûte ~1,4 s par bâtiment, en lot comme un par un : ~27 min pour 1166. Pour toute la ville :
            #  importer directement dans le dossier final et garder le nom donné par Interchange, BAT_tile_-1_-2_0000)
            unreal.AssetToolsHelpers.get_asset_tools().rename_assets(renommer)
            lib.save_directory(dossier, only_if_is_dirty=True, recursive=True)
            if lib.does_directory_exist(tmp): lib.delete_directory(tmp)
            log(t, ': rangés dans', dossier, '; sans maillage :', len(absents), absents[:5], '; matériaux absents :', sorted(manq_mat))
    if 'assigner' in ETAPES:                             # (matériaux / collision à refaire sans réimporter)
        mats_b = materiaux_blocs(); manq = set(); n = 0
        for t in man['quartier']:
            for a in lib.list_assets(RAC + '/' + iv.nom_asset(t), recursive=False, include_folder=False):
                s = unreal.load_asset(a.split('.')[0])
                if isinstance(s, unreal.StaticMesh): assigner(s, mats_b, manq); lib.save_loaded_asset(s, False); n += 1
            lib.save_directory(RAC + '/' + iv.nom_asset(t), only_if_is_dirty=True, recursive=True)
        log('assigner : %d maillages ; matériaux absents : %s' % (n, sorted(manq)))
    if 'catalogue' in ETAPES:
        L = [(x['num'], x['cle'], 'assets/%s/%s.glb' % (x['dossier'], x['cle'])) for x in json.load(open(os.path.join(J, 'comparaisons/catalogue_immeubles_20261127/data.json'), encoding='utf8'))]
        L += [(x['num'], x['cle'], 'assets/zone24/modules/%s.glb' % x['cle']) for x in json.load(open(os.path.join(J, 'comparaisons/quartier_populaire_20261130/data.json'), encoding='utf8'))['modules']]
        faits = 0
        for num, cle, url in L:
            nom = iv.nom_asset('%s_%s' % (num, cle))
            if lib.does_asset_exist(CAT + '/' + nom): continue
            sm = iv.importer_glb(os.path.join(J, url), CAT, nom, avec_materiaux=True, nanite=True)
            if sm:
                collision_complexe(sm); lib.save_loaded_asset(sm, False); faits += 1
            else: log('  catalogue RATÉ', url)
        log('catalogue : %d importés, %d au total' % (faits, len(L)))
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True); log('fini')
except Exception:
    log(traceback.format_exc())
open(r'C:\dev\game\tools\independants\journaux\importer_assets.txt', 'w', encoding='utf8').write('\n'.join(journal))
