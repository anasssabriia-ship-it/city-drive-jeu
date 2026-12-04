# Mobilier de la terrasse du café Aria (2026-12-01), modélisé dans Blender -> assets/terrasse_aria/*.glb
#   "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" -b --python tools/terrasse_aria/modeles.py
# Échelle réelle (m), origine au sol ; la chaise regarde +X (Blender +X = Unreal +X ; Blender +Y = Unreal -Y).
# - chaise bistrot de café casablancais : cadre en tube d'alu laqué, assise et dossier cintré en rotin plastique tressé
#   (texture de tressage générée, teinte par variante : noir, rouge, jaune, blanc, bleu = couleurs relevées sur le modèle)
# - tables bistrot : plateau marbre clair cerclé d'alu, pied fonte (ronde Ø70, rectangulaire 120x70 à deux pieds)
# - parasols : ouvert Ø2,7 m (toile crème ou brune, lambrequin festonné), fermé (toile roulée) ; pied lesté
# - déco de table : théière marocaine, verres à thé, tasses à café et soucoupes, porte-menu, distributeur de serviettes,
#   cendrier, sucrier ; regroupées en « services » posés au centre des tables (deco_*.glb)
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix
OUT = r'C:\dev\game\assets\terrasse_aria'
TEX = os.path.join(OUT, 'textures'); os.makedirs(TEX, exist_ok=True)
random.seed(7); rng = np.random.default_rng(7)

# ------------------------------------------------------------------ textures générées
def sauver_png(nom, arr):
    h, w = arr.shape[:2]
    img = bpy.data.images.new(nom, w, h, alpha=True)
    a = np.ones((h, w, 4), np.float32); a[..., :arr.shape[2]] = arr
    img.pixels.foreach_set(a[::-1].ravel()); img.filepath_raw = os.path.join(TEX, nom + '.png'); img.file_format = 'PNG'; img.save()
    return img
def bruit(n, echelles=(4, 8, 16, 32), graine=0):
    r = np.random.default_rng(graine); out = np.zeros((n, n), np.float32)
    for k, e in enumerate(echelles):
        g = r.random((e+1, e+1)).astype(np.float32); g[-1] = g[0]; g[:, -1] = g[:, 0]
        x = np.linspace(0, e, n, endpoint=False); i = x.astype(int); f = x-i; f = f*f*(3-2*f)
        a = g[i][:, i]*(1-f)[None, :] + g[i][:, i+1]*f[None, :]
        b = g[i+1][:, i]*(1-f)[None, :] + g[i+1][:, i+1]*f[None, :]
        out += (a*(1-f)[:, None] + b*f[:, None]) / (2**k)
    return out/out.max()
def normale_depuis_hauteur(h, force=4.0):
    gy, gx = np.gradient(h)
    n = np.dstack([-gx*force, gy*force, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n*0.5+0.5
N = 512
# tressage (rotin plastique) : brins de 8 px, dessus/dessous alternés, clair (teinté par le facteur de couleur)
y, x = np.mgrid[0:N, 0:N].astype(np.float32)
P_ = 32.0
u = (x % P_)/P_; v = (y % P_)/P_
cel = ((x//P_ + y//P_) % 2).astype(bool)
brin_h = 0.5-0.5*np.cos(2*math.pi*v*2); brin_v = 0.5-0.5*np.cos(2*math.pi*u*2)
haut = np.where(cel, 0.55+0.45*brin_h, 0.55+0.45*brin_v)
creux = np.minimum(np.abs(np.sin(math.pi*u*2)), np.abs(np.sin(math.pi*v*2)))
haut = haut*(0.6+0.4*np.clip(creux*3, 0, 1)) + 0.05*bruit(N, graine=1)
tresse_c = np.clip(0.55+0.45*haut, 0, 1)[..., None].repeat(3, 2)
tresse_c *= (0.92+0.08*bruit(N, (16, 64), 2))[..., None]
img_tresse = sauver_png('tresse_couleur', tresse_c)
img_tresse_n = sauver_png('tresse_normale', normale_depuis_hauteur(haut, 6.0))
# marbre clair (plateaux) : veines
b1 = bruit(N, (2, 4, 8, 16, 32), 3); b2 = bruit(N, (3, 6, 12, 24), 4)
veine = np.abs(np.sin((x/N*3 + y/N*1.5 + b1*2.5)*math.pi))**0.18
marbre = (0.86 + 0.08*b2)[..., None]*np.array([1.0, 0.99, 0.965])
marbre *= (0.78+0.22*veine)[..., None]
img_marbre = sauver_png('marbre', np.clip(marbre, 0, 1))
# toile de parasol (canevas)
toile = 0.9+0.06*(np.sin(x*math.pi/2)*np.sin(y*math.pi/2)) + 0.04*bruit(N, (8, 32), 5)
img_toile = sauver_png('toile', np.clip(toile, 0, 1)[..., None].repeat(3, 2))
img_toile_n = sauver_png('toile_normale', normale_depuis_hauteur(np.sin(x*math.pi/2)*np.sin(y*math.pi/2)*0.3, 2.0))

# ------------------------------------------------------------------ matériaux
def materiau(nom, couleur=(0.8, 0.8, 0.8), rug=0.5, metal=0.0, image=None, normale=None, emission=None):
    m = bpy.data.materials.new(nom); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*couleur, 1); b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = metal
    if image:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = image
        if couleur != (1, 1, 1):
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
            nt.links.new(t.outputs['Color'], mix.inputs['A']); mix.inputs['B'].default_value = (*couleur, 1)
            nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
        else: nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if normale:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = normale; t.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m

# ------------------------------------------------------------------ outils de géométrie
def vider():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for me in list(bpy.data.meshes): bpy.data.meshes.remove(me)
    for c in list(bpy.data.curves): bpy.data.curves.remove(c)
def tube(points, rayon, mat, nom='tube', ferme=False, res=10):
    cu = bpy.data.curves.new(nom, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = rayon; cu.bevel_resolution = 2; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(points)-1)
    for p, q in zip(sp.points, points): p.co = (*q, 1)
    sp.use_cyclic_u = ferme
    o = bpy.data.objects.new(nom, cu); bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.convert(target='MESH'); o.select_set(False)
    return o
def courbe(p0, p1, p2, n=10):
    """Bézier quadratique p0 -> p2 (contrôle p1)."""
    return [tuple((1-t)**2*np.array(p0) + 2*(1-t)*t*np.array(p1) + t*t*np.array(p2)) for t in np.linspace(0, 1, n)]
def boite(dim, pos, mat, nom='boite', biseau=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos); o = bpy.context.active_object; o.name = nom
    o.scale = dim; bpy.ops.object.transform_apply(scale=True)
    if biseau > 0:
        md = o.modifiers.new('b', 'BEVEL'); md.width = biseau; md.segments = 2; bpy.ops.object.modifier_apply(modifier='b')
    o.data.materials.append(mat); return o
def tour(profil, mat, nom='tour', seg=24, uv_echelle=1.0):
    """Solide de révolution autour de Z : profil [(r, z)] du bas vers le haut."""
    bm = bmesh.new(); anneaux = []
    for r, z in profil:
        anneaux.append([bm.verts.new((r*math.cos(2*math.pi*k/seg), r*math.sin(2*math.pi*k/seg), z)) for k in range(seg)])
    uvl = bm.loops.layers.uv.new()
    long_ = [0.0]
    for i in range(1, len(profil)): long_.append(long_[-1] + math.hypot(profil[i][0]-profil[i-1][0], profil[i][1]-profil[i-1][1]))
    for i in range(len(anneaux)-1):
        for k in range(seg):
            a, b = anneaux[i][k], anneaux[i][(k+1) % seg]; c, d = anneaux[i+1][(k+1) % seg], anneaux[i+1][k]
            try: f = bm.faces.new((a, b, c, d))
            except ValueError: continue
            for l, (uu, vv) in zip(f.loops, ((k/seg, long_[i]), ((k+1)/seg, long_[i]), ((k+1)/seg, long_[i+1]), (k/seg, long_[i+1]))):
                l[uvl].uv = (uu*uv_echelle, vv*uv_echelle)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return o
def uv_plan(o, echelle=1.0, axes=(0, 1)):
    me = o.data
    if not me.uv_layers: me.uv_layers.new()
    uv = me.uv_layers.active.data
    for p in me.polygons:
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co[axes[0]]*echelle, co[axes[1]]*echelle)
def lisse(o, angle=40):
    for p in o.data.polygons: p.use_smooth = True
    try:
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle)); o.select_set(False)
    except Exception: pass
def joindre(objs, nom):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join()
    o = bpy.context.active_object; o.name = nom; o.data.name = nom
    bpy.context.scene.cursor.location = (0, 0, 0); bpy.ops.object.origin_set(type='ORIGIN_CURSOR')   # origine au sol, au centre
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o
def exporter(objs, fichier):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, fichier), export_format='GLB', use_selection=True, export_apply=True,
                              export_yup=True, export_image_format='AUTO', export_materials='EXPORT')
    n = sum(len(o.data.loop_triangles) if (o.data.calc_loop_triangles() or True) else 0 for o in objs if o.type == 'MESH')
    print('EXPORT', fichier, n, 'triangles')

# ------------------------------------------------------------------ chaise bistrot tressée
COULEURS = {'noir': (0.035, 0.03, 0.028), 'rouge': (0.55, 0.07, 0.05), 'jaune': (0.80, 0.58, 0.10), 'blanc': (0.86, 0.84, 0.80),
            'bleu': (0.10, 0.22, 0.52), 'rotin': (0.62, 0.42, 0.22)}
def chaise(couleur):
    vider()
    cadre = materiau('chaise_cadre', (0.025, 0.025, 0.028) if couleur != 'blanc' else (0.75, 0.75, 0.74), 0.55, 0.3)   # (laqué noir mat : métal 0,8 renvoyait le ciel, chaises grises en jeu)
    tres = materiau('chaise_tresse_' + couleur, COULEURS[couleur], 0.55, 0.0, img_tresse, img_tresse_n)
    R = 0.011; H = 0.46; objs = []
    # pieds avant (légèrement évasés), pieds arrière qui montent en dossier cintré
    for s in (-1, 1):
        objs.append(tube([(0.215, s*0.215, 0.0), (0.205, s*0.205, 0.2), (0.195, s*0.20, H-0.02)], R, cadre, 'pied_av'))
        objs.append(tube(courbe((-0.25, s*0.205, 0.0), (-0.19, s*0.20, 0.35), (-0.20, s*0.20, H-0.01), 6) +
                         courbe((-0.20, s*0.20, H), (-0.22, s*0.205, 0.68), (-0.27, s*0.17, 0.86), 8)[1:], R, cadre, 'pied_ar'))
    # ceinture d'assise (rond arrondi) et entretoise
    def anneau(h, rx, ry, n=24, ox=-0.005):
        pts = []
        for k in range(n):
            t = 2*math.pi*k/n; c, s_ = math.cos(t), math.sin(t)
            e = 4.0; px = rx*np.sign(c)*abs(c)**(2/e); py = ry*np.sign(s_)*abs(s_)**(2/e)
            pts.append((px+ox, py, h))
        return pts
    objs.append(tube(anneau(H-0.01, 0.225, 0.215), R*1.1, cadre, 'ceinture', ferme=True))
    objs.append(tube(anneau(0.17, 0.225, 0.205), R*0.8, cadre, 'entretoise', ferme=True))
    # assise tressée (dalle arrondie, coussin léger)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.005, 0, H+0.008)); s = bpy.context.active_object
    s.scale = (0.43, 0.41, 0.03); bpy.ops.object.transform_apply(scale=True)
    md = s.modifiers.new('b', 'BEVEL'); md.width = 0.012; md.segments = 3; bpy.ops.object.modifier_apply(modifier='b')
    md = s.modifiers.new('s', 'SUBSURF'); md.levels = 1; bpy.ops.object.modifier_apply(modifier='s')
    s.data.materials.append(tres); uv_plan(s, 2.5); lisse(s); objs.append(s)
    # dossier cintré tressé : bande courbe entre les montants
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new(); rows = []
    for i, h in enumerate(np.linspace(0.60, 0.84, 6)):
        t_ = (h-0.46)/(0.86-0.46); xb = -0.20 + (-0.27+0.20)*t_**1.6 - 0.005
        larg = 0.195 - 0.03*t_
        row = []
        for k, a in enumerate(np.linspace(-1, 1, 13)):
            row.append(bm.verts.new((xb - 0.06*(1-a*a), a*larg, h)))
        rows.append(row)
    for i in range(len(rows)-1):
        for k in range(len(rows[0])-1):
            f = bm.faces.new((rows[i][k], rows[i][k+1], rows[i+1][k+1], rows[i+1][k]))
            for l in f.loops: l[uvl].uv = (l.vert.co.y*2.5, l.vert.co.z*2.5)
    me = bpy.data.meshes.new('dossier'); bm.to_mesh(me); bm.free()
    d = bpy.data.objects.new('dossier', me); bpy.context.collection.objects.link(d); me.materials.append(tres)
    md = d.modifiers.new('e', 'SOLIDIFY'); md.thickness = 0.018; md.offset = 0
    bpy.context.view_layer.objects.active = d; bpy.ops.object.modifier_apply(modifier='e'); lisse(d); objs.append(d)
    # traverse haute du dossier
    objs.append(tube([(-0.27+0.0, -0.17, 0.86)] + [(-0.27-0.06*(1-a*a)+0.005, a*0.17, 0.855) for a in np.linspace(-1, 1, 11)][1:-1] + [(-0.27, 0.17, 0.86)], R*1.1, cadre, 'traverse'))
    # patins (même matériau sombre que le cadre : un seul emplacement de matériau)
    for px_, py_ in ((0.215, 0.215), (0.215, -0.215), (-0.25, 0.205), (-0.25, -0.205)):
        bpy.ops.mesh.primitive_cylinder_add(radius=R*1.3, depth=0.012, location=(px_, py_, 0.006), vertices=10)
        p = bpy.context.active_object; p.data.materials.append(cadre); objs.append(p)
    o = joindre(objs, 'chaise_' + couleur)
    exporter([o], 'chaise_%s.glb' % couleur)

# ------------------------------------------------------------------ tables
def plateau(rx, ry, ep, mat_dessus, mat_bord, rond=True):
    objs = []
    if rond:
        bpy.ops.mesh.primitive_cylinder_add(radius=rx, depth=ep, location=(0, 0, 0.74-ep/2), vertices=48)
    else:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.74-ep/2)); bpy.context.active_object.scale = (2*rx, 2*ry, ep)
        bpy.ops.object.transform_apply(scale=True)
        md = bpy.context.active_object.modifiers.new('b', 'BEVEL'); md.width = 0.06; md.segments = 6; md.affect = 'EDGES'
        md.limit_method = 'ANGLE'; bpy.ops.object.modifier_apply(modifier='b')
    t = bpy.context.active_object; t.data.materials.append(mat_dessus); uv_plan(t, 1.2); objs.append(t)
    # cerclage alu
    if rond:
        objs.append(tube([(rx*math.cos(a), rx*math.sin(a), 0.74-ep/2) for a in np.linspace(0, 2*math.pi, 49)[:-1]], ep*0.62, mat_bord, 'cercle', ferme=True))
    else:
        pts = []
        r_ = 0.06
        for cx, cy, a0 in ((rx-r_, ry-r_, 0), (-rx+r_, ry-r_, 90), (-rx+r_, -ry+r_, 180), (rx-r_, -ry+r_, 270)):
            for a in np.linspace(a0, a0+90, 6):
                pts.append((cx + r_*math.cos(math.radians(a)), cy + r_*math.sin(math.radians(a)), 0.74-ep/2))
        objs.append(tube(pts, ep*0.62, mat_bord, 'cercle', ferme=True))
    return objs
def pied_fonte(x0, fonte):
    objs = [tour([(0.03, 0.03), (0.024, 0.08), (0.02, 0.4), (0.022, 0.66), (0.05, 0.70), (0.05, 0.715)], fonte, 'colonne', 16)]
    for o in objs: o.location.x = x0
    for k in range(4):
        a = math.pi/4 + k*math.pi/2; c, s = math.cos(a), math.sin(a)
        objs.append(tube([(x0+0.02*c, 0.02*s, 0.07), (x0+0.17*c, 0.17*s, 0.03), (x0+0.25*c, 0.25*s, 0.012)], 0.014, fonte, 'patte'))
        bpy.ops.mesh.primitive_cylinder_add(radius=0.022, depth=0.012, location=(x0+0.25*c, 0.25*s, 0.006), vertices=10)
        p = bpy.context.active_object; p.data.materials.append(fonte); objs.append(p)
    return objs
def tables():
    vider()
    fonte = materiau('fonte', (0.035, 0.035, 0.04), 0.45, 0.85); alu = materiau('alu', (0.75, 0.75, 0.76), 0.3, 1.0)
    marbre_m = materiau('marbre', (1, 1, 1), 0.18, 0.0, img_marbre)
    o = joindre(plateau(0.35, 0.35, 0.025, marbre_m, alu) + pied_fonte(0, fonte), 'table_ronde'); exporter([o], 'table_ronde.glb')
    vider()
    fonte = materiau('fonte', (0.035, 0.035, 0.04), 0.45, 0.85); alu = materiau('alu', (0.75, 0.75, 0.76), 0.3, 1.0)
    marbre_m = materiau('marbre', (1, 1, 1), 0.18, 0.0, img_marbre)
    o = joindre(plateau(0.60, 0.35, 0.025, marbre_m, alu, rond=False) + pied_fonte(-0.36, fonte) + pied_fonte(0.36, fonte), 'table_rect')
    exporter([o], 'table_rect.glb')

# ------------------------------------------------------------------ parasols
TOILES = {'blanc': (0.86, 0.83, 0.76), 'brun': (0.22, 0.13, 0.08)}
def parasol_ouvert(toile):
    vider()
    mt = materiau('toile_' + toile, TOILES[toile], 0.85, 0.0, img_toile, img_toile_n)
    bois = materiau('mat_parasol', (0.30, 0.18, 0.10) if toile == 'brun' else (0.80, 0.79, 0.76), 0.5, 0.0 if toile == 'brun' else 0.6)
    lest = materiau('lest', (0.12, 0.12, 0.13), 0.6, 0.7)
    objs = []
    R, Hb, Ha, n = 1.35, 2.18, 2.62, 8
    # toile : 8 pans légèrement creusés entre les baleines, lambrequin festonné
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new()
    sommet = bm.verts.new((0, 0, Ha))
    anneaux = []
    for i, f in enumerate((0.35, 0.7, 1.0)):
        row = []
        for k in range(n*4):
            a = 2*math.pi*k/(n*4); kk = (k % 4)/4.0
            creux = math.sin(math.pi*kk)*0.06*f            # creux entre deux baleines
            r = R*f*(1-0.025*math.sin(math.pi*kk)); z = Ha - (Ha-Hb)*f**1.15 - creux
            row.append(bm.verts.new((r*math.cos(a), r*math.sin(a), z)))
        anneaux.append(row)
    m_ = len(anneaux[0])
    for k in range(m_):
        f = bm.faces.new((sommet, anneaux[0][k], anneaux[0][(k+1) % m_]))
        for l in f.loops: l[uvl].uv = (l.vert.co.x*0.8, l.vert.co.y*0.8)
    for i in range(len(anneaux)-1):
        for k in range(m_):
            f = bm.faces.new((anneaux[i][k], anneaux[i+1][k], anneaux[i+1][(k+1) % m_], anneaux[i][(k+1) % m_]))
            for l in f.loops: l[uvl].uv = (l.vert.co.x*0.8, l.vert.co.y*0.8)
    # lambrequin : bande verticale de 16 cm, bas festonné
    bas = []
    for k in range(m_):
        a = 2*math.pi*k/m_; v0 = anneaux[-1][k]
        feston = 0.16 - 0.05*abs(math.sin(math.pi*(k % 2)/2 + math.pi*k/2))
        bas.append(bm.verts.new((v0.co.x, v0.co.y, v0.co.z - (0.16 if k % 2 == 0 else 0.11))))
    for k in range(m_):
        f = bm.faces.new((anneaux[-1][k], anneaux[-1][(k+1) % m_], bas[(k+1) % m_], bas[k]))
        for l, (uu, vv) in zip(f.loops, ((k*0.3, 0), ((k+1)*0.3, 0), ((k+1)*0.3, 0.15), (k*0.3, 0.15))): l[uvl].uv = (uu, vv)
    me = bpy.data.meshes.new('toile'); bm.to_mesh(me); bm.free()
    t = bpy.data.objects.new('toile', me); bpy.context.collection.objects.link(t); me.materials.append(mt)
    md = t.modifiers.new('e', 'SOLIDIFY'); md.thickness = 0.008
    bpy.context.view_layer.objects.active = t; bpy.ops.object.modifier_apply(modifier='e'); lisse(t, 50); objs.append(t)
    # baleines (dessous), mât, coulisse, fleuron, manivelle, pied lesté
    for k in range(n):
        a = 2*math.pi*k/n
        objs.append(tube([(0.03*math.cos(a), 0.03*math.sin(a), Ha-0.06)] + [(R*f*math.cos(a), R*f*math.sin(a), Ha-(Ha-Hb)*f**1.15-0.02) for f in (0.5, 1.0)], 0.007, bois, 'baleine'))
        objs.append(tube([(0.035*math.cos(a), 0.035*math.sin(a), 1.92), (0.6*math.cos(a), 0.6*math.sin(a), Ha-(Ha-Hb)*0.44**1.15-0.03)], 0.006, bois, 'jambe'))
    objs.append(tour([(0.022, 0.06), (0.022, Ha+0.02)], bois, 'mat', 16))
    objs.append(tour([(0.034, 1.88), (0.036, 1.96), (0.0, 1.97)], bois, 'coulisse', 16))
    objs.append(tour([(0.03, Ha-0.01), (0.035, Ha+0.03), (0.02, Ha+0.10), (0.0, Ha+0.13)], bois, 'fleuron', 16))
    objs.append(tour([(0.29, 0.0), (0.29, 0.05), (0.24, 0.07), (0.05, 0.09), (0.03, 0.16), (0.0, 0.16)], lest, 'pied', 24))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.09, location=(0.05, 0, 1.2), rotation=(0, math.pi/2, 0), vertices=8)
    mc = bpy.context.active_object; mc.data.materials.append(lest); objs.append(mc)
    o = joindre(objs, 'parasol_' + toile); exporter([o], 'parasol_ouvert_%s.glb' % toile)
def parasol_ferme(toile):
    vider()
    mt = materiau('toile_' + toile, TOILES[toile], 0.85, 0.0, img_toile, img_toile_n)
    bois = materiau('mat_parasol', (0.30, 0.18, 0.10) if toile == 'brun' else (0.80, 0.79, 0.76), 0.5, 0.0 if toile == 'brun' else 0.6)
    lest = materiau('lest', (0.12, 0.12, 0.13), 0.6, 0.7)
    objs = [tour([(0.022, 0.06), (0.022, 2.70)], bois, 'mat', 16),
            tour([(0.29, 0.0), (0.29, 0.05), (0.24, 0.07), (0.05, 0.09), (0.03, 0.16), (0.0, 0.16)], lest, 'pied', 24),
            tour([(0.03, 2.62), (0.035, 2.66), (0.02, 2.73), (0.0, 2.76)], bois, 'fleuron', 16)]
    # toile roulée : fuseau plissé (8 plis) de 1,05 à 2,62 m
    prof = [(0.03, 1.02), (0.11, 1.18), (0.15, 1.45), (0.14, 1.85), (0.10, 2.25), (0.05, 2.55), (0.03, 2.63)]
    t = tour(prof, mt, 'toile', 32, 2.0)
    for v in t.data.vertices:
        a = math.atan2(v.co.y, v.co.x); r = math.hypot(v.co.x, v.co.y)
        r2 = r*(1+0.18*math.sin(8*a + v.co.z*1.3)); v.co.x = r2*math.cos(a); v.co.y = r2*math.sin(a)
    objs.append(t)
    objs.append(tour([(0.165, 1.66), (0.165, 1.70)], materiau('sangle', (0.5, 0.45, 0.38), 0.7), 'sangle', 24))
    o = joindre(objs, 'parasol_ferme_' + toile); exporter([o], 'parasol_ferme_%s.glb' % toile)

# ------------------------------------------------------------------ déco de table (services)
def theiere(m_arg, x, y, z):
    objs = [tour([(0.0, 0.0), (0.045, 0.0), (0.05, 0.01), (0.062, 0.04), (0.06, 0.075), (0.045, 0.095), (0.03, 0.105), (0.032, 0.115),
                  (0.035, 0.12), (0.02, 0.135), (0.012, 0.155), (0.018, 0.165), (0.0, 0.17)], m_arg, 'theiere', 24)]
    objs.append(tube(courbe((0.05, 0, 0.04), (0.10, 0, 0.06), (0.115, 0, 0.12), 8), 0.007, m_arg, 'bec'))
    objs.append(tube(courbe((-0.045, 0, 0.09), (-0.10, 0, 0.09), (-0.05, 0, 0.03), 8), 0.005, m_arg, 'anse'))
    for o in objs: o.location = (o.location.x + x, o.location.y + y, o.location.z + z)
    return objs
def verre(m_v, m_the, x, y, z):
    v = tour([(0.0, 0.0), (0.024, 0.0), (0.026, 0.005), (0.021, 0.03), (0.024, 0.06), (0.027, 0.085), (0.025, 0.086), (0.0, 0.08)], m_v, 'verre', 16)
    t = tour([(0.0, 0.004), (0.020, 0.004), (0.022, 0.06), (0.0, 0.06)], m_the, 'the', 16)
    for o in (v, t): o.location = (x, y, z)
    return [v, t]
def tasse(m_p, m_cafe, x, y, z):
    s = tour([(0.0, 0.0), (0.05, 0.002), (0.062, 0.012), (0.06, 0.014), (0.0, 0.008)], m_p, 'soucoupe', 24)
    c = tour([(0.0, 0.008), (0.022, 0.008), (0.03, 0.02), (0.034, 0.06), (0.032, 0.062), (0.0, 0.054)], m_p, 'tasse', 20)
    cf = tour([(0.0, 0.052), (0.03, 0.052), (0.0, 0.0521)], m_cafe, 'cafe', 16)
    an = tube(courbe((0.032, 0, 0.05), (0.058, 0, 0.042), (0.03, 0, 0.022), 6), 0.004, m_p, 'anse')
    for o in (s, c, cf, an): o.location = (o.location.x + x, o.location.y + y, o.location.z + z)
    return [s, c, cf, an]
def porte_menu(m_noir, m_carte, x, y, z, a):
    o1 = boite((0.008, 0.11, 0.16), (0, 0, 0.085), m_carte, 'menu')
    o2 = boite((0.05, 0.12, 0.012), (0, 0, 0.006), m_noir, 'socle')
    for o in (o1, o2):
        o.rotation_euler.z = a; o.location = (x + o.location.x, y + o.location.y, z + o.location.z)
    return [o1, o2]
def serviettes(m_metal, m_blanc, x, y, z, a):
    o1 = boite((0.07, 0.12, 0.10), (0, 0, 0.05), m_metal, 'distrib', 0.006)
    o2 = boite((0.05, 0.10, 0.02), (0, 0, 0.11), m_blanc, 'serv')
    for o in (o1, o2):
        o.rotation_euler.z = a; o.location = (x, y, z + o.location.z)
    return [o1, o2]
def cendrier(m_v, x, y, z):
    o = tour([(0.0, 0.0), (0.05, 0.0), (0.055, 0.025), (0.045, 0.025), (0.04, 0.008), (0.0, 0.008)], m_v, 'cendrier', 20)
    o.location = (x, y, z); return [o]
def services():
    Z = 0.74
    sets = {
        'deco_the': lambda M: theiere(M['argent'], -0.06, 0.04, Z) + verre(M['verre'], M['the'], 0.10, 0.10, Z) + verre(M['verre'], M['the'], 0.10, -0.06, Z)
                               + verre(M['verre'], M['the'], -0.12, -0.12, Z) + porte_menu(M['noir'], M['carte'], 0.0, -0.20, Z, 0.4),
        'deco_cafe': lambda M: tasse(M['porcelaine'], M['cafe'], 0.13, 0.08, Z) + tasse(M['porcelaine'], M['cafe'], -0.14, -0.05, Z)
                                + serviettes(M['alu'], M['blanc'], 0.0, 0.0, Z, 0.3) + cendrier(M['verre'], 0.06, -0.17, Z),
        'deco_mixte': lambda M: verre(M['verre'], M['the'], 0.12, -0.08, Z) + tasse(M['porcelaine'], M['cafe'], -0.12, 0.10, Z)
                                 + porte_menu(M['noir'], M['carte'], -0.02, -0.02, Z, 1.2) + serviettes(M['alu'], M['blanc'], 0.15, 0.14, Z, -0.4),
        'deco_plateau': lambda M: [boite((0.30, 0.30, 0.012), (0.0, 0.0, Z+0.006), M['argent'], 'plateau', 0.004)] + theiere(M['argent'], -0.05, 0.03, Z+0.012)
                                   + verre(M['verre'], M['the'], 0.08, 0.08, Z+0.012) + verre(M['verre'], M['the'], 0.09, -0.07, Z+0.012) + cendrier(M['verre'], -0.15, -0.20, Z),
    }
    for nom, f in sets.items():
        vider()
        M = dict(argent=materiau('argent', (0.85, 0.85, 0.82), 0.18, 1.0), verre=materiau('verre', (0.75, 0.82, 0.80), 0.04, 0.0),
                 the=materiau('the', (0.55, 0.28, 0.06), 0.1, 0.0), noir=materiau('noir', (0.03, 0.03, 0.03), 0.4, 0.5),
                 carte=materiau('carte', (0.55, 0.12, 0.08), 0.6), porcelaine=materiau('porcelaine', (0.92, 0.92, 0.9), 0.15),
                 cafe=materiau('cafe', (0.12, 0.06, 0.03), 0.1), alu=materiau('alu', (0.75, 0.75, 0.76), 0.3, 1.0), blanc=materiau('blanc', (0.95, 0.95, 0.95), 0.8))
        objs = f(M)
        o = joindre(objs, nom); exporter([o], nom + '.glb')

for c in ('noir', 'rouge', 'jaune', 'blanc', 'bleu', 'rotin'): chaise(c)
tables()
for t in ('blanc', 'brun'): parasol_ouvert(t); parasol_ferme(t)
services()
print('FINI')
