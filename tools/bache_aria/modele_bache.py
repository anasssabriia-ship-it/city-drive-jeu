# Vraie bâche du café Aria (2026-12-02), construite dans Blender aux cotes relevées (bache.json) -> assets/bache_aria/bache_aria.glb
#   "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" -b --python tools/bache_aria/modele_bache.py
# Repère = repère du relevé (m : x, y du glb du café x33,687 ; z = h au-dessus du sol de la terrasse). Posé en jeu par
# ACasaTerrasse en une instance (Donnees/terrasse_aria.json, groupe SM_bache_aria : origine du relevé, lacet du café).
# Pièces : coffre alu le long de la façade, toile tendue en pente (légère flèche entre les bras, coutures tous les 1,2 m),
# bras articulés, barre de charge avant, lambrequin festonné, stores baissés aux mêmes endroits que le scan (bas lesté),
# 4 poteaux laqués avec platines, manivelle accrochée au boîtier.
import bpy, bmesh, json, math, os
import numpy as np
R = json.load(open(r'C:\dev\game\tools\bache_aria\bache.json', encoding='utf-8'))
OUT = r'C:\dev\game\assets\bache_aria'; TEX = os.path.join(OUT, 'textures'); os.makedirs(TEX, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
def srgb(c): return tuple(((v/255+0.055)/1.055)**2.4 if v/255 > 0.04045 else v/255/12.92 for v in c)
# ---------------------------------------------------------------- textures : toile (trame + coutures), relief
N = 1024
y, x = np.mgrid[0:N, 0:N].astype(np.float32)
rng = np.random.default_rng(3)
def bruit(n, echelles, graine):
    r = np.random.default_rng(graine); out = np.zeros((n, n), np.float32)
    for k, e in enumerate(echelles):
        g = r.random((e+1, e+1)).astype(np.float32); g[-1] = g[0]; g[:, -1] = g[:, 0]
        t = np.linspace(0, e, n, endpoint=False); i = t.astype(int); f = t-i; f = f*f*(3-2*f)
        a = g[i][:, i]*(1-f)[None, :] + g[i][:, i+1]*f[None, :]; b_ = g[i+1][:, i]*(1-f)[None, :] + g[i+1][:, i+1]*f[None, :]
        out += (a*(1-f)[:, None] + b_*f[:, None])/(2**k)
    return out/out.max()
# 1 tuile = 1,2 m x 1,2 m de toile : trame fine (fils), une couture verticale (lé de 1,2 m) au bord de la tuile
trame = 0.5+0.25*np.sin(x*math.pi/1.5)*np.sin(y*math.pi/1.5)
couture = np.exp(-((np.minimum(x, N-x))/3.5)**2)
grain = bruit(N, (8, 32, 128), 4)
haut = trame*0.4 + grain*0.3 - couture*0.8
col = (0.94 + 0.05*grain - 0.10*couture - 0.03*(trame-0.5))       # facteur clair : jamais de texels sombres
def png(nom, arr):
    h, w = arr.shape[:2]; img = bpy.data.images.new(nom, w, h, alpha=False)
    a = np.ones((h, w, 4), np.float32); a[..., :3] = arr if arr.ndim == 3 else arr[..., None]
    img.pixels.foreach_set(a[::-1].ravel()); img.filepath_raw = os.path.join(TEX, nom + '.png'); img.file_format = 'PNG'; img.save(); return img
gy, gx = np.gradient(haut)
nrm = np.dstack([-gx*6, gy*6, np.ones_like(haut)]); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
img_c = png('toile_bache', np.clip(col, 0, 1)); img_n = png('toile_bache_n', nrm*0.5+0.5)
# ---------------------------------------------------------------- matériaux
def mat(nom, c, rug, metal=0.0, img=None, nimg=None):
    m = bpy.data.materials.new(nom); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = metal
    if img:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
        nt.links.new(t.outputs['Color'], mx.inputs['A']); mx.inputs['B'].default_value = (*c, 1); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    if nimg:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = nimg; nimg.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    m.use_backface_culling = False
    return m
TOILE = mat('bache_toile', srgb(R['couleur_toile_srgb']), 0.9, 0, img_c, img_n)
LAQUE = mat('bache_laque', srgb(R['couleur_poteaux_srgb']), 0.45, 0.1)
ALU = mat('bache_alu', srgb((150, 152, 156)), 0.35, 0.8)
SOMBRE = mat('bache_quincaillerie', srgb((60, 62, 66)), 0.5, 0.6)
# ---------------------------------------------------------------- outils
objs = []
def objet(nom, bm, m_):
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o)
    me.materials.append(m_); objs.append(o); return o
def tube(points, r, m_, nom='tube', res=10, fermer=False):
    cu = bpy.data.curves.new(nom, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 2; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(points)-1)
    for p, q in zip(sp.points, points): p.co = (*q, 1)
    sp.use_cyclic_u = fermer
    o = bpy.data.objects.new(nom, cu); bpy.context.collection.objects.link(o); o.data.materials.append(m_)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target='MESH'); o.select_set(False)
    objs.append(o); return o
def boite_le_long(a, b_, z0, z1, ep, recul, m_, nom):
    """Profil rectangulaire le long de a->b (2D), de z0 à z1, épaisseur ep, décalé de recul vers la façade."""
    a = np.array(a); b_ = np.array(b_); t = (b_-a)/np.linalg.norm(b_-a); n = np.array([t[1], -t[0]])   # n vers la rue
    bm = bmesh.new(); vs = []
    for p in (a, b_):
        for dn in (-recul-ep, -recul):
            for z in (z0, z1): vs.append(bm.verts.new((*(p+dn*n), z)))
    f = lambda *i: bm.faces.new([vs[k] for k in i])
    f(0, 1, 3, 2); f(4, 6, 7, 5); f(0, 4, 5, 1); f(2, 3, 7, 6); f(0, 2, 6, 4); f(1, 5, 7, 3)
    return objet(nom, bm, m_)
F = np.array(R['bord_avant']); B = np.array(R['ligne_facade'])
HF, HB = R['h_avant'], R['h_facade']
# ---------------------------------------------------------------- toile : bandes entre B et F, flèche entre les bras
PAS_BRAS = 2.4
bm = bmesh.new(); uvl = bm.loops.layers.uv.new()
for k in range(len(F)-1):
    Lk = np.linalg.norm(F[k+1]-F[k]); nl = max(8, int(Lk/0.2)); nd = 8
    nbras = max(1, round(Lk/PAS_BRAS))
    grille = []
    for i in range(nl+1):
        s = i/nl; pf = F[k]+(F[k+1]-F[k])*s; pb = B[k]+(B[k+1]-B[k])*s
        row = []
        for jj in range(nd+1):
            d = jj/nd; p = pb+(pf-pb)*d; z = HB+(HF-HB)*d
            fleche = 0.045*abs(math.sin(math.pi*s*nbras))*math.sin(math.pi*min(d*1.15, 1.0))     # creux entre les bras
            pli = 0.006*math.sin(s*Lk*2*math.pi/0.6)*d                                           # ondulation légère
            row.append(bm.verts.new((p[0], p[1], z - fleche + pli)))
        grille.append(row)
    for i in range(nl):
        for jj in range(nd):
            f = bm.faces.new((grille[i][jj], grille[i+1][jj], grille[i+1][jj+1], grille[i][jj+1]))
            for l, (ii, dd) in zip(f.loops, ((i, jj), (i+1, jj), (i+1, jj+1), (i, jj+1))):
                l[uvl].uv = (ii/nl*Lk/1.2, dd/nd*2.2/1.2)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
toile = objet('toile', bm, TOILE)
for p in toile.data.polygons: p.use_smooth = True
# ---------------------------------------------------------------- coffre alu le long de la façade + barre de charge avant + bras
for k in range(len(B)-1):
    boite_le_long(B[k], B[k+1], HB-0.06, HB+0.20, 0.22, -0.02, ALU, 'coffre')
tube([(*p, HF-0.03) for p in F], 0.045, ALU, 'barre_avant')
for k in range(len(F)-1):
    Lk = np.linalg.norm(F[k+1]-F[k]); nbras = max(1, round(Lk/PAS_BRAS))
    for i in range(nbras+1):
        s = i/nbras; pf = F[k]+(F[k+1]-F[k])*s; pb = B[k]+(B[k+1]-B[k])*s
        coude = pb+(pf-pb)*0.5
        tube([(*pb, HB-0.12), (*coude, (HB+HF)/2-0.16), (*pf, HF-0.07)], 0.022, ALU, 'bras')
# ---------------------------------------------------------------- lambrequin festonné et stores baissés
def bande_verticale(a, b_, z_haut, z_bas, recul, festons, nom, t0=0.0, t1=None):
    a = np.array(a); b_ = np.array(b_); L_ = np.linalg.norm(b_-a); t = (b_-a)/L_; n = np.array([t[1], -t[0]])
    t1 = L_ if t1 is None else t1
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new()
    ns = max(4, int((t1-t0)/0.05)); haut, bas = [], []
    for i in range(ns+1):
        s = t0+(t1-t0)*i/ns; p = a+t*s+n*recul
        zb = z_bas
        if festons: zb = z_bas + 0.07*(1-abs(math.sin(math.pi*s/0.5)))   # festons arrondis de 50 cm
        haut.append(bm.verts.new((*p, z_haut))); bas.append(bm.verts.new((*p, zb)))
    for i in range(ns):
        f = bm.faces.new((haut[i], haut[i+1], bas[i+1], bas[i]))
        for l, (ii, zz) in zip(f.loops, ((i, z_haut), (i+1, z_haut), (i+1, bas[i+1].co.z), (i, bas[i].co.z))):
            l[uvl].uv = ((t0+(t1-t0)*ii/ns)/1.2, (z_haut-zz)/1.2)
    o = objet(nom, bm, TOILE)
    return o, [(*(a+t*t0+n*recul), z_bas), (*(a+t*t1+n*recul), z_bas)]
for k, seg in enumerate(R['segments']):
    bande_verticale(F[k], F[k+1], HF-0.02, seg['lambrequin'], 0.0, True, 'lambrequin')
    for t0, t1, zb in seg['stores']:
        L_ = np.linalg.norm(F[k+1]-F[k]); t1 = min(t1, L_-0.05); t0 = max(t0, 0.05)
        _, bas = bande_verticale(F[k], F[k+1], HF-0.10, zb, -0.12, False, 'store', t0, t1)
        tube(bas, 0.022, ALU, 'lest_store')                       # barre de lestage en bas du store
        a = np.array(F[k]); t = (np.array(F[k+1])-a)/L_; n = np.array([t[1], -t[0]])
        for s in (t0+0.02, t1-0.02):                              # coulisses latérales (câbles tendus)
            p = a+t*s+n*(-0.12); tube([(*p, HF-0.1), (*p, zb)], 0.004, SOMBRE, 'cable')
# ---------------------------------------------------------------- poteaux, platines, chapeaux
for px, py in R['poteaux']:
    tube([(px, py, 0.012), (px, py, HF-0.02)], R['poteau_rayon'], LAQUE, 'poteau')
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = (px + v.co.x*0.22, py + v.co.y*0.22, (v.co.z+0.5)*0.012)
    objet('platine', bm, LAQUE)
    tube([(px, py, HF-0.06), (px, py, HF+0.03)], R['poteau_rayon']*1.25, LAQUE, 'chapeau')
# ---------------------------------------------------------------- manivelle
mh, mb = np.array(R['manivelle']['haut']), np.array(R['manivelle']['bas'])
tube([tuple(mh), tuple(mb)], 0.011, SOMBRE, 'manivelle')
d = (mh-mb); d[2] = 0; d = d/np.linalg.norm(d) if np.linalg.norm(d) > 1e-6 else np.array([1.0, 0, 0])
tube([tuple(mb), tuple(mb+np.array([0, 0, -0.02])+np.r_[d[:2]*0.12, 0]), tuple(mb+np.r_[d[:2]*0.12, -0.12])], 0.011, SOMBRE, 'manivelle_poignee')
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
for v in bm.verts: v.co = (mh[0]+v.co.x*0.12, mh[1]+v.co.y*0.12, mh[2]+0.1+v.co.z*0.14)
objet('boitier_treuil', bm, SOMBRE)
# ---------------------------------------------------------------- export
bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join()
o = bpy.context.active_object; o.name = 'bache_aria'
bpy.context.scene.cursor.location = (0, 0, 0); bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'bache_aria.glb'), export_format='GLB', use_selection=True, export_apply=True, export_yup=True)
o.data.calc_loop_triangles(); print('EXPORT bache_aria.glb', len(o.data.loop_triangles), 'triangles, matériaux', [m.name for m in o.data.materials])
