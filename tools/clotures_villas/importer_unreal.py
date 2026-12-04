# Import des pièces de clôture affinées (tools/clotures_villas/modeles, modeles.json) dans /Game/Casa/Modeles
# (réimport au même nom pour les entrées SM_ClotureJardin_Entree_NN : matériaux gardés par nom d'emplacement).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/clotures_villas/importer_unreal.py
from pathlib import Path
import unreal, json, gc
ICI = Path(r'C:\dev\game\tools\clotures_villas'); RC = Path(r'C:\dev\game\resultats_codex\clotures_jardins_reference_20261119')
lib = unreal.EditorAssetLibrary; edit = unreal.MaterialEditingLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()
REF = '/Game/Casa/CloturesJardinReference'; DOSSIER = '/Game/Casa/ClotureVillasAffinage'; MODELES = '/Game/Casa/Modeles'
journal = []
def log(*a): journal.append(' '.join(str(x) for x in a)); unreal.log('[clotures_villas] ' + journal[-1])

def charge(p):
    return unreal.load_asset(p)

# matériaux de Codex (mur, chaperon, feuillages par rôle)
wall = charge(REF + '/M_EnduitSable'); cap = charge(REF + '/M_ChaperonCreme')
data = json.loads(Path(r'C:\dev\game\export_unreal\materiaux.json').read_text())
plantes = {}
for name in json.loads((RC / 'materiaux_vegetation.json').read_text()):
    mi = charge(REF + '/MI_' + name)
    if mi: plantes[data[name]['nomJeu']] = mi
log('feuillages de Codex :', sorted(plantes))

def teinte(nom, base_role, rgb):
    p = DOSSIER + '/' + nom
    mi = charge(p) or lib.duplicate_asset(plantes[base_role].get_path_name().split('.')[0], p)
    edit.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(*rgb, 1)); lib.save_loaded_asset(mi, False); return mi

def uni(nom, rgb, rough=.6):
    p = DOSSIER + '/' + nom; m = charge(p)
    if not m:
        m = tools.create_asset(nom, DOSSIER, unreal.Material, unreal.MaterialFactoryNew())
        c = edit.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 0); c.set_editor_property('constant', unreal.LinearColor(*rgb, 1))
        edit.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
        r = edit.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 200); r.set_editor_property('r', rough)
        edit.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
        m.set_editor_property('two_sided', True)
        edit.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES); edit.recompile_material(m); lib.save_loaded_asset(m, False)
    return m

feuille = 'Ixora_leaf_01a'
NOUVEAUX = {
    'croton_rouge': teinte('MI_CrotonRouge', feuille, (6.0, .75, .35)),
    'croton_orange': teinte('MI_CrotonOrange', feuille, (6.0, 2.2, .35)),
    'croton_jaune': teinte('MI_CrotonJaune', feuille, (5.2, 3.9, .5)),
    'croton_vert_jaune': teinte('MI_CrotonVertJaune', feuille, (3.0, 3.6, .8)),
    'agave': uni('M_FeuilleAgave2', (.22, .42, .12), .5),
    'fleur_blanche': uni('M_FleurJasmin', (.95, .94, .88), .7),
    'sable': wall, 'creme': cap,
}
def existant(chemin, teinte=None, nom=None, masque=False):
    # matériaux déjà dans le projet : usage « instances » ajouté au matériau de base (sinon matériau par défaut une fois cuit)
    m = charge(chemin)
    if isinstance(m, unreal.Texture2D):                                   # texture seule : matériau fabriqué autour
        nom = nom or 'M_' + chemin.rsplit('/', 1)[1]; m2 = charge(DOSSIER + '/' + nom)
        if not m2:
            m2 = tools.create_asset(nom, DOSSIER, unreal.Material, unreal.MaterialFactoryNew())
            t = edit.create_material_expression(m2, unreal.MaterialExpressionTextureSample, -400, 0); t.texture = m
            if teinte:                                                    # texture x teinte
                c = edit.create_material_expression(m2, unreal.MaterialExpressionConstant3Vector, -400, 250); c.set_editor_property('constant', unreal.LinearColor(*teinte, 1))
                mu = edit.create_material_expression(m2, unreal.MaterialExpressionMultiply, -200, 0)
                edit.connect_material_expressions(t, 'RGB', mu, 'A'); edit.connect_material_expressions(c, '', mu, 'B')
                edit.connect_material_property(mu, '', unreal.MaterialProperty.MP_BASE_COLOR)
            else: edit.connect_material_property(t, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR)
            if masque:                                                    # feuillage : alpha -> masque, deux faces
                edit.connect_material_property(t, 'A', unreal.MaterialProperty.MP_OPACITY_MASK)
                m2.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED); m2.set_editor_property('two_sided', True)
            r = edit.create_material_expression(m2, unreal.MaterialExpressionConstant, -300, 200); r.r = .85
            edit.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
            edit.set_material_usage(m2, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES); edit.recompile_material(m2); lib.save_loaded_asset(m2, False)
        log('texture -> matériau', chemin, nom); return m2
    if m and not isinstance(m, unreal.MaterialInterface): log('PAS UN MATÉRIAU', chemin); return None
    if m:
        base = m.get_base_material() if hasattr(m, 'get_base_material') else m
        if isinstance(base, unreal.Material):
            edit.set_material_usage(base, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES); lib.save_loaded_asset(base, False)
    else: log('MATÉRIAU ABSENT', chemin)
    return m
NASSA = '/Game/Casa/Reperes/_import/SM_custom_buildings_hotel_nassa_v3_jardin/'
NOUVEAUX.update({'pin_ecorce': existant(NASSA + 'pin_ecorce'), 'pin_rameau': existant(NASSA + 'pin_rameau'),
                 'brique': existant('/Game/Casa/Reperes/_import/SM_godot_west_la_complex_3d_v2/Brique_rouge_brun')})
V01 = '/Game/Casa/VillasCotieresCatalogue50/Imports/V01/'
for nom_ in ('mur_Ivoire', 'stuc_Ivoire', 'stuc_blanc', 'enduit_sable', 'terre_cuite', 'palmier_palme'):
    o_ = charge(V01 + nom_); log('V01', nom_, o_.get_class().get_name() if o_ else 'ABSENT')
NOUVEAUX.update({r_: existant(V01 + r_) for r_ in ('palmier_palme', 'palmier_tronc', 'palmier_dattes')})
NOUVEAUX['fleur_bougainvillee'] = uni('M_FleurBougainvillee', (.78, .05, .36), .7)
NOUVEAUX['feuille_doree'] = teinte('MI_FeuilleDoree', feuille, (2.6, 3.3, .65))
# (2026-11-19) palmiers des Canaries plus clairs, comme rendu_aerien.png : textures V01 teintées
PALME = existant(V01 + 'palme', (1.25, 1.45, 1.0), 'M_PalmeClaire', masque=True); TRONC = existant(V01 + 'tronc_palmier', (2.7, 2.25, 1.75), 'M_TroncPalmierClair2')
NOUVEAUX['paves_rouges'] = existant(V01 + 'r_terre_cuite', (.80, .62, .70), 'M_PavesBriques') or existant(V01 + 'terre_cuite')
# (2026-11-19, l'utilisateur : pas de murs de clôture roses, bleus ou verts) murs ivoire, stucs blancs, imposés
IVOIRE = existant(V01 + 'mur_Ivoire', (1.10, .92, .62), 'M_EnduitSableClair') or wall; BLANC = existant(V01 + 'stuc_blanc') or cap
FORCE_GAZON = charge('/Game/Casa/Materiaux/M_Casa_Gazon')               # (2026-11-24) sol nu devant les villas -> gazon
FORCE = {'gazon': FORCE_GAZON, 'sable': IVOIRE, 'enduit_sable': IVOIRE, 'stuc_blanc': BLANC, 'paves_rouges': NOUVEAUX['paves_rouges'], 'palmier_palme': PALME, 'palmier_tronc': TRONC}
import os
SEULS = set(filter(None, os.environ.get('CASA_SEULS', '').split(',')))
def materiau(role, ancien):
    if role in FORCE: return FORCE[role]
    if role in ancien: return ancien[role]
    return (NOUVEAUX.get(role) or plantes.get(role) or {'enduit_sable': wall, 'chaperon': cap}.get(role)
            or charge(DOSSIER + '/M_Role_' + role))                   # (2026-11-21) haie_vigne/unreal_materiaux.py

manager = unreal.InterchangeManager.get_interchange_manager_scripted()
for job in json.loads((ICI / 'modeles.json').read_text()) + json.loads((ICI / 'trottoirs.json').read_text())['jobs']:
    if SEULS and job['name'] not in SEULS: continue
    cible = MODELES + '/' + job['name']; mesh = charge(cible); ancien = {}
    if mesh:
        for s in mesh.get_editor_property('static_materials'): ancien[str(s.material_slot_name)] = s.material_interface
    p = unreal.ImportAssetParameters(); p.is_automated = True; p.destination_name = job['name']
    p.override_pipelines.append(unreal.SoftObjectPath('/Game/Casa/Pipelines/P_sansmat_simple'))
    if mesh: p.reimport_asset = mesh; p.reimport_source_index = 0
    objs = manager.import_asset(MODELES, manager.create_source_data(job['source']), p)
    ms = [o for o in objs if isinstance(o, unreal.StaticMesh)]
    if len(ms) != 1: log('RATÉ', cible, len(ms)); continue
    mesh = ms[0]
    if mesh.get_path_name().split('.')[0] != cible: lib.rename_asset(mesh.get_path_name(), cible); mesh = charge(cible)
    slots = mesh.get_editor_property('static_materials'); manque = []
    for i, s in enumerate(slots):
        role = str(s.material_slot_name); m = materiau(role, ancien)
        if m: s.set_editor_property('material_interface', m); slots[i] = s
        else: manque.append(role)
    mesh.set_editor_property('static_materials', slots)
    ns = mesh.get_editor_property('nanite_settings'); ns.enabled = False; mesh.set_editor_property('nanite_settings', ns)
    bs = mesh.get_editor_property('body_setup')
    if job['kind'] in ('mur', 'entree'): bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    else: bs.set_editor_property('collision_reponse', unreal.BodyCollisionResponse.BODY_COLLISION_DISABLED)
    mesh.set_editor_property('body_setup', bs)
    if job['kind'] == 'vegetation':
        sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); opts = unreal.StaticMeshReductionOptions(); st = []
        for pct, scr in [(1., 1.), (.45, .08), (.18, .025)]:
            x = unreal.StaticMeshReductionSettings(); x.percent_triangles = pct; x.screen_size = scr; st.append(x)
        opts.reduction_settings = st; opts.auto_compute_lod_screen_size = False
        if sub: sub.set_lods(mesh, opts)
        else: unreal.EditorStaticMeshLibrary.set_lods(mesh, opts)      # (commandlet : pas de sous-système d'éditeur)
    lib.save_loaded_asset(mesh, False); log(cible, 'ok', 'MANQUE ' + str(manque) if manque else '')
    del objs, ms, mesh; gc.collect()
# balustrades et entrées non réimportées : mêmes couleurs imposées
A_RECOLORER = [f'SM_ClotureJardin_{kind_}_{k_:02d}' for k_ in range(1, 51) for kind_ in ('Balustrade', 'Entree')]
A_RECOLORER += ['SM_ClotureJardin_Mur', 'SM_ClotureJardin_Pilier', 'SM_ClotureJardin_MurBas', 'SM_ClotureJardin_PilierChapeau']
for nom_ in A_RECOLORER:
    if True:
        m_ = charge(f'{MODELES}/{nom_}')
        if not m_: continue
        sl = m_.get_editor_property('static_materials'); ch = False
        for i, s_ in enumerate(sl):
            r_ = str(s_.material_slot_name)
            if r_ in FORCE: s_.set_editor_property('material_interface', FORCE[r_]); sl[i] = s_; ch = True
        if ch: m_.set_editor_property('static_materials', sl); lib.save_loaded_asset(m_, False)
log('balustrades / entrées recolorées')
(ICI / 'import_unreal.txt').write_text('\n'.join(journal), encoding='utf8')
