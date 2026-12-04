# CrÃ©e un Blueprint d'objet flottant (cube + BuoyancyComponent) et le pose sur le lac de test.
import unreal

chemin = '/Game/Casa/Blueprints'
nom = 'BP_ObjetFlottant'
cible = chemin + '/' + nom

if unreal.EditorAssetLibrary.does_asset_exist(cible):
    unreal.EditorAssetLibrary.delete_asset(cible)
    print('[bp] ancien supprimÃ©', cible)
factory = unreal.BlueprintFactory()
factory.set_editor_property('parent_class', unreal.Actor)
bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset(nom, chemin, unreal.Blueprint, factory)
print('[bp] crÃ©Ã©', cible)

sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
root = sub.k2_gather_subobject_data_for_blueprint(bp)[0]

# StaticMeshComponent
params = unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.StaticMeshComponent, blueprint_context=bp)
handle, err = sub.add_new_subobject(params)
print('[bp] mesh', err)
sub.rename_subobject(handle, 'Cube')
mesh_comp = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(sub.k2_find_subobject_data_from_handle(handle))
mesh_comp.set_editor_property('static_mesh', unreal.load_asset('/Engine/BasicShapes/Cube.Cube'))
mesh_comp.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
mesh_comp.set_simulate_physics(True)
try:
    mesh_comp.set_mass_override_in_kg(100.0, 'None')
except Exception as e:
    print('[bp] masse', e)

# BuoyancyComponent
params2 = unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.BuoyancyComponent, blueprint_context=bp)
handle2, err2 = sub.add_new_subobject(params2)
print('[bp] buoyancy', err2)
sub.rename_subobject(handle2, 'Flottabilite')
buoy = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(sub.k2_find_subobject_data_from_handle(handle2))
try:
    data = unreal.BuoyancyData()
    pontoon = unreal.SphericalPontoon()
    pontoon.set_editor_property('radius', 60.0)
    data.set_editor_property('pontoons', [pontoon])
    buoy.set_editor_property('buoyancy_data', data)
except Exception as e:
    print('[bp] pontoons par défaut :', e)

unreal.EditorAssetLibrary.save_loaded_asset(bp)
print('[bp] sauvÃ©')

# poser une instance sur le lac
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level('/Game/Maps/Casa')
for a in acteurs.get_all_level_actors():
    if a.get_actor_label() == 'Test_flottant_cube':
        acteurs.destroy_actor(a)
classe = bp.generated_class()
inst = acteurs.spawn_actor_from_class(classe, unreal.Vector(-250000.0, 30000.0, 300.0), unreal.Rotator(0, 0, 0))
inst.set_actor_label('Test_flottant_BP')
les.save_current_level()
print('[bp] instance posÃ©e', inst.get_actor_location())
unreal.SystemLibrary.quit_editor()


