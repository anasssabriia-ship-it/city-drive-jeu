# (2026-11-30) Voitures City Sample de la circulation -> FBX, pour en faire des voitures conduisibles par la chaîne
# habituelle (voiture_squelette.py -> voiture.py). Pour chaque véhicule de /Game/Casa/Trafic/CitySample/<v>/ :
# carrosserie (SM_<v>_No_Wheel, sinon SM_<v> avec ses roues fixes) et les 4 roues SM_Wheel_* (déjà placées dans le
# repère de la voiture), Nanite coupé en mémoire (sinon l'export FBX prend le maillage de repli, grossier ; rien
# n'est sauvé) -> export_unreal/voitures_cs/<v>/{corps,WheelFL,WheelFR,WheelRL,WheelRR}.fbx + <v>.json (matériaux, bornes).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/voitures_toutes/cs_exporter.py
import json, os
import unreal
OUT = r'C:\dev\game\export_unreal\voitures_cs'
VEH = ['vehCar_vehicle02', 'vehCar_vehicle03', 'vehCar_vehicle05', 'vehCar_vehicle06', 'vehCar_vehicle07', 'vehCar_vehicle12',
       'vehCar_vehicle13', 'vehVan_vehicle01', 'vehVan_vehicle09', 'vehTruck_vehicle04', 'vehTruck_vehicle08',
       'vehTruck_vehicle11', 'vehBus_vehicle10']
if os.environ.get('CASA_CS'): VEH = os.environ['CASA_CS'].split(',')
def log(*a): unreal.log('[casa-cs] ' + ' '.join(str(x) for x in a))
journal = []

def exporter(a, fichier):
    try:
        ns = a.get_editor_property('nanite_settings')
        if ns.enabled:
            ns.enabled = False; a.set_editor_property('nanite_settings', ns)
    except Exception as e: log('nanite ?', e)
    t = unreal.AssetExportTask()
    t.object = a; t.filename = fichier; t.automated = True; t.prompt = False; t.replace_identical = True
    t.exporter = unreal.StaticMeshExporterFBX()
    o = unreal.FbxExportOption(); o.collision = False; o.level_of_detail = False; o.ascii = False
    t.options = o
    return unreal.Exporter.run_asset_export_task(t)

for v in VEH:
    base = '/Game/Casa/Trafic/CitySample/%s/' % v
    corps = unreal.load_asset(base + 'SM_%s_No_Wheel' % v); complet = corps is None
    if complet: corps = unreal.load_asset(base + 'SM_%s' % v)
    pieces = {'corps': corps}
    for k, p in (('WheelFL', 'Front_L'), ('WheelFR', 'Front_R'), ('WheelRL', 'Rear_L'), ('WheelRR', 'Rear_R')):
        pieces[k] = unreal.load_asset(base + 'SM_Wheel_%s_%s' % (p, v))
    os.makedirs(os.path.join(OUT, v), exist_ok=True)
    info = {'vehicule': v, 'carrosserie_avec_roues': complet, 'pieces': {}}
    for k, a in pieces.items():
        if not a: log('ABSENT', v, k); info['pieces'][k] = None; continue
        try: tri = a.get_num_triangles(0)
        except Exception: tri = -1
        ok = exporter(a, os.path.join(OUT, v, k + '.fbx'))
        b = a.get_bounding_box()
        mats = []
        for m in a.get_editor_property('static_materials'):
            mi = m.get_editor_property('material_interface')
            mats.append({'slot': str(m.get_editor_property('material_slot_name')), 'materiau': mi.get_path_name() if mi else None,
                         'nom': mi.get_name() if mi else None})
        info['pieces'][k] = {'asset': a.get_path_name(), 'export': ok, 'triangles': tri,
                             'min': [b.min.x, b.min.y, b.min.z], 'max': [b.max.x, b.max.y, b.max.z], 'materiaux': mats}
        log(v, k, 'export', ok, 'tri', tri)
    json.dump(info, open(os.path.join(OUT, v + '.json'), 'w', encoding='utf8'), indent=1)
    journal.append('%s %s' % (v, 'complet' if complet else 'sans roues'))
open(os.path.join(OUT, 'export.log'), 'w', encoding='utf8').write('\n'.join(journal) + '\nFINI\n')
log('fini')
