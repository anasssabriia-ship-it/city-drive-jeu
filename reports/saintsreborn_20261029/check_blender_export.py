"""Exercise the source add-on's GLB path without installing it or using game data."""
import bpy
import importlib.util
import json
from pathlib import Path
import struct

source = Path('/home/videtics/Documents/videtics/gitlab/SaintsReborn/tools/mapconv/blender/saints_reborn_map_exporter/__init__.py')
spec = importlib.util.spec_from_file_location('saints_reborn_map_exporter', source, submodule_search_locations=[str(source.parent)])
addon = importlib.util.module_from_spec(spec)
spec.loader.exec_module(addon)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon.register()
try:
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, -1))
    bpy.context.scene.cursor.location = (2, 3, 4)
    bpy.ops.saintsreborn.add_marker(kind='spawn')
    bpy.context.scene.cursor.location = (5, 6, 1)
    bpy.ops.saintsreborn.add_marker(kind='weapon', weapon='ak47')
    bpy.context.scene.cursor.location = (-5, 1, 1)
    bpy.ops.saintsreborn.add_marker(kind='vehicle', vehicle='fixture_car')
    out = Path('/tmp/codex_saintsreborn_audit_20261029/addon-test.glb')
    addon.export_glb(bpy.context, str(out))
    data = out.read_bytes()
    size, tag = struct.unpack_from('<II', data, 12)
    assert tag == 0x4E4F534A
    doc = json.loads(data[20:20 + size])
    markers = [n for n in doc['nodes'] if n.get('extras', {}).get('sr_type')]
    assert {n['extras']['sr_type'] for n in markers} == {'spawn', 'weapon', 'vehicle'}
    assert next(n for n in markers if n['extras']['sr_type'] == 'weapon')['extras']['sr_value'] == 'ak47'
    assert next(n for n in markers if n['extras']['sr_type'] == 'vehicle')['extras']['sr_value'] == 'fixture_car'
    print('PASS Blender GLB-only export: 3 typed markers and values preserved in glTF extras')
finally:
    addon.unregister()
