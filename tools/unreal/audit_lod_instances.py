"""Audit lecture seule des meshes les plus instancies : LODs, triangles, Nanite, materieux.

Usage : UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript
        -script=C:/dev/game/tools/unreal/audit_lod_instances.py -unattended -nop4 -nosplash
"""
import json
import unreal

TOP = r'C:\dev\game\export_unreal\instances_top.json'
OUT = r'C:\dev\game\export_unreal\audit_lod_instances.txt'
data = json.load(open(TOP, encoding='utf8'))
lignes = data['lignes'][:60]
voulus = {x['modele'] for x in lignes}
counts = {x['modele']: x['n'] for x in lignes}

reg = unreal.AssetRegistryHelpers.get_asset_registry()
par_nom = {}
for chemin in ('/Game/Casa/Modeles', '/Game/Casa/Trafic', '/Game/Casa/Reperes'):
    for a in reg.get_assets_by_path(chemin, True):
        nom = str(a.asset_name)
        if nom in voulus:
            par_nom[nom] = str(a.package_name)

sortie = []
for x in lignes:
    nom = x['modele']
    path = par_nom.get(nom)
    if not path:
        sortie.append('%-34s n=%-8d INTROUVABLE' % (nom, x['n']))
        continue
    sm = unreal.load_asset(path)
    if not isinstance(sm, unreal.StaticMesh):
        sortie.append('%-34s n=%-8s type inattendu %s' % (nom, x['n'], path))
        continue
    try:
        tris = sm.get_num_triangles(0)
    except Exception:
        tris = -1
    try:
        nlod = sm.get_num_lods()
    except Exception:
        nlod = -1
    try:
        nanite = sm.get_editor_property('nanite_settings').enabled
    except Exception:
        nanite = '?'
    mats = []
    blend = []
    try:
        for i in range(max(1, sm.get_num_sections(0))):
            m = sm.get_material(i)
            if m:
                mats.append(m.get_name())
                blend.append(str(m.get_editor_property('blend_mode')))
    except Exception:
        pass
    translucide = any('TRANSLUCENT' in b.upper() or 'MASKED' in b.upper() for b in blend)
    sortie.append('%-34s n=%-8d tri=%-8d lods=%d nanite=%-5s translucide=%-5s %s  %s' %
                  (nom, x['n'], tris, nlod, nanite, translucide, ','.join(sorted(set(mats))), path))

open(OUT, 'w', encoding='utf8').write('\n'.join(sortie) + '\n')
unreal.log('[audit_lod] rapport ecrit : %s (%d meshes)' % (OUT, len(par_nom)))
