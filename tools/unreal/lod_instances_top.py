"""Genere des LODs sur les meshes reellement instancies et lourds (2026-11-20).

Contrairement a lod_arbres.py, la selection ne se fait pas sur le nom du materiau
(les gros models ont des materiaux M_xxxx opaques) mais sur le nombre d'instances
lu dans instances.bin. Seuls les meshes avec >= 1500 triangles, sans LOD, non
Nanite et opaques sont traites. Les uassets sont sauvegardes avant modification.

Usage : UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript
        -script=C:/dev/game/tools/unreal/lod_instances_top.py -unattended -nop4 -nosplash
"""
import json
import os
import shutil
import unreal

SRC = r'C:\dev\game\export_unreal\instances_top.json'
RAPPORT = r'C:\dev\game\export_unreal\lod_instances_top.txt'
BACKUP = r'C:\dev\game\backup_lod_20261120'
SEUIL_TRI = 1500
MAX_MODELLES = 60

os.makedirs(BACKUP, exist_ok=True)
data = json.load(open(SRC, encoding='utf8'))
voulus = {x['modele']: x['n'] for x in data['lignes'][:MAX_MODELLES]}

reg = unreal.AssetRegistryHelpers.get_asset_registry()
par_nom = {}
for a in reg.get_assets_by_path('/Game/Casa/Modeles', True):
    nom = str(a.asset_name)
    if nom in voulus:
        par_nom[nom] = str(a.package_name)

# -run=pythonscript (commandlet) renvoie None pour le sous-systeme et la vieille API
# EditorStaticMeshLibrary.set_lods est un no-op (retour -1). Ce script doit donc etre lance
# avec UnrealEditor.exe -ExecCmds="py ..." -unattended, comme lod_arbres.py (17/11).
sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
if sub is None:
    raise RuntimeError('StaticMeshEditorSubsystem indisponible : lancer via UnrealEditor.exe -ExecCmds="py ..."')
mel = unreal.MaterialEditingLibrary
L = []
faits, ignores, erreurs = 0, 0, 0

for nom in sorted(voulus, key=lambda n: -voulus[n]):
    path = par_nom.get(nom)
    if not path:
        continue
    sm = unreal.load_asset(path)
    if not isinstance(sm, unreal.StaticMesh):
        continue
    try:
        tris = sm.get_num_triangles(0)
        nlod = sm.get_num_lods()
        nanite = sm.get_editor_property('nanite_settings').enabled
    except Exception as e:
        L.append('%-34s Lecture impossible : %s' % (nom, e))
        erreurs += 1
        continue
    opaque = True
    try:
        for i in range(max(1, sm.get_num_sections(0))):
            m = sm.get_material(i)
            if m and 'OPAQUE' not in str(m.get_editor_property('blend_mode')).upper():
                opaque = False
                break
    except Exception:
        pass
    if tris < SEUIL_TRI or nlod > 1 or nanite or not opaque:
        L.append('%-34s ignore n=%-7d tri=%-6d lods=%d nanite=%s opaque=%s' %
                 (nom, voulus[nom], tris, nlod, nanite, opaque))
        ignores += 1
        continue

    uasset = r'C:\dev\Casa\Content\Casa\Modeles\%s.uasset' % nom
    if os.path.exists(uasset):
        shutil.copy2(uasset, os.path.join(BACKUP, nom + '.uasset'))
    try:
        opts = unreal.StaticMeshReductionOptions()
        settings = []
        for pct, screen in ((1.0, 1.0), (0.5, 0.5), (0.25, 0.25)):
            s = unreal.StaticMeshReductionSettings()
            s.set_editor_property('percent_triangles', pct)
            s.set_editor_property('screen_size', screen)
            settings.append(s)
        opts.set_editor_property('reduction_settings', settings)
        count = sub.set_lods(sm, opts)
        apres = sm.get_num_lods()
        unreal.EditorAssetLibrary.save_loaded_asset(sm, False)
        L.append('%-34s FAIT n=%-7d tri=%-6d -> %d LODs (retour %s, sauvegarde %s)' %
                 (nom, voulus[nom], tris, apres, count, os.path.exists(os.path.join(BACKUP, nom + '.uasset'))))
        faits += 1
    except Exception as e:
        L.append('%-34s ECHEC : %s' % (nom, e))
        erreurs += 1

L.insert(0, 'LOD instances — %d faits, %d ignores, %d erreurs (seuil %d tri, top %d)' %
         (faits, ignores, erreurs, SEUIL_TRI, MAX_MODELLES))
open(RAPPORT, 'w', encoding='utf8').write('\n'.join(L) + '\n')
unreal.log('[lod_instances] ' + L[0] + ' -> ' + RAPPORT)
unreal.SystemLibrary.quit_editor()
