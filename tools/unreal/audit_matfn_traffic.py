"""Audit lecture seule des appels de fonctions materiaux vehicules et des fonctions disponibles.

Cherche ou est referencee MF_UnpackTrafficVehicleInstanceCustomData (/Traffic), absente du projet,
et verifie si une fonction equivalente existe deja sous un autre chemin.
"""
import unreal

OUT = r'C:\dev\game\export_unreal\audit_matfn_traffic.txt'
L = []
FONCS = [
    '/Game/Vehicle/Material/MaterialFunction/VehicleImperfection',
    '/Game/Vehicle/Material/MaterialFunction/VehicleEmissive',
    '/Game/Vehicle/Material/MaterialFunction/DynamicVehicleDamage',
]

reg = unreal.AssetRegistryHelpers.get_asset_registry()
trouvees = []
for a in reg.get_all_assets():
    if str(a.asset_class_path.asset_name) != 'MaterialFunction':
        continue
    n = str(a.asset_name).lower()
    if 'traffic' in n or 'unpack' in n or 'customdata' in n:
        trouvees.append(str(a.package_name))
L.append('FONCTIONS DISPONIBLES traffic/unpack/customdata : %d' % len(trouvees))
L += ['  ' + x for x in sorted(trouvees)[:80]]

for chemin in FONCS:
    f = unreal.load_asset(chemin)
    L.append('')
    L.append('== %s -> %s' % (chemin, 'OK' if f else 'INTROUVABLE'))
    if not f:
        continue
    mel = unreal.MaterialEditingLibrary
    try:
        noeuds = list(mel.get_material_function_expressions(f))
    except Exception as e:
        L.append('   expressions indisponibles : %s' % e)
        continue
    appels = [n for n in noeuds if n.get_class().get_name() == 'MaterialExpressionMaterialFunctionCall']
    L.append('   %d noeuds, %d appels de fonction materiau' % (len(noeuds), len(appels)))
    for n in appels:
        ref = None
        try:
            v = n.get_editor_property('function')
            if v:
                ref = v.get_path_name()
        except Exception:
            pass
        L.append('   %-42s %s' % (n.get_name(), ref or 'REFERENCE NULLE (Missing Material Function)'))

open(OUT, 'w', encoding='utf8').write('\n'.join(L) + '\n')
unreal.log('[matfn] rapport ecrit ' + OUT)
