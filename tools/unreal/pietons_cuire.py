# Piétons MetaHuman de City Sample (2026-11-13) : dans le projet City Sample, le code d'Epic (BP_CrowdCharacter,
# ACitySampleCrowdCharacter) tire au hasard N personnages (corps, tête MetaHuman, haut, bas, chaussures, cheveux,
# accessoire) ; on « cuit » chacun : ses matériaux dynamiques deviennent des instances de matériau enregistrées
# (/Game/Crowd/Cuits/P<i>/...) avec leurs paramètres, et on écrit la liste des pièces (export_unreal/pietons.json).
# city_sample_extraire.py (CASA_CS_PAQUETS=export_unreal/pietons_paquets.txt) puis city_sample_copier.py les
# recopient dans Casa ; ACasaPieton assemble les pièces.
# Commandlet dans City Sample : UnrealEditor-Cmd CitySample.uproject -run=pythonscript -script=pietons_cuire.py
import json, os
import unreal
N = int(os.environ.get('CASA_PIETONS_N', '48'))
outils = unreal.AssetToolsHelpers.get_asset_tools()
biblio = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
RACINE = '/Game/Crowd/Cuits'
if biblio.does_directory_exist(RACINE): biblio.delete_directory(RACINE)
bp = unreal.load_asset('/Game/Crowd/Blueprints/BP_CrowdCharacter')
a = unreal.EditorLevelLibrary.spawn_actor_from_class(bp.generated_class(), unreal.Vector(0, 0, 0))
for k, v in (('should_async_load', False), ('enable_hair', True), ('use_cards', True)):
    try: a.set_editor_property(k, v)
    except Exception: pass

def cuire(mid, dossier, nom):
    """instance dynamique -> instance de matériau enregistrée (mêmes paramètres)"""
    if mid is None: return None
    if not isinstance(mid, unreal.MaterialInstanceDynamic): return mid.get_path_name()
    parent = mid.get_editor_property('parent')
    mic = outils.create_asset(nom, dossier, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mic.set_editor_property('parent', parent)
    for p in mid.get_editor_property('scalar_parameter_values'):
        mel.set_material_instance_scalar_parameter_value(mic, p.parameter_info.name, p.parameter_value)
    for p in mid.get_editor_property('vector_parameter_values'):
        mel.set_material_instance_vector_parameter_value(mic, p.parameter_info.name, p.parameter_value)
    for p in mid.get_editor_property('texture_parameter_values'):
        if p.parameter_value: mel.set_material_instance_texture_parameter_value(mic, p.parameter_info.name, p.parameter_value)
    mel.update_material_instance(mic)
    biblio.save_loaded_asset(mic)
    return mic.get_path_name()

pietons, paquets = [], set()
for i in range(N):
    a.randomize_from_stream(unreal.RandomStream(1000 + i * 7919))
    dossier = '%s/P%02d' % (RACINE, i)
    p = {'pieces': [], 'cheveux': [], 'accessoire': None}
    for c in a.get_components_by_class(unreal.SkeletalMeshComponent):
        m = c.get_editor_property('skeletal_mesh_asset')
        if not m: continue
        paquets.add(m.get_path_name().split('.')[0])
        mats = []
        for k in range(c.get_num_materials()):
            chemin = cuire(c.get_material(k), dossier, 'MI_%s_%d' % (c.get_name(), k))
            mats.append(chemin)
            if chemin: paquets.add(chemin.split('.')[0])
        p['pieces'].append({'emplacement': c.get_name(), 'maillage': m.get_path_name(), 'materiaux': mats})
    for c in a.get_components_by_class(unreal.ActorComponent):
        n = c.get_class().get_name()
        if 'Groom' in n and c.is_visible():
            g = c.get_editor_property('groom_asset')
            if not g: continue
            b = c.get_editor_property('binding_asset')
            p['cheveux'].append({'emplacement': c.get_name(), 'groom': g.get_path_name(), 'liaison': b.get_path_name() if b else None})
            paquets.add(g.get_path_name().split('.')[0])
            if b: paquets.add(b.get_path_name().split('.')[0])
        if n == 'StaticMeshComponent' and c.get_editor_property('static_mesh') and c.is_visible():
            sm = c.get_editor_property('static_mesh'); t = c.get_relative_transform()
            p['accessoire'] = {'maillage': sm.get_path_name(), 'prise': str(c.get_attach_socket_name()),
                               'position': [t.translation.x, t.translation.y, t.translation.z],
                               'rotation': [t.rotation.rotator().roll, t.rotation.rotator().pitch, t.rotation.rotator().yaw]}
            paquets.add(sm.get_path_name().split('.')[0])
    corps = [x['maillage'] for x in p['pieces'] if x['emplacement'] == 'Additional_Body']
    p['sexe'] = 'f' if corps and '/Female/' in corps[0] else 'm'
    pietons.append(p)
json.dump(pietons, open(r'C:\dev\game\export_unreal\pietons.json', 'w', encoding='utf8'), indent=1)
open(r'C:\dev\game\export_unreal\pietons_paquets.txt', 'w', encoding='utf8').write('\n'.join(sorted(paquets)))
