# Test Water Advanced : lac + objet flottant avec BuoyancyComponent (2026-11-17).
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level('/Game/Maps/Casa')

# nettoyer les anciens tests
for a in acteurs.get_all_level_actors():
    if a.get_actor_label().startswith('Test_eau_') or a.get_actor_label().startswith('Test_flottant'):
        acteurs.destroy_actor(a)

# lac de test près de la corniche, dans une zone dégagée
pos = unreal.Vector(-250000.0, 30000.0, 0.0)
lac = acteurs.spawn_actor_from_class(unreal.WaterBodyLake, pos, unreal.Rotator(0, 0, 0))
lac.set_actor_label('Test_eau_lac')
print('[water] lac créé', lac.get_actor_location())

# cube flottant
cube = acteurs.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(-250000.0, 30000.0, 300.0), unreal.Rotator(0, 0, 0))
cube.set_actor_label('Test_flottant_cube')
comp = cube.static_mesh_component
comp.set_static_mesh(unreal.load_asset('/Engine/BasicShapes/Cube.Cube'))
comp.set_mobility(unreal.ComponentMobility.MOVABLE)
comp.set_simulate_physics(True)
try:
    comp.set_mass_override_in_kg(100.0)
except Exception as e:
    print('[water] masse :', e)

try:
    buoy = cube.add_component(unreal.BuoyancyComponent)
    data = unreal.BuoyancyData()
    pontoon = unreal.SphericalPontoon()
    pontoon.set_editor_property('radius', 60.0)
    data.set_editor_property('pontoons', [pontoon])
    buoy.set_editor_property('buoyancy_data', data)
    print('[water] BuoyancyComponent ajouté')
except Exception as e:
    print('[water] buoyancy :', e)

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print('[water] niveau sauvé')
unreal.SystemLibrary.quit_editor()
