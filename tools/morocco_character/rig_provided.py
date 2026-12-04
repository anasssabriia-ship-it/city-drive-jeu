"""Personnage marocain v2 (reprise du travail de Codex, 2026-11-07) : le modèle PBR de l'utilisateur, allégé, avec un
squelette MESURÉ sur lui (Codex réutilisait le squelette de sa v1 sculptée : articulations mal placées, bras déchirés
en marche) et une peau rattachée automatiquement à ce squelette. Pas d'animation dans le fichier : le jeu y transfère la
marche et la course de walkrun_and_idle.glb (src/retarget.js), comme pour le personnage cyberpunk.
    blender -b --python tools/morocco_character/rig_provided.py [-- --poses]   (--poses : rendus de contrôle en pose)
Sortie : assets/characters/morocco/morocco_v2.glb ; contrôles : tools/morocco_character/v2/."""
import bpy, bmesh, json, math, sys
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path('/home/videtics/Téléchargements/a13a6e42-8d72-4490-927b-143363169ca7 (1)/base_basic_pbr.glb')
WORK = ROOT / 'tools/morocco_character/v2'; WORK.mkdir(parents=True, exist_ok=True)
OUT = ROOT / 'assets/characters/morocco/morocco_v2.glb'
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

# --- allègement (comme Codex : soudure puis décimation à ~24 000 triangles), textures 1024 -------------------------
bm = bmesh.new(); bm.from_mesh(obj.data)
bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1.5e-5); bm.to_mesh(obj.data); bm.free()
n0 = len(obj.data.polygons)
dec = obj.modifiers.new('decimer', 'DECIMATE'); dec.ratio = min(1, 24000 / max(1, n0)); dec.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier=dec.name)
for p in obj.data.polygons: p.use_smooth = True
for img in bpy.data.images:
    if img.size[0] > 1024: img.scale(1024, 1024)
    img.pack()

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

# --- avant-bras et mains séparés du jean et du maillot (dans le modèle, ils sont soudés aux hanches) -----------------
# Un sommet est du bras s'il est à moins de 6,5 cm du segment coude -> bout de la main, nettement plus près de lui que
# de la cuisse ou de l'axe du tronc, et n'a pas la couleur du jean (texture). Les faces qui relient le bras au reste,
# du coude à la main, sont coupées ; les poids du bras et du jean voisin sont imposés après la peau automatique.
def seg_dist(P_, a, b):
    a = np.array(a); b = np.array(b); ab = b - a
    t = np.clip(((P_ - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P_ - (a + t[:, None] * ab), axis=1)
mat = obj.data.materials[0]
diffuse = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name == 'sRGB')
W_, H_ = diffuse.size
pix = np.array(diffuse.pixels[:], dtype=np.float32).reshape(H_, W_, 4)[..., :3]
uvl = obj.data.uv_layers.active.data
vuv = np.zeros((len(obj.data.vertices), 2)); cnt = np.zeros(len(obj.data.vertices))
for poly in obj.data.polygons:
    for li, vi in zip(poly.loop_indices, poly.vertices): vuv[vi] += uvl[li].uv; cnt[vi] += 1
vuv /= np.maximum(cnt, 1)[:, None]
col = pix[np.clip((vuv[:, 1] * (H_ - 1)).astype(int), 0, H_ - 1), np.clip((vuv[:, 0] * (W_ - 1)).astype(int), 0, W_ - 1)]
denim = col[:, 2] > col[:, 0] + 0.02
skin = (col[:, 0] > col[:, 2] + 0.06) & (col[:, 1] > 0.45 * col[:, 0])   # (maillot rouge : vert faible)
Pv = np.array([v.co[:] for v in obj.data.vertices])
zone = (Pv[:, 2] > 0.33 * H) & (Pv[:, 2] < 0.64 * H)
hand_v = np.zeros(len(Pv), bool)
for L, sd in (('Left', 1), ('Right', -1)):
    # distance à chaque os rapportée à l'épaisseur du membre (bras ~4,5 cm, cuisse ~10 cm, tronc ~16 cm) : une poche de jean
    # contre la main est loin de l'axe de la cuisse mais près de sa surface ; couleur jean : jamais du bras
    da = seg_dist(Pv, marks[L + 'ForeArm'], marks[L + 'HandEnd']) / 0.045
    dl = seg_dist(Pv, marks[L + 'UpLeg'], marks[L + 'Leg']) / 0.10
    dt = seg_dist(Pv, marks['Hips'], marks['Chest']) / 0.16
    hand_v |= zone & (np.sign(Pv[:, 0]) == sd) & (da < np.minimum(dl, dt)) & ~denim
    hand_v |= zone & (np.sign(Pv[:, 0]) == sd) & skin & (da < 2.5)   # (à cette hauteur le corps n'a pas de peau visible)
bm = bmesh.new(); bm.from_mesh(obj.data); bm.verts.ensure_lookup_table()
bridges = [f for f in bm.faces if any(hand_v[v.index] for v in f.verts) and not all(hand_v[v.index] for v in f.verts)
           and all(zone[v.index] for v in f.verts)]
bmesh.ops.delete(bm, geom=bridges, context='FACES_ONLY'); bm.to_mesh(obj.data); bm.free()
jean_v = zone & ~hand_v      # (dans la zone, tout ce qui n'est pas du bras perd les os du bras)

# --- peau : poids automatiques (chaleur), 4 os au plus par sommet -----------------------------------------------------
bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
bpy.context.view_layer.objects.active = obj
VG = obj.vertex_groups
for vi in np.nonzero(hand_v)[0]:                     # avant-bras / mains : les os du bras seulement
    v = obj.data.vertices[int(vi)]; L = 'Left' if v.co.x > 0 else 'Right'
    if v.co.z < marks[L + 'Hand'].z + 0.05:          # autour de la main : main / avant-bras imposés (fondu au poignet)
        for g in list(v.groups): VG[g.group].remove([v.index])
        t = min(1, max(0, (v.co.z - marks[L + 'Hand'].z + 0.03) / 0.08))
        VG[L + 'Hand'].add([v.index], max(1 - t, 1e-3), 'REPLACE'); VG[L + 'ForeArm'].add([v.index], max(t, 1e-3), 'REPLACE')
    else:                                            # plus haut : poids automatiques gardés, sans les os du corps
        keep = [g for g in v.groups if any(k in VG[g.group].name for k in (L + 'Arm', L + 'ForeArm', L + 'Hand', L + 'Shoulder'))]
        if not keep: VG[L + 'ForeArm'].add([v.index], 1.0, 'REPLACE'); continue
        for g in list(v.groups):
            if g not in keep: VG[g.group].remove([v.index])
for vi in np.nonzero(jean_v)[0]:                     # jean près des mains : jamais un os du bras
    v = obj.data.vertices[int(vi)]
    for g in list(v.groups):
        if any(k in VG[g.group].name for k in ('Arm', 'Hand', 'Shoulder')): VG[g.group].remove([v.index])
    if not v.groups:
        L = 'Left' if v.co.x > 0 else 'Right'; VG[L + 'UpLeg'].add([v.index], 1.0, 'REPLACE')
bpy.ops.object.vertex_group_limit_total(limit=4)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
unweighted = sum(1 for v in obj.data.vertices if not v.groups or sum(g.weight for g in v.groups) < .5)

# --- « main fantôme » sur le jean : le modèle a été texturé par projection de face, le jean caché sous chaque main a
# reçu les couleurs de la main (et de la montre). Ces zones de la texture, sous les faces de jean proches de la main,
# sont repeintes en jean (cv2.inpaint) ; la carte de relief y est remise à plat.
def fill_tri(mask, tri):
    (x0, y0), (x1, y1), (x2, y2) = tri
    xs = np.arange(int(max(0, min(x0, x1, x2))), int(min(mask.shape[1] - 1, max(x0, x1, x2))) + 1)
    ys = np.arange(int(max(0, min(y0, y1, y2))), int(min(mask.shape[0] - 1, max(y0, y1, y2))) + 1)
    if not len(xs) or not len(ys): return
    X, Y = np.meshgrid(xs + .5, ys + .5)
    d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(d) < 1e-9: return
    a = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / d; b_ = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / d
    inside = (a >= -0.02) & (b_ >= -0.02) & (1 - a - b_ >= -0.02)
    mask[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1] |= inside
def dilate(m, r=2):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1): out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out
def inpaint(rgb, hole, iters=400):
    """Remplit les pixels de « hole » par diffusion depuis les voisins valides (repeint en douceur avec le jean autour)."""
    img = rgb.copy(); known = ~hole; img[hole] = 0
    for _ in range(iters):
        acc = np.zeros_like(img); n = np.zeros(hole.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            k = np.roll(np.roll(known, dy, 0), dx, 1); acc += np.roll(np.roll(img, dy, 0), dx, 1) * k[..., None]; n += k
        upd = hole & ~known & (n > 0)
        img[upd] = acc[upd] / n[upd][:, None]; known = known | upd
        if not (hole & ~known).any(): break
    return img
Pv = np.array([v.co[:] for v in obj.data.vertices])
near_hand = np.zeros(len(Pv), bool)
for L in ('Left', 'Right'):
    near_hand |= seg_dist(Pv, marks[L + 'Hand'] - (marks[L + 'HandEnd'] - marks[L + 'Hand']) * 0.3, marks[L + 'HandEnd']) < 0.10
zone_px = np.zeros((H_, W_), bool)
for poly in obj.data.polygons:
    vs = list(poly.vertices)
    if all(jean_v[v] for v in vs) and any(near_hand[v] for v in vs):
        fill_tri(zone_px, [(uvl[li].uv[0] * W_, uvl[li].uv[1] * H_) for li in poly.loop_indices])   # (pixels Blender : y vers le haut)
rgb = pix.copy()
wrong = zone_px & ~(rgb[..., 2] > rgb[..., 0] + 0.02)          # dans la zone, ce qui n'est pas bleu jean
wrong = dilate(wrong, 2) & dilate(zone_px, 3)
fixed = inpaint(rgb, wrong)
diffuse.pixels[:] = np.concatenate([fixed, np.ones((H_, W_, 1), np.float32)], axis=2).ravel(); diffuse.update(); diffuse.pack()
for n in mat.node_tree.nodes:                       # carte de relief : à plat dans la même zone
    if n.type == 'TEX_IMAGE' and n.image and n.image is not diffuse and 'ormal' in n.image.name:
        nw, nh = n.image.size; npx = np.array(n.image.pixels[:], np.float32).reshape(nh, nw, 4)
        m2 = wrong if (nw, nh) == (W_, H_) else wrong[(np.arange(nh) * H_ // nh)][:, (np.arange(nw) * W_ // nw)]
        npx[m2, 0] = 0.5; npx[m2, 1] = 0.5; npx[m2, 2] = 1.0
        n.image.pixels[:] = npx.ravel(); n.image.update(); n.image.pack()
print('RETOUCHE', int(wrong.sum()), 'pixels repeints')

bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); rig.select_set(True)
OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_skins=True,
                          export_animations=False, export_image_format='AUTO', export_yup=True)
info = {'source_faces': n0, 'triangles': len(obj.data.polygons), 'vertices': len(obj.data.vertices), 'bones': len(arm.bones),
        'bridge_faces_cut': len(bridges), 'weak_weight_vertices': unweighted, 'bytes': OUT.stat().st_size}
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
    pose({'LeftArm': (50, 0, 0), 'LeftForeArm': (70, 0, 0), 'RightArm': (-40, 0, 0), 'RightForeArm': (60, 0, 0),
          'LeftUpLeg': (-35, 0, 0), 'LeftLeg': (50, 0, 0), 'RightUpLeg': (25, 0, 0), 'RightLeg': (20, 0, 0)})
    shot('marche_34', (3, -4, 1.3)); shot('marche_profil', (5, 0, 1))
