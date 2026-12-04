from pathlib import Path
import bpy
root=Path(__file__).resolve().parents[3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/'render-backups/trois_batiments_refinement_20261111/before/hotel_balcons_reference/hotel_balcons_reference_claude.glb'))
for name in ['Pierre beige','Enduit blanc chaud']:
 m=bpy.data.materials[name]
 print('MATERIAL',name)
 for n in m.node_tree.nodes:print(n.name,n.type,getattr(getattr(n,'image',None),'name',None),[(x.name,len(x.links)) for x in n.inputs if x.is_linked])
 for l in m.node_tree.links:print('LINK',l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name)
import json,struct
folder=root/'render-backups/trois_batiments_refinement_20261111'
def dump(stage):
 p=folder/('inspect-'+stage+'.glb');bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB')
 b=p.read_bytes();j=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
 print('STAGE',stage,[(m['name'],m['pbrMetallicRoughness'].get('baseColorTexture')) for m in j['materials'] if m['name'] in ['Pierre beige','Enduit blanc chaud']])
dump('import')
for image in bpy.data.images:
 if image.type=='IMAGE':image.pack()
dump('pack')
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'inspect.blend'))
dump('save')
