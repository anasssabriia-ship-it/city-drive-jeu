"""Le mur blanc à gradins, un peu vieux (2026-11-14, référence reference_mur.png : mur blanc simple, derrière une masse
verte), le long du tracé rouge de l'utilisateur (plan.json) : soubassement grisé, enduit à la chaux vieilli (texture du
mur de l'hôtel), chaperon débordant, hauteur qui change par marches d'une travée à l'autre (2,2 à 2,9 m).
La forêt derrière n'est pas dans ce glb : instances d'Unreal (instances_bin.py -> mur_foret.modifier).
    blender -b --python tools/mur_foret/build.py  ->  assets/mur_foret/mur_blanc.glb (coordonnées du monde)"""
import bpy, bmesh, json
from pathlib import Path
from mathutils import Vector
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
OUT = ROOT / 'assets/mur_foret'; OUT.mkdir(exist_ok=True)
TX = ROOT / 'assets/hotel_cloture/tex'
PL = json.loads((HERE / 'plan.json').read_text())
E = .30                       # épaisseur
G = lambda x, z, h: Vector((float(x), -float(z), float(h)))
bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, color, rough=.9, tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[c / 255 for c in color], 1); b.inputs['Roughness'].default_value = rough
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(tex)); t.image.pack()
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m
M = {'enduit': mat('mb_enduit_chaux_vieilli', (240, 236, 226), tex=TX / 'enduit_vieilli.jpg'),
     'chaperon': mat('mb_chaperon', (232, 228, 218), .85), 'socle': mat('mb_soubassement', (178, 172, 160), .95)}
B = {k: bmesh.new() for k in M}

def quad(k, pts, uvs, out):
    b = B[k]; f = b.faces.new([b.verts.new(p) for p in pts]); lay = b.loops.layers.uv.verify()
    for l, uv in zip(f.loops, uvs): l[lay].uv = uv
    f.normal_update()
    if f.normal.dot(out) < 0: f.normal_flip()

def boite(k, a, b, w, h0, h1, s0, bouts=True):
    """Prisme de a à b (jeu x, z), demi-épaisseur w, de h0 à h1 ; s0 : abscisse curviligne (UV en mètres)."""
    a, b = np.array(a), np.array(b); t = (b - a) / np.linalg.norm(b - a); n = np.array([-t[1], t[0]]); L = float(np.linalg.norm(b - a))
    P = lambda p, h: G(*p, h); N3 = lambda v: Vector((v[0], -v[1], 0))
    for sg in (1, -1):
        p0, p1 = a + n * w * sg, b + n * w * sg
        quad(k, [P(p0, h0), P(p1, h0), P(p1, h1), P(p0, h1)], [(s0 / 2.5, h0 / 2.5), ((s0 + L) / 2.5, h0 / 2.5), ((s0 + L) / 2.5, h1 / 2.5), (s0 / 2.5, h1 / 2.5)], N3(n * sg))
    quad(k, [P(a + n * w, h1), P(b + n * w, h1), P(b - n * w, h1), P(a - n * w, h1)], [(0, 0), (L / 2.5, 0), (L / 2.5, .1), (0, .1)], Vector((0, 0, 1)))
    if bouts:
        for p, sg in ((a, -1), (b, 1)):
            quad(k, [P(p + n * w, h0), P(p - n * w, h0), P(p - n * w, h1), P(p + n * w, h1)], [(0, h0 / 2.5), (w * .8, h0 / 2.5), (w * .8, h1 / 2.5), (0, h1 / 2.5)], N3(t * sg))

ligne = np.array(PL['mur']); cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(ligne, axis=0).T))])
def point(s):
    i = min(max(int(np.searchsorted(cum, s)) - 1, 0), len(ligne) - 2); f = (s - cum[i]) / (cum[i + 1] - cum[i])
    return ligne[i] + (ligne[i + 1] - ligne[i]) * f
for s0, s1, h in PL['travees']:
    coupes = [s0] + [c for c in cum if s0 < c < s1] + [s1]
    for u0, u1 in zip(coupes[:-1], coupes[1:]):
        a, b = point(u0), point(u1)
        if np.linalg.norm(b - a) < .05: continue
        boite('socle', a, b, E / 2 + .03, -.2, .35, u0)
        boite('enduit', a, b, E / 2, .35, h, u0)
        boite('chaperon', a, b, E / 2 + .045, h, h + .07, u0)
for k, b in B.items():
    bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=.002); bmesh.ops.triangulate(b, faces=b.faces[:])
    me = bpy.data.meshes.new('mur_blanc_' + k); b.normal_update(); b.to_mesh(me); me.materials.append(M[k])
    bpy.context.collection.objects.link(bpy.data.objects.new('mur_blanc_' + k, me))
for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT / 'mur_blanc.glb'), export_format='GLB', use_selection=True)
print('écrit mur_blanc.glb', (OUT / 'mur_blanc.glb').stat().st_size // 1024, 'ko')
