# Ajoute un brouillard volumétrique léger au niveau Casa (inspiré de la vidéo « Easy Fog »).
#   "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" C:\dev\Casa\Casa.uproject \
#       -ExecCmds="py C:/dev/game/tools/unreal/ambiance_brouillard.py"
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level('/Game/Maps/Casa')

existants = [a for a in acteurs.get_all_level_actors() if isinstance(a, unreal.ExponentialHeightFog)]
print('[ambiance] brouillards existants :', len(existants))
if existants:
    fog = existants[0]
    print('[ambiance] réutilisation du brouillard existant')
else:
    fog = acteurs.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    fog.set_actor_label('Brouillard_corniche')
    print('[ambiance] brouillard créé')

comp = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
try:
    comp.set_editor_property('fog_density', 0.02)
    comp.set_editor_property('fog_height_falloff', 0.22)
    comp.set_editor_property('start_distance', 1200.0)
    comp.set_editor_property('fog_inscattering_luminance', unreal.LinearColor(1.0, 0.72, 0.52, 1.0))
    comp.set_editor_property('enable_volumetric_fog', True)
    comp.set_editor_property('volumetric_fog_extinction_scale', 0.05)
    comp.set_editor_property('volumetric_fog_scattering_distribution', 0.65)
    comp.set_editor_property('volumetric_fog_albedo', unreal.Color(255, 225, 200, 255))
    print('[ambiance] réglages appliqués')
except Exception as e:
    print('[ambiance] réglages partiels :', e)

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print('[ambiance] niveau sauvé')
unreal.SystemLibrary.quit_editor()
