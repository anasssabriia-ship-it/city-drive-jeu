# (2026-11-16) Véhicules City Sample dans la circulation (CasaCirculation, « cs:<dossier> ») : le code les charge par chemin,
# le cuiseur ne les voit pas. Étiquette PAL_CitySample (dans /Game/Casa/Trafic, toujours cuit) listant les maillages
# statiques utilisés (pas les squelettes ni le reste des 5 Go de /Game/Vehicle).
import unreal
V = ['vehCar_vehicle02', 'vehCar_vehicle03', 'vehCar_vehicle05', 'vehCar_vehicle06', 'vehCar_vehicle07', 'vehCar_vehicle12', 'vehCar_vehicle13',
     'vehVan_vehicle01', 'vehVan_vehicle09', 'vehTruck_vehicle04', 'vehTruck_vehicle08', 'vehTruck_vehicle11', 'vehBus_vehicle10']
biblio = unreal.EditorAssetLibrary; chemins = []
for v in V:
    for p in ('SM_%s_No_Wheel', 'SM_%s', 'SM_Wheel_Front_L_%s', 'SM_Wheel_Front_R_%s', 'SM_Wheel_Rear_L_%s', 'SM_Wheel_Rear_R_%s'):
        c = '/Game/Vehicle/%s/Mesh/%s' % (v, p % v)
        if biblio.does_asset_exist(c):
            if p == 'SM_%s' and biblio.does_asset_exist('/Game/Vehicle/%s/Mesh/SM_%s_No_Wheel' % (v, v)): continue
            chemins.append(c)
NOM = '/Game/Casa/Trafic/PAL_CitySample'
if biblio.does_asset_exist(NOM): biblio.delete_asset(NOM)
lab = unreal.AssetToolsHelpers.get_asset_tools().create_asset('PAL_CitySample', '/Game/Casa/Trafic', unreal.PrimaryAssetLabel, None)
lab.set_editor_property('explicit_assets', [unreal.load_asset(c) for c in chemins])
lab.set_editor_property('label_assets_in_my_directory', False)
r = lab.get_editor_property('rules'); r.set_editor_property('cook_rule', unreal.PrimaryAssetCookRule.ALWAYS_COOK); lab.set_editor_property('rules', r)
biblio.save_loaded_asset(lab)
open(r'C:\dev\game\export_unreal\cuisson_city_sample.txt', 'w').write('%d maillages\n' % len(chemins) + '\n'.join(chemins))
