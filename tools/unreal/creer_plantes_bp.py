# Blueprints de plantes à placer à la main dans l'éditeur, comme avant dans Godot (2026-11-14, l'utilisateur) :
# chaque plante du jeu (posée d'habitude par ACasaInstances depuis instances.bin) est découpée en plusieurs Static Mesh
# (SM_I_xxx, mêmes matrices) ; on les réunit dans un Blueprint /Game/Casa/Plantes/BP_xxx, à l'échelle médiane des
# instances du jeu. Glisser le BP dans la vue, W déplacer, E tourner, R échelle, Ctrl+S.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/creer_plantes_bp.py
import json, statistics, math
import unreal
PLANTES = [('BP_Palmier_Dattier', 'tree_8', 'export_unreal'), ('BP_Palmier_Corniche', 'median_palm_tall', 'export_unreal_systemes'),
           ('BP_Palmier_B', 'median_palm_b', 'export_unreal_systemes'), ('BP_Arbre', 'tree_0', 'export_unreal'),
           ('BP_Buisson_Fleuri', 'tree_9', 'export_unreal'), ('BP_Haie_Basse', 'tree_10', 'export_unreal'),
           ('BP_Haie_Haute', 'tree_11', 'export_unreal'), ('BP_Agave', 'median_agave_1', 'export_unreal_systemes')]
DOSSIER = '/Game/Casa/Plantes'
outils = unreal.AssetToolsHelpers.get_asset_tools(); biblio = unreal.EditorAssetLibrary
sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); lib = unreal.SubobjectDataBlueprintFunctionLibrary
cache = {}
def donnees(d):
    if d not in cache:
        R = 'C:/dev/game/' + d + '/'
        cache[d] = (json.load(open(R + 'manifeste.json', encoding='utf8')).get('sortesProps', {}), json.load(open(R + 'instances.json', encoding='utf8')))
    return cache[d]
for nom, sorte, d in PLANTES:
    sortes, inst = donnees(d)
    pieces = [n for n, s in sortes.items() if s == sorte and inst.get(n)]
    if not pieces: unreal.log_warning('[plantes] %s : aucune pièce' % sorte); continue
    M = inst[pieces[0]]
    ech = statistics.median([math.sqrt(m[0] ** 2 + m[1] ** 2 + m[2] ** 2) for m in M[:5000]])
    chemin = DOSSIER + '/' + nom
    if biblio.does_asset_exist(chemin):
        bp = unreal.load_asset(chemin)                       # (existant : on le vide de ses composants)
        hs = sds.k2_gather_subobject_data_for_blueprint(bp)
        if len(hs) > 1: sds.delete_subobjects(hs[0], hs[1:], bp)
    else:
        fab = unreal.BlueprintFactory(); fab.set_editor_property('parent_class', unreal.Actor)
        bp = outils.create_asset(nom, DOSSIER, unreal.Blueprint, fab)
    hs = sds.k2_gather_subobject_data_for_blueprint(bp)
    if not hs: unreal.log_warning('[plantes] %s : pas de racine' % nom); continue
    racine = hs[0]
    n_ok = 0
    for p in pieces:
        sm = unreal.load_asset('/Game/Casa/Modeles/SM_%s' % p)
        if not sm: unreal.log_warning('[plantes] maillage absent SM_%s' % p); continue
        h, raison = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=racine, new_class=unreal.StaticMeshComponent, blueprint_context=bp))
        if not lib.is_handle_valid(h): unreal.log_warning('[plantes] %s : %s' % (p, raison)); continue
        sds.rename_subobject(h, unreal.Text(p))
        c = lib.get_object(lib.get_data(h))
        c.set_editor_property('static_mesh', sm)
        c.set_editor_property('relative_scale3d', unreal.Vector(ech, ech, ech))
        n_ok += 1
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    biblio.save_loaded_asset(bp, False)
    unreal.log('[plantes] %s : %d pièces, échelle %.4f' % (nom, n_ok, ech))
unreal.log('[plantes] fini')
