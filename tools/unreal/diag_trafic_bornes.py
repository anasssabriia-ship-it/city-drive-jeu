# (2026-11-15) murs invisibles autour du trafic ? taille des boîtes de collision = bornes des modèles /Game/Casa/Trafic
import unreal
reg = unreal.AssetRegistryHelpers.get_asset_registry(); L = []
for a in reg.get_assets_by_path('/Game/Casa/Trafic', True):
    if str(a.asset_class_path.asset_name) != 'StaticMesh': continue
    sm = a.get_asset(); b = sm.get_bounding_box(); e = b.max - b.min
    L.append('%-40s %6.0f x %6.0f x %6.0f cm   min %s' % (sm.get_name(), e.x, e.y, e.z, b.min))
open(r'C:\dev\game\export_unreal\diag_trafic_bornes.txt', 'w', encoding='utf8').write('\n'.join(sorted(L)))
