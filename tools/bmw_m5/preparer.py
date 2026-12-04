# BMW M5 F90 (2026-11-23) : préparation reprise de Codex (resultats_codex/mercedes_190e_principale/preparer.py) :
# roues WheelFL/FR/RL/RR, avant +X, empattement réel 2,982 m, sol à z = 0. blender -b -P tools/bmw_m5/preparer.py
import bpy,math
from mathutils import Matrix,Vector
from pathlib import Path
r=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='C:/dev/game/resultats_codex/2018_bmw_m5_f90.glb')
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
def label(o):return o.name.upper()+' '+(label(o.parent) if o.parent else '')
labels={o:label(o) for o in objs}
for o in objs:
 mat=o.matrix_world.copy();o.parent=None;o.data=o.data.copy();o.data.transform(mat);o.matrix_world=Matrix()
def center(o):
 pts=[v.co for v in o.data.vertices]
 return Vector([(min(p[k] for p in pts)+max(p[k] for p in pts))/2 for k in range(3)])
matn=lambda o:' '.join(s.material.name for s in o.material_slots if s.material)
tyres=[o for o in objs if 'mm_tyre' in matn(o)]
assert len(tyres)==4,[(x.name,labels[x]) for x in tyres]
cs=[center(o) for o in tyres];mid=sum(cs,Vector())/4
hood=center(next(o for o in objs if 'LOD_A_FRONTBUMPER' in labels[o]))
forward=(hood-mid);axis=max([0,1],key=lambda k:abs(forward[k]));direction=Vector((0,0,0));direction[axis]=1 if forward[axis]>0 else -1
rot=Matrix.Rotation(-math.atan2(direction.y,direction.x),4,'Z')
scale=2.982/(max(c[axis] for c in cs)-min(c[axis] for c in cs))
for o in objs:o.data.transform(Matrix.Scale(scale,4)@rot@Matrix.Translation(-mid))
cs=[center(o) for o in tyres]
groups=[[o] for o in tyres]
for o in objs:
 if ('mm_wheel' in matn(o) or 'mm_rotor' in matn(o)) and o not in tyres:
  i=min(range(4),key=lambda i:(cs[i]-center(o)).length);groups[i].append(o)
for parts,c in zip(groups,cs):
 bpy.ops.object.select_all(action='DESELECT')
 for o in parts:o.select_set(True)
 bpy.context.view_layer.objects.active=parts[0];bpy.ops.object.join()
 parts[0].name='Wheel'+('F' if c.x>0 else 'R')+('L' if c.y>0 else 'R')
bas=min((v.co.z) for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith('Wheel') for v in o.data.vertices)
for o in bpy.context.scene.objects:
 if o.type=='MESH':o.data.transform(Matrix.Translation((0,0,-bas)))
print('SOL',bas)
for o in bpy.context.scene.objects:
 if o.type=='MESH' and not o.name.startswith('Wheel'):o.name='BodyPart'
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.context.scene.objects:
 if o.type=='MESH':o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(r/'normalise.glb'),export_format='GLB',use_selection=True)
