"""Personnage marocain v3 (forme Hunyuan3D bras détachés + texture des 4 vues, v3/texture_views.py).
Repris de la v2 (reprise du travail de Codex, 2026-11-07) : le modèle PBR de l'utilisateur, allégé, avec un
squelette MESURÉ sur lui (Codex réutilisait le squelette de sa v1 sculptée : articulations mal placées, bras déchirés
en marche) et une peau rattachée automatiquement à ce squelette. Clips Idle, Walk, Run, Jump posés d'après le GIF de l'utilisateur (anim_v3.py).
    blender -b --python tools/morocco_character/rig_v3.py [-- --poses]   (--poses : rendus de contrôle en pose)
Sortie : assets/characters/morocco/morocco_v3.glb ; contrôles : tools/morocco_character/v3/."""
import bpy, bmesh, json, math, sys
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'tools/morocco_character/v3/texture.glb'
WORK = ROOT / 'tools/morocco_character/v3'; WORK.mkdir(parents=True, exist_ok=True)
OUT = ROOT / 'assets/characters/morocco/morocco_v3.glb'
POSES = '--poses' in sys.argv
H = 1.8

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
obj = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
for o in list(bpy.context.scene.objects):
    if o is not obj and o.type != 'MESH': bpy.data.objects.remove(o)
obj.name = 'Morocco'
obj.parent = None
bpy.context.view_layer.objects.active = obj; obj.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# --- mise à l'échelle (1,8 m), pieds à z 0, centré en x / y ---------------------------------------------------------
co = np.array([v.co[:] for v in obj.data.vertices])
lo, hi = co.min(0), co.max(0)
s = H / (hi[2] - lo[2])
off = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
for v, p in zip(obj.data.vertices, co): v.co = Vector((p - off) * s)

# --- repères mesurés sur le maillage -------------------------------------------------------------------------------
P = np.array([v.co[:] for v in obj.data.vertices])
front = -1 if P[:, 1].mean() <= 0 else -1      # (vue de face de Codex : caméra en -y)

def slice_(z, dz=0.012):
    return P[np.abs(P[:, 2] - z) < dz]

def torso_half(z):
    """Demi-largeur du tronc à la hauteur z : plus grand écart en |x| sépare tronc et bras."""
    S = slice_(z)
    ax = np.sort(np.abs(S[:, 0]))
    if len(ax) < 10: return None
    gaps = np.diff(ax); i = np.argmax(np.where((ax[:-1] > 0.08) & (ax[:-1] < 0.3), gaps, 0))
    return ax[i] if gaps[i] > 0.012 else None

def arm_point(z, side):
    S = slice_(z)
    t = torso_half(z)
    sel = S[(np.sign(S[:, 0]) == side) & (np.abs(S[:, 0]) > (t + 0.005 if t else 0.2))]
    if len(sel) < 4: return None
    return sel.mean(0)

def leg_point(z, side):
    S = slice_(z)
    t = torso_half(z)
    sel = S[(np.sign(S[:, 0]) == side) & (np.abs(S[:, 0]) < (t if t else 0.3))]   # (pas les mains qui pendent à côté)
    return sel.mean(0) if len(sel) >= 4 else None

marks = {}
for side, L in ((1, 'Left'), (-1, 'Right')):     # (modèle de face vers -y : +x = sa gauche)
    # jambes : hanche, genou, cheville, pointe du pied
    hip = leg_point(0.47 * H, side); knee = leg_point(0.275 * H, side); ankle = leg_point(0.055 * H, side)
    foot = P[(np.sign(P[:, 0]) == side) & (P[:, 2] < 0.05)]
    toe = foot[np.argmin(foot[:, 1])] if front < 0 else foot[np.argmax(foot[:, 1])]
    marks[L + 'UpLeg'] = Vector((side * min(abs(hip[0]), 0.10), hip[1], 0.50 * H)); marks[L + 'Leg'] = Vector(knee); marks[L + 'Foot'] = Vector(ankle)
    marks[L + 'ToeBase'] = Vector((toe[0] * .9 + ankle[0] * .1, toe[1] * .55 + ankle[1] * .45, 0.02))
    marks[L + 'ToeEnd'] = Vector((toe[0], toe[1], 0.02))
    # bras : point haut de l'épaule (début du bras) puis coude, poignet, bout de main, suivis le long du bras
    zs = np.linspace(0.80 * H, 0.38 * H, 43)
    line = [(z, arm_point(z, side)) for z in zs]
    line = [(z, p) for z, p in line if p is not None]
    zl = np.array([z for z, _ in line]); pts = np.array([p for _, p in line])
    top, bot = pts[0], pts[-1]
    arm_len = np.linalg.norm(top - bot)
    def along(f):   # point à la fraction f de la longueur du bras (épaule 0 .. bout des doigts 1)
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); t = f * d[-1]
        k = min(np.searchsorted(d, t), len(d) - 1); return pts[k]
    shoulder = Vector(top) + Vector((-side * 0.03, 0, 0.03))
    marks[L + 'Arm'] = shoulder
    marks[L + 'ForeArm'] = Vector(along(0.44)); marks[L + 'Hand'] = Vector(along(0.80)); marks[L + 'HandEnd'] = Vector(bot)
    marks[L + 'Shoulder'] = Vector((side * 0.035, shoulder.y, shoulder.z - 0.02))
neck_z = 0.835 * H
centre_y = float(np.median(slice_(0.6 * H)[:, 1]))
spine = {'Hips': 0.50, 'Spine': 0.585, 'Chest': 0.685, 'Neck': 0.835, 'Head': 0.88, 'HeadEnd': 1.0}
for k, f in spine.items(): marks[k] = Vector((0, centre_y, f * H))
json.dump({k: [round(c, 3) for c in v] for k, v in marks.items()}, open(WORK / 'reperes.json', 'w'), indent=1)

# --- bras séparés du tronc et des jambes : les mains de Hunyuan3D touchent presque les cuisses, des faces les relient
# (toile tendue de la main au genou en marche). Région « bras » = au-delà de la demi-largeur du tronc, sous l'aisselle ;
# les faces qui la relient au reste sont supprimées, puis les poids sont triés (bras -> os du bras seulement).
ZA0, ZA1 = 0.30 * H, 0.72 * H
th = {}
for z in np.arange(ZA0, ZA1 + 0.01, 0.01):
    t = torso_half(z); th[round(z, 2)] = t
zk = sorted(th); tv = np.array([th[k] if th[k] else np.nan for k in zk]); good = ~np.isnan(tv)
tv = np.interp(np.arange(len(zk)), np.arange(len(zk))[good], tv[good])
def is_arm(p):
    if not (ZA0 <= p[2] <= ZA1): return False
    return abs(p[0]) > np.interp(p[2], zk, tv) + 0.004
region = np.array([is_arm(p) for p in P])
bm = bmesh.new(); bm.from_mesh(obj.data); bm.verts.ensure_lookup_table()
cut = [f for f in bm.faces if len({bool(region[v.index]) for v in f.verts}) > 1 and min(v.co.z for v in f.verts) < 0.66 * H]
bmesh.ops.delete(bm, geom=cut, context='FACES'); bm.to_mesh(obj.data); bm.free()
P = np.array([v.co[:] for v in obj.data.vertices]); region = np.array([is_arm(p) for p in P])
# (seuls les morceaux reliés à l'épaule restent « bras » : les bords du jean au-delà de la main n'en sont pas)
nb = [[] for _ in P]
for e in obj.data.edges:
    a, b = e.vertices; nb[a].append(b); nb[b].append(a)
same = {}     # (sommets dédoublés aux coutures UV par l'import glTF : reliés par leur position)
for i, p in enumerate(P): same.setdefault(tuple(np.round(p, 5)), []).append(i)
for g in same.values():
    for i in g: nb[i].extend(j for j in g if j != i)
keep = np.zeros(len(P), bool)
for v in obj.data.vertices:
    if v.co.z > ZA1 - 0.02 and abs(v.co.x) > 0.17 and region[v.index]: keep[v.index] = True
stack = list(np.nonzero(keep)[0])
while stack:
    i = stack.pop()
    for j in nb[i]:
        if region[j] and not keep[j]: keep[j] = True; stack.append(j)
stray = region & ~keep
region = keep
bm = bmesh.new(); bm.from_mesh(obj.data); bm.verts.ensure_lookup_table()
cut2 = [f for f in bm.faces if len({bool(region[v.index]) for v in f.verts}) > 1 and min(v.co.z for v in f.verts) < 0.66 * H]
bmesh.ops.delete(bm, geom=cut2, context='FACES'); bm.to_mesh(obj.data); bm.free()
P = np.array([v.co[:] for v in obj.data.vertices])
print('morceaux hors bras', int(stray.sum()), 'faces recoupees', len(cut2))
print('faces bras/jambes coupees', len(cut), 'sommets bras', int(region.sum()))

# --- mains : le dedans (contre la cuisse) n'est vu par aucune vue de la fiche, la projection y a mis le jean ;
# les texels bleutés des faces de la main sont repeints couleur peau (médiane des texels non bleutés de la main) -----
img = next(n.image for mat in obj.data.materials for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
W_, H_ = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(H_, W_, 4)
uvl = obj.data.uv_layers.active.data
hand_mask = np.zeros((H_, W_), bool)
for f in obj.data.polygons:
    zs_ = [P[i][2] for i in f.vertices]
    if not all(region[i] for i in f.vertices): continue
    side_ = 'Left' if P[f.vertices[0]][0] > 0 else 'Right'
    if max(zs_) > marks[side_ + 'Hand'].z + 0.02: continue
    uv = np.array([uvl[li].uv[:] for li in f.loop_indices]) * [W_, H_]
    x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int) + 1
    gx, gy = np.meshgrid(np.arange(max(x0, 0), min(x1, W_)), np.arange(max(y0, 0), min(y1, H_)))
    if gx.size == 0: continue
    a, b, c = uv[0], uv[1], uv[2]
    d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    if abs(d) < 1e-9: continue
    l1 = ((b[1] - c[1]) * (gx + .5 - c[0]) + (c[0] - b[0]) * (gy + .5 - c[1])) / d
    l2 = ((c[1] - a[1]) * (gx + .5 - c[0]) + (a[0] - c[0]) * (gy + .5 - c[1])) / d
    ins = (l1 >= -.08) & (l2 >= -.08) & (1 - l1 - l2 >= -.08)
    hand_mask[gy[ins], gx[ins]] = True
rgb = px[..., :3]
blue = hand_mask & (rgb[..., 2] > rgb[..., 0] + 0.01)
skin = np.median(rgb[hand_mask & ~blue], axis=0) if (hand_mask & ~blue).any() else np.array([.55, .35, .25])
rgb[blue] = skin * (0.85 + 0.15 * rgb[blue].mean(-1, keepdims=True) / max(rgb[blue].mean(), 1e-3))
px[..., :3] = rgb; img.pixels[:] = px.ravel(); img.pack()
print('mains : texels repeints', int(blue.sum()), 'sur', int(hand_mask.sum()), 'peau', np.round(skin, 3))

# --- squelette (noms comme le squelette de Codex : src/retarget.js et skinnedCharacter.js les reconnaissent) ----------
arm = bpy.data.armatures.new('MoroccoRig'); rig = bpy.data.objects.new('MoroccoRig', arm)
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
EB = arm.edit_bones
def bone(name, head, tail, parent=None, connect=False):
    b = EB.new(name); b.head = head; b.tail = tail
    if parent: b.parent = EB[parent]; b.use_connect = connect
    return b
bone('Hips', marks['Hips'], marks['Spine'])
bone('Spine', marks['Spine'], marks['Chest'], 'Hips', True)
bone('Chest', marks['Chest'], marks['Neck'], 'Spine', True)
bone('Neck', marks['Neck'], marks['Head'], 'Chest', True)
bone('Head', marks['Head'], marks['HeadEnd'], 'Neck', True)
for L in ('Left', 'Right'):
    bone(L + 'Shoulder', marks[L + 'Shoulder'], marks[L + 'Arm'], 'Chest')
    bone(L + 'Arm', marks[L + 'Arm'], marks[L + 'ForeArm'], L + 'Shoulder', True)
    bone(L + 'ForeArm', marks[L + 'ForeArm'], marks[L + 'Hand'], L + 'Arm', True)
    bone(L + 'Hand', marks[L + 'Hand'], marks[L + 'HandEnd'], L + 'ForeArm', True)
    bone(L + 'UpLeg', marks[L + 'UpLeg'], marks[L + 'Leg'], 'Hips')
    bone(L + 'Leg', marks[L + 'Leg'], marks[L + 'Foot'], L + 'UpLeg', True)
    bone(L + 'Foot', marks[L + 'Foot'], marks[L + 'ToeBase'], L + 'Leg', True)
    bone(L + 'ToeBase', marks[L + 'ToeBase'], marks[L + 'ToeEnd'], L + 'Foot', True)
for b in EB:      # rouleau : axe z des os tourné vers l'avant (-y), plus stable pour le transfert d'animations
    b.align_roll(Vector((0, -1, 0)))
bpy.ops.object.mode_set(mode='OBJECT')

# --- peau : poids automatiques calculés sur une copie remaillée (voxels, étanche : la chaleur échoue sur le maillage
# brut de Hunyuan3D), puis transférés au modèle (surface la plus proche, interpolée) ------------------------------------
n0 = len(obj.data.polygons)
proxy = obj.copy(); proxy.data = obj.data.copy(); bpy.context.scene.collection.objects.link(proxy)
for mm in list(proxy.modifiers): proxy.modifiers.remove(mm)
rm = proxy.modifiers.new('remesh', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.012
bpy.ops.object.select_all(action='DESELECT'); proxy.select_set(True); bpy.context.view_layer.objects.active = proxy
bpy.ops.object.modifier_apply(modifier='remesh')
proxy.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
for g in proxy.vertex_groups:
    if g.name not in obj.vertex_groups: obj.vertex_groups.new(name=g.name)
dt = obj.modifiers.new('poids', 'DATA_TRANSFER'); dt.object = proxy; dt.use_vert_data = True
dt.data_types_verts = {'VGROUP_WEIGHTS'}; dt.vert_mapping = 'POLYINTERP_NEAREST'
dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active = obj
bpy.ops.object.modifier_apply(modifier='poids')
bpy.data.objects.remove(proxy)
ARMB = ('Shoulder', 'Arm', 'ForeArm', 'Hand')
gname = {g.index: g.name for g in obj.vertex_groups}
for v in obj.data.vertices:
    if not (ZA0 <= v.co.z <= 0.66 * H): continue
    side = 'Left' if v.co.x > 0 else 'Right'
    for g in list(v.groups):
        n = gname[g.group]; armb = any(n == side + b for b in ARMB) or any(n == o + b for o in ('Left', 'Right') for b in ARMB)
        if region[v.index] != armb or (armb and not n.startswith(side)): obj.vertex_groups[n].remove([v.index])
    if region[v.index] and not v.groups:     # (sécurité : os du bras le plus proche selon la hauteur)
        b = side + ('Hand' if v.co.z < marks[side + 'Hand'].z else 'ForeArm' if v.co.z < marks[side + 'ForeArm'].z else 'Arm')
        obj.vertex_groups[b].add([v.index], 1.0, 'REPLACE')
    if not region[v.index] and not v.groups:
        b = side + 'UpLeg' if v.co.z < 0.50 * H else 'Hips' if v.co.z < 0.585 * H else 'Spine'
        obj.vertex_groups[b].add([v.index], 1.0, 'REPLACE')
am = obj.modifiers.new('Armature', 'ARMATURE'); am.object = rig; obj.parent = rig
bpy.ops.object.vertex_group_limit_total(limit=4)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
unweighted = sum(1 for v in obj.data.vertices if not v.groups or sum(g.weight for g in v.groups) < .5)

sys.path.insert(0, str(Path(__file__).parent)); import anim_v3
clips = anim_v3.build(rig)
bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); rig.select_set(True)
OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_skins=True,
                          export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True, export_image_format='AUTO', export_yup=True)
info = {'source_faces': n0, 'triangles': len(obj.data.polygons), 'vertices': len(obj.data.vertices), 'bones': len(arm.bones), 'clips': [a.name for a in clips],
        'weak_weight_vertices': unweighted, 'bytes': OUT.stat().st_size}
(WORK / 'build-info.json').write_text(json.dumps(info, indent=1)); print('INFO', info)

if POSES:   # rendus de contrôle : repos, bras et jambes pliés (où la v2 de Codex se déchirait)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x, sc.render.resolution_y = 600, 900
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.35, .35, .38, 1)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3
    sun.rotation_euler = (math.radians(50), 0, math.radians(-30))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.1
    def shot(name, eye):
        cam.location = eye; cam.rotation_euler = (Vector((0, 0, .92)) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = str(WORK / f'{name}.png'); bpy.ops.render.render(write_still=True)
    PB = rig.pose.bones
    def pose(rot):
        for b in PB: b.rotation_mode = 'XYZ'; b.rotation_euler = (0, 0, 0)
        for n, (x, y, z) in rot.items(): PB[n].rotation_euler = (math.radians(x), math.radians(y), math.radians(z))
        bpy.context.view_layer.update()
    pose({}); shot('repos_face', (0, -5, 1)); shot('repos_34', (3, -4, 1.3))
    for tr in rig.animation_data.nla_tracks: tr.mute = True
    for clip_name, t in (('Walk', 0), ('Walk', .26), ('Run', 0), ('Run', .18), ('Jump', .25), ('Jump', .6667)):
        anim_v3.pose_at(rig, clip_name, t)
        shot(f'{clip_name.lower()}_{int(t * 100):02d}', (3, -4, 1.3))
