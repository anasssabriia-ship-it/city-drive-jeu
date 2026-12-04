"""Shared Blender construction/export helpers for the architectural V2 assets."""
from collections import defaultdict
from pathlib import Path
import json
import math
import os
import shutil
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'assets/image_models_20261025/buildings_3d_v2'
OUTPUT_ROOT = Path(os.environ['BUILDING_V2_OUTPUT_ROOT']) if os.environ.get('BUILDING_V2_OUTPUT_ROOT') else BASE


class Building:
    def __init__(self, key):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.key = key
        self.out = OUTPUT_ROOT / key
        self.out.mkdir(parents=True, exist_ok=True)
        self.groups = defaultdict(list)
        self.checks = []

    def mat(self, name, color, rough=.75, metal=0, image=None, alpha=1):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.diffuse_color = (*color, alpha)
        p = m.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = (*color, 1)
        p.inputs['Roughness'].default_value = rough
        p.inputs['Metallic'].default_value = metal
        p.inputs['Alpha'].default_value = alpha
        if alpha < 1:
            m.surface_render_method = 'DITHERED'
        if image:
            im = bpy.data.images.load(str(image), check_existing=True)
            im.pack()
            node = m.node_tree.nodes.new('ShaderNodeTexImage')
            node.image = im
            m.node_tree.links.new(node.outputs['Color'], p.inputs['Base Color'])
        return m

    def add(self, obj, name, mat, group):
        obj.name = name
        obj.data.materials.append(mat)
        self.groups[group].append(obj)
        return obj

    def box(self, name, loc, dims, mat, group='Structure', bevel=0, angle=0):
        # Direct mesh creation avoids reevaluating the whole scene per window.
        x,y,z = (float(v)/2 for v in dims)
        me = bpy.data.meshes.new(name)
        me.from_pydata([(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
                       (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)], [],
                      [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)])
        me.update()
        ob = bpy.data.objects.new(name,me)
        bpy.context.collection.objects.link(ob)
        ob.location = loc
        ob.rotation_euler.z = angle
        uv = me.uv_layers.new(name='UVMap')
        for face in me.polygons:
            for li in face.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co + ob.location
                if abs(face.normal.z) > .5:
                    coords = (co.x, co.y)
                elif abs(face.normal.y) > .5:
                    coords = (co.x, co.z)
                else:
                    coords = (co.y, co.z)
                uv.data[li].uv = (coords[0] / 3.0, coords[1] / 3.0)
        if bevel:
            mod = ob.modifiers.new('Aretes adoucies', 'BEVEL')
            mod.width = bevel
            mod.segments = 2
        return self.add(ob, name, mat, group)

    def mesh(self, name, verts, faces, mat, group, thick=0, uv=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        if uv:
            layer = me.uv_layers.new(name='UVMap')
            for p in me.polygons:
                for li in p.loop_indices:
                    layer.data[li].uv = uv[me.loops[li].vertex_index]
        if thick:
            mod = ob.modifiers.new('Epaisseur', 'SOLIDIFY')
            mod.thickness = thick
        return self.add(ob, name, mat, group)

    def rod(self, name, a, b, radius, mat, group='Ferronnerie', sides=8):
        a, b = Vector(a), Vector(b)
        d = b - a
        if d.length < .0001:
            return None
        verts = [(radius*math.cos(math.tau*i/sides), radius*math.sin(math.tau*i/sides), z)
                 for z in (-d.length/2,d.length/2) for i in range(sides)]
        faces = [tuple(range(sides-1,-1,-1)),tuple(range(sides,2*sides))]
        faces += [(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)]
        ob = self.mesh(name,verts,faces,mat,group)
        ob.location = (a+b)/2
        ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        return ob

    def beam(self, name, a, b, width, height, mat, group):
        a, b = Vector(a), Vector(b)
        d = b - a
        return self.box(name, (a + b) / 2, (d.length, width, height), mat, group, angle=math.atan2(d.y, d.x))

    def text(self, name, body, loc, size, mat, group='Enseignes', side=False, angle=0):
        bpy.ops.object.text_add(location=loc, rotation=(math.pi / 2, 0, math.pi / 2 if side else angle))
        ob = bpy.context.object
        ob.data.body = body
        ob.data.size = size
        ob.data.align_x = 'CENTER'
        ob.data.align_y = 'CENTER'
        ob.data.extrude = .012
        ob.data.bevel_depth = .002
        ob.data.bevel_resolution = 1
        bpy.ops.object.convert(target='MESH')
        return self.add(bpy.context.object, name, mat, group)

    def wall(self, axis, fixed, start, end, z0, z1, holes, mat, thickness=.26, group='Murs'):
        xs = sorted(set([start, end] + [v for h in holes for v in h[:2] if start < v < end]))
        zs = sorted(set([z0, z1] + [v for h in holes for v in h[2:] if z0 < v < z1]))
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(zs, zs[1:]):
                mid, z = (a + b) / 2, (c + d) / 2
                if any(h[0] < mid < h[1] and h[2] < z < h[3] for h in holes):
                    continue
                loc = (mid, fixed, z) if axis == 'X' else (fixed, mid, z)
                dims = (b - a, thickness, d - c) if axis == 'X' else (thickness, b - a, d - c)
                self.box('Mur autour des ouvertures', loc, dims, mat, group)

    def window(self, name, axis, fixed, a, b, z0, z1, frame, glass, outward=-1):
        center, z = (a + b) / 2, (z0 + z1) / 2
        inner = fixed - outward * .18
        def bx(label, along, level, w, h, depth, pos, mat, group):
            loc = (along, pos, level) if axis == 'X' else (pos, along, level)
            dims = (w, depth, h) if axis == 'X' else (depth, w, h)
            return self.box(name + label, loc, dims, mat, group)
        bx(' vitrage en retrait', center, z, b - a - .08, z1 - z0 - .08, .025, inner, glass, 'Vitrages')
        for edge in (a + .025, b - .025):
            bx(' dormant', edge, z, .05, z1 - z0, .09, inner + outward * .05, frame, 'Huisseries')
        for level in (z0 + .025, z1 - .025):
            bx(' traverse', center, level, b - a, .05, .09, inner + outward * .05, frame, 'Huisseries')
        count = max(1, round((b - a) / 1.1))
        for i in range(1, count):
            bx(' meneau', a + (b - a) * i / count, z, .04, z1 - z0 - .06, .065, inner + outward * .06, frame, 'Huisseries')

    def painted_uv(self, ob, axis, start, end, low, high):
        layer = ob.data.uv_layers.active.data
        for loop in ob.data.loops:
            v = ob.data.vertices[loop.vertex_index].co + ob.location
            along = v.x if axis == 'X' else v.y
            layer[loop.index].uv = ((along - start) / (end - start), (v.z - low) / (high - low))

    def railing(self, a, b, base, mat, group='Garde_corps', height=1, horizontal=3):
        a, b = Vector((*a, base)), Vector((*b, base))
        n = max(1, math.ceil((b - a).length / 1.8))
        for i in range(n + 1):
            p = a.lerp(b, i / n)
            self.rod('Poteau garde corps', p, p + Vector((0, 0, height)), .023, mat, group)
        for j in range(1, horizontal + 1):
            dz = Vector((0, 0, height * j / horizontal))
            self.rod('Lisse garde corps', a + dz, b + dz, .018, mat, group)

    def umbrella(self, x, y, z, radius, mat, metal, square=False, group='Parasols'):
        n = 4 if square else 8
        verts = [(x, y, z + 2.1)] + [(x + radius * math.cos(math.tau * i / n + math.pi / 4),
                  y + radius * math.sin(math.tau * i / n + math.pi / 4), z + 1.75) for i in range(n)]
        self.mesh('Toile de parasol', verts, [(0, i + 1, (i + 1) % n + 1) for i in range(n)], mat, group, .016)
        self.rod('Mat de parasol', (x, y, z), (x, y, z + 2.13), .025, metal, group)
        for p in verts[1:]:
            self.rod('Baleine de parasol', verts[0], p, .009, metal, group, 6)

    def export(self, dimensions, views, description):
        for group, obs in self.groups.items():
            for ob in obs:
                if ob.modifiers:
                    bpy.context.view_layer.objects.active = ob
                for mod in list(ob.modifiers):
                    bpy.ops.object.modifier_apply(modifier=mod.name)
            bpy.ops.object.select_all(action='DESELECT')
            for ob in obs:
                ob.select_set(True)
            bpy.context.view_layer.objects.active = obs[0]
            bpy.ops.object.join()
            obs[0].name = group
        meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        bpy.ops.object.select_all(action='SELECT')
        path = self.out / (self.key + '_3d_v2.glb')
        bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_apply=True, export_yup=True)
        if OUTPUT_ROOT == BASE:
            viewer = BASE / 'godot_test/models'
            viewer.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, viewer / path.name)
        info = dict(model=self.key, dimensions_metres=dimensions, views=views, description=description,
                    vertices=sum(len(o.data.vertices) for o in meshes),
                    triangles=sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons),
                    geometry_groups=[o.name for o in meshes], ray_checks=self.checks,
                    hidden_elevations='Reconstructed with simpler real openings; estimated from a single image.')
        (self.out / 'model_info.json').write_text(json.dumps(info, indent=2, ensure_ascii=False) + '\n')
        bpy.ops.wm.save_as_mainfile(filepath=str(self.out / (self.key + '_3d_v2.blend')))
        print('EXPORTED', self.key, info['triangles'], 'triangles', flush=True)
