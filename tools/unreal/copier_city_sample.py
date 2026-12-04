# Véhicules City Sample du trafic (2026-11-16) : les 65 maillages listés dans PAL_CitySample sont copiés dans
# /Game/Casa/Trafic/CitySample/<véhicule>/ (dossier toujours cuit ; l'étiquette de cuisson n'était pas prise en compte).
# CasaCirculation.cpp les charge depuis là.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/copier_city_sample.py
import unreal
B = unreal.EditorAssetLibrary
pal = unreal.load_asset('/Game/Casa/Trafic/PAL_CitySample')
n = 0; err = []
for a in pal.get_editor_property('explicit_assets'):
    src = a.get_path_name().split('.')[0]            # /Game/Vehicle/<v>/Mesh/<nom>
    p = src.split('/'); dst = '/Game/Casa/Trafic/CitySample/%s/%s' % (p[3], p[-1])
    if B.does_asset_exist(dst): n += 1; continue
    if B.duplicate_asset(src, dst): B.save_asset(dst, False); n += 1
    else: err.append(src)
open(r'C:\dev\game\export_unreal\copier_city_sample.txt', 'w').write('%d copiés, erreurs %s' % (n, err))
