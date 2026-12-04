"""The corniche's one white wall (the user, 2026-11-03), from mur_plan_cut.json (plan_mur.py + mur_check.mjs):
white plaster, 2.6 m, a coping 5 cm out on both faces, closed ends; pieces of CHUNK m along the corniche
(assets/corniche_elargie/mur_k.glb, landmarks at the origin).

    blender -b --python tools/corniche_elargie/build_mur.py
"""
import json, os, sys
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from geometry import wall_miters, stitch_wall_seams
OUT = ROOT / 'assets/corniche_elargie'
LINES = json.loads((HERE / next(f for f in ('mur_plan_rouge.json', 'mur_plan_net.json', 'mur_plan_cut.json') if (HERE / f).exists())).read_text())['lines']   # (2026-11-08 : traits rouges de l'utilisateur, mur_rouge.py ; avant : nettoie_mur.py)
LINES, SEAMS = stitch_wall_seams(LINES, json.loads((HERE/'mur_plan_cut.json').read_text())['lines'])
print('sampling seams repaired:', json.dumps(SEAMS))
RP = json.loads((HERE / 'route_plan.json').read_text()); RPP = np.array(RP['p'])
H, T = 2.6, 0.17
CHUNK = 400
bpy.ops.wm.read_factory_settings(use_empty=True)
V = lambda p, y: Vector((float(p[0]), -float(p[1]), float(y)))


def lin(c): return tuple((v / 255) ** 2.2 for v in c)


def material(name, color, image=None, rough=.9):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(image))
        mx = m.node_tree.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = 1; mx.inputs['B'].default_value = (*color, 1)
        m.node_tree.links.new(t.outputs['Color'], mx.inputs['A']); m.node_tree.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    return m


WHITE = material('mur_corniche_white_plaster', lin((242, 240, 234)), ROOT / 'assets/textures/v2/plaster.jpg')
COP = material('mur_corniche_white_coping', lin((228, 226, 220)), ROOT / 'assets/textures/v2/plaster.jpg', rough=.85)


def quad(bm, uvl, vs, uvs, mi, out):
    f = bm.faces.new([bm.verts.new(v) for v in vs]); f.material_index = mi
    for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
    f.normal_update()
    if f.normal.dot(out) < 0: f.normal_flip()


chunks = {}
for line in LINES:
    P, N = wall_miters(line)
    if len(P) < 2: continue
    k = int(RP['u'][int(np.argmin(np.linalg.norm(RPP - P.mean(0), axis=1)))]) // CHUNK
    bm, uvl = chunks.setdefault(k, (lambda b: (b, b.loops.layers.uv.verify()))(bmesh.new()))
    Tn = np.gradient(P, axis=0); Tn /= np.maximum(np.linalg.norm(Tn, axis=1)[:, None], 1e-6)
    U = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for a in range(len(P) - 1):
        b = a + 1
        for sgn in (1, -1):
            pa, pb = P[a] + N[a] * T * sgn, P[b] + N[b] * T * sgn
            quad(bm, uvl, [V(pa, 0), V(pb, 0), V(pb, H), V(pa, H)], [(U[a] / 3, 0), (U[b] / 3, 0), (U[b] / 3, H / 3), (U[a] / 3, H / 3)], 0, V(N[a] * sgn, 0))
            ca, cb = P[a] + N[a] * (T + .05) * sgn, P[b] + N[b] * (T + .05) * sgn
            quad(bm, uvl, [V(ca, H - .02), V(cb, H - .02), V(cb, H + .12), V(ca, H + .12)], [(U[a], 0), (U[b], 0), (U[b], .1), (U[a], .1)], 1, V(N[a] * sgn, 0))
        A0, B0, A1, B1 = P[a] + N[a] * (T + .05), P[b] + N[b] * (T + .05), P[a] - N[a] * (T + .05), P[b] - N[b] * (T + .05)
        quad(bm, uvl, [V(A0, H + .12), V(B0, H + .12), V(B1, H + .12), V(A1, H + .12)], [(U[a], 0), (U[b], 0), (U[b], .4), (U[a], .4)], 1, Vector((0, 0, 1)))
    for q, t, sg in ((P[0], Tn[0], -1), (P[-1], Tn[-1], 1)):
        n = np.array([-t[1], t[0]])
        a_, b_ = q + n * T, q - n * T
        quad(bm, uvl, [V(a_,0),V(b_,0),V(b_,H),V(a_,H)], [(0,0),(.34,0),(.34,1),(0,1)], 0, V(t*sg,0))
        a_, b_ = q + n * (T+.05), q - n * (T+.05)
        quad(bm, uvl, [V(a_,H-.02),V(b_,H-.02),V(b_,H+.12),V(a_,H+.12)], [(0,0),(.44,0),(.44,.14),(0,.14)], 1, V(t*sg,0))
# (2026-11-08) la verdure des jardins par-dessus le mur, côté terrain (verdure_mur.py -> verdure.json), comme l'ancien mur
# Opéra -> Val d'Anfa : deux rangs de cartes de plantes (assets/models9/mur_soutenement) à 1,2 et 3 m derrière le mur
CARDS = {'plants_mid': (10.1, 4.5), 'plants_left': (10.6, 5.9)}
def card_mat(n):
    m = bpy.data.materials.new('mur_corniche_' + n); m.use_nodes = True; m.use_backface_culling = False; m.blend_method = 'CLIP'
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .85
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(ROOT / f'assets/models9/mur_soutenement/{n}.png'))
    m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    return m
CMATS = [card_mat(n) for n in CARDS]
VERD = HERE / 'verdure.json'
n_cards = 0
for run in (json.loads(VERD.read_text())['runs'] if VERD.exists() else []):
    S = np.array(run['pts']); NL = np.array(run['lot']); L = len(S) - 1
    k = int(RP['u'][int(np.argmin(np.linalg.norm(RPP - S.mean(0), axis=1)))]) // CHUNK
    bm, uvl = chunks.setdefault(k, (lambda b: (b, b.loops.layers.uv.verify()))(bmesh.new()))
    for layer, (dv, sc) in enumerate(((1.2, .7), (3.0, .9))):
        u = 0.3 + layer * 2.1
        while u < L - 1.0:
            name = list(CARDS)[(int(u) + layer) % 2]; w, hh = CARDS[name]
            ua, ub = u, min(L - .3, u + w); qa, qb = int(round(ua)), int(round(ub))
            if qb <= qa: break
            pa, pb = S[qa] + NL[qa] * dv, S[qb] + NL[qb] * dv
            z0 = H - .8
            f = bm.faces.new([bm.verts.new(V(pa, z0)), bm.verts.new(V(pb, z0)), bm.verts.new(V(pb, z0 + hh * sc)), bm.verts.new(V(pa, z0 + hh * sc))])
            f.material_index = 2 + list(CARDS).index(name)
            for l, uv in zip(f.loops, [(0, 0), ((ub - ua) / w, 0), ((ub - ua) / w, 1), (0, 1)]): l[uvl].uv = uv
            n_cards += 1; u += w * .85
print('verdure : %d cartes' % n_cards)
for k, (bm, uvl) in chunks.items():
    me = bpy.data.meshes.new(f'mur_corniche_{k}'); bm.to_mesh(me); bm.free()
    me.materials.append(WHITE); me.materials.append(COP)
    for cm in CMATS: me.materials.append(cm)
    o = bpy.data.objects.new(f'mur_corniche_{k}', me); bpy.context.scene.collection.objects.link(o)
    for x in bpy.context.scene.objects: x.select_set(x is o)
    path = OUT / f'mur_{k}.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_image_format='AUTO')
    print('written', path, os.path.getsize(path) // 1024, 'ko')
    bpy.data.objects.remove(o)
print('chunks', sorted(chunks))
