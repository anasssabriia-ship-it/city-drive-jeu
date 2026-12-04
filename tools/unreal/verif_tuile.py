import unreal
sm = unreal.load_asset('/Game/Casa/Tuiles/SM_tile_0__10')
for s in list(sm.get_editor_property('static_materials'))[:6]:
    mi = s.get_editor_property('material_interface')
    unreal.log('[casa] slot %s -> %s' % (s.get_editor_property('material_slot_name'), mi.get_path_name() if mi else None))
mi = unreal.load_asset('/Game/Casa/Materiaux/M_8i8j9i')
unreal.log('[casa] MI %s classe %s parent %s' % (mi, mi.get_class().get_name() if mi else None, mi.get_editor_property('parent') if mi else None))
deps = unreal.AssetRegistryHelpers.get_asset_registry().get_dependencies('/Game/Casa/Tuiles/SM_tile_0__10', unreal.AssetRegistryDependencyOptions())
unreal.log('[casa] deps %s' % [str(d) for d in (deps or [])][:12])
