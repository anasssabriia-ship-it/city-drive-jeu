"""Menuiseries modélisées (2026-11-25, l'utilisateur : « je veux de vraies portes, de vraies fenêtres ») : bibliothèque
Blender commune aux immeubles v8 (tools/immeubles_residence_v6/affiner_v8.py) et au quartier rose v8
(tools/quartier_rose/build_v8.py). Plus de photo projetée dans les baies : vraie géométrie, vrais matériaux PBR, couleur
relevée sur la photo de l'immeuble à l'endroit de l'ouverture (fonction `couleur(x0, x1, z0, z1)` fournie par l'appelant).
  fenetre : fond sombre, dormant, vitrage (verre brillant, petits bois), volets à lames fermés dans la baie ou ouverts
            rabattus contre le mur, grille en fer, appui et linteau en pierre ;
  porte   : bois (panneaux moulurés) ou métal (cadre, traverses, rivets), une ou deux feuilles, poignée, seuil ;
  rideau  : rideau métallique ondulé, lame finale, glissières, caisson ; vitrine : verre + cadres alu + soubassement ;
  ventelle: petite grille à lames.
Repère : `ext(d)` donne le y d'un point à d mètres DEVANT la façade (d < 0 : dans le mur) ; x, z en mètres.
    import sys; sys.path.insert(0, 'C:/dev/game/tools/menuiseries'); import menuiseries as mn"""
import bpy, bmesh, math
from mathutils import Vector, Matrix

_MATS = {}
def _lin(c): return tuple(max(0.0, min(1.0, v)) ** 2.2 for v in c)
def materiau(nom, rgb, rough=0.6, metal=0.0, spec=0.5):
    """rgb en sRGB 0..1 ; matériaux partagés (couleur arrondie à 0,04)."""
    q = tuple(round(v / 0.04) * 0.04 for v in rgb); k = (nom, q, rough, metal)
    if k in _MATS:
        try:
            if _MATS[k].name in bpy.data.materials: return _MATS[k]
        except ReferenceError: pass                                               # (fichier Blender remis à zéro entre deux immeubles)
    m = bpy.data.materials.new('%s_%02x%02x%02x' % ((nom,) + tuple(int(v * 255) for v in q)))
    m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*_lin(q), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = spec
    _MATS[k] = m; return m

def verre(): return materiau('verre', (0.16, 0.20, 0.23), rough=0.04, metal=0.0, spec=1.0)
def sombre(): return materiau('interieur', (0.035, 0.03, 0.028), rough=0.95)
def pierre(): return materiau('pierre', (0.80, 0.77, 0.70), rough=0.85)
def fer(): return materiau('fer', (0.08, 0.08, 0.085), rough=0.45, metal=0.6)
def alu(): return materiau('alu', (0.72, 0.73, 0.75), rough=0.35, metal=0.8)
def blanc(): return materiau('menuiserie_blanche', (0.88, 0.86, 0.80), rough=0.5)

def eclaircir(c, k): return tuple(min(1.0, v * k) for v in c)
def sature(c, mini=0.12):
    """évite les couleurs ternes / trop sombres relevées sur la photo (ombres, saleté)."""
    m = max(c); lo = min(c)
    if m < 0.18: c = tuple(v + (0.18 - m) for v in c)
    return c

class Atelier:
    """Boîtes (éventuellement tournées autour de X ou Z) accumulées dans un seul maillage, un matériau par lot."""
    def __init__(s, nom): s.nom = nom; s.bm = bmesh.new(); s.uv = s.bm.loops.layers.uv.new(); s.mats = []
    def boite(s, x0, x1, y0, y1, z0, z1, m, rx=0.0, rz=0.0, pivot=None):
        if m not in s.mats: s.mats.append(m)
        mi = s.mats.index(m); r = bmesh.ops.create_cube(s.bm, size=1.0)
        c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)); M = Matrix.Rotation(rz, 3, 'Z') @ Matrix.Rotation(rx, 3, 'X')
        pv = Vector(pivot) if pivot else c
        for v in r['verts']:
            p = c + Vector((v.co.x * abs(x1 - x0), v.co.y * abs(y1 - y0), v.co.z * abs(z1 - z0)))
            v.co = pv + M @ (p - pv)
        for f in {f for v in r['verts'] for f in v.link_faces}:
            f.material_index = mi
            for l in f.loops: l[s.uv].uv = (l.vert.co.x + l.vert.co.y, l.vert.co.z)
    def fin(s):
        me = bpy.data.meshes.new(s.nom); s.bm.normal_update(); s.bm.to_mesh(me); s.bm.free()
        for m in s.mats: me.materials.append(m)
        o = bpy.data.objects.new(s.nom, me); bpy.context.collection.objects.link(o); return o

def _lames(A, a, b, z0, z1, ext, d0, d1, m, sgn, cadre=True):
    """battant à lames inclinées entre x a..b, z z0..z1, épaisseur entre les profondeurs d0 > d1 (devant -> derrière)."""
    if b - a < 0.08: return
    e = 0.045
    if cadre:
        A.boite(a, a + e, ext(d0), ext(d1), z0, z1, m); A.boite(b - e, b, ext(d0), ext(d1), z0, z1, m)
        A.boite(a, b, ext(d0), ext(d1), z1 - 0.07, z1, m); A.boite(a, b, ext(d0), ext(d1), z0, z0 + 0.09, m)
        if z1 - z0 > 1.1: A.boite(a, b, ext(d0), ext(d1), (z0 + z1) / 2 - 0.03, (z0 + z1) / 2 + 0.03, m)
    n = max(3, int((z1 - z0 - 0.18) / 0.055))
    for j in range(n):
        zc = z0 + 0.11 + j * (z1 - z0 - 0.20) / max(1, n - 1)
        A.boite(a + e, b - e, ext(d0 - 0.005), ext(d1 + 0.005), zc - 0.024, zc + 0.024, m, rx=math.radians(38) * sgn)

def fenetre(A, x0, x1, z0, z1, ext, sgn, etat='closed', c_volet=(0.45, 0.25, 0.15), c_cadre=None, barreaux=False, verre_x=None, appui=True):
    """etat : 'closed' (volets fermés dans la baie), 'open' (vitrage + volets ouverts contre le mur ; verre_x = (gx0, gx1)),
    'glass' (vitrage seul)."""
    w = x1 - x0; cad = materiau('dormant', c_cadre) if c_cadre else blanc(); vol = materiau('volet', sature(c_volet), rough=0.55)
    A.boite(x0, x1, ext(-0.29), ext(-0.30), z0, z1, sombre())                                  # fond (pièce sombre)
    e = 0.055                                                                                    # dormant
    for (a, b, c, d) in ((x0, x0 + e, z0, z1), (x1 - e, x1, z0, z1), (x0, x1, z1 - e, z1), (x0, x1, z0, z0 + e)):
        A.boite(a, b, ext(-0.08), ext(-0.15), c, d, cad)
    if etat in ('glass', 'open'):
        gx0, gx1 = verre_x if (etat == 'open' and verre_x) else (x0 + e, x1 - e)
        A.boite(gx0, gx1, ext(-0.135), ext(-0.145), z0 + e, z1 - e, verre())                  # vitre
        xm = (gx0 + gx1) / 2
        A.boite(xm - 0.03, xm + 0.03, ext(-0.11), ext(-0.15), z0 + e, z1 - e, cad)              # montant central (2 vantaux)
        for zz in (z0 + (z1 - z0) * 0.62,):
            A.boite(gx0, gx1, ext(-0.115), ext(-0.14), zz - 0.018, zz + 0.018, cad)             # petit bois
        for (a, b) in ((gx0, gx0 + 0.04), (gx1 - 0.04, gx1)):
            A.boite(a, b, ext(-0.11), ext(-0.15), z0 + e, z1 - e, cad)                          # cadres des vantaux
    if etat == 'closed':
        xm = (x0 + x1) / 2
        _lames(A, x0 + e, xm - 0.004, z0 + e, z1 - e, ext, -0.02, -0.065, vol, sgn)
        _lames(A, xm + 0.004, x1 - e, z0 + e, z1 - e, ext, -0.02, -0.065, vol, sgn)
    elif etat == 'open':
        gx0, gx1 = verre_x if verre_x else (x0 + w * 0.25, x1 - w * 0.25)
        lw = max(0.25, min(w / 2, (gx1 - gx0) / 2))                                               # battants rabattus contre le mur
        _lames(A, gx0 - lw - 0.02, gx0 - 0.02, z0 + 0.02, z1 - 0.02, ext, 0.065, 0.025, vol, sgn)
        _lames(A, gx1 + 0.02, gx1 + lw + 0.02, z0 + 0.02, z1 - 0.02, ext, 0.065, 0.025, vol, sgn)
    if barreaux:
        n = max(3, int(w / 0.12))
        for j in range(1, n):
            xx = x0 + j * w / n; A.boite(xx - 0.008, xx + 0.008, ext(0.035), ext(0.015), z0, z1, fer())
        for zz in (z0 + 0.12, z1 - 0.12): A.boite(x0, x1, ext(0.04), ext(0.01), zz - 0.012, zz + 0.012, fer())
    if appui:
        A.boite(x0 - 0.08, x1 + 0.08, ext(0.11), ext(-0.04), z0 - 0.07, z0 + 0.005, pierre())  # appui
        A.boite(x0 - 0.06, x1 + 0.06, ext(0.05), ext(-0.02), z1 - 0.005, z1 + 0.07, pierre())   # linteau

def porte(A, x0, x1, z0, z1, ext, sgn, matiere='bois', c=(0.40, 0.24, 0.13), vitree=False):
    w = x1 - x0; feuilles = 2 if w > 1.35 else 1
    if matiere == 'bois': m = materiau('porte_bois', sature(c), rough=0.55); mp = materiau('porte_bois', eclaircir(sature(c), 0.82), rough=0.6)
    else: m = materiau('porte_metal', sature(c), rough=0.45, metal=0.5); mp = materiau('porte_metal', eclaircir(sature(c), 0.85), rough=0.5, metal=0.5)
    e = 0.065
    for (a, b, cc, d) in ((x0, x0 + e, z0, z1), (x1 - e, x1, z0, z1), (x0, x1, z1 - e, z1)):
        A.boite(a, b, ext(-0.06), ext(-0.15), cc, d, mp)                                          # dormant
    fw = (w - 2 * e) / feuilles
    for k in range(feuilles):
        a = x0 + e + k * fw; b = a + fw - (0.006 if feuilles == 2 and k == 0 else 0)
        A.boite(a, b, ext(-0.10), ext(-0.145), z0, z1 - e, m)                                     # vantail
        if vitree:
            A.boite(a + 0.12, b - 0.12, ext(-0.095), ext(-0.105), z0 + 0.9, z1 - e - 0.15, verre())
        if matiere == 'bois':                                                                     # panneaux moulurés 2 x 3
            cols = 1 if fw < 0.7 else 2; rows = 3; pw_ = (fw - 0.16 - (cols - 1) * 0.08) / cols; ph = (z1 - e - z0 - 0.16 - (rows - 1) * 0.10) / rows
            for ci in range(cols):
                for ri in range(rows):
                    if vitree and ri == rows - 1: continue
                    px0 = a + 0.08 + ci * (pw_ + 0.08); pz0 = z0 + 0.08 + ri * (ph + 0.10)
                    A.boite(px0, px0 + pw_, ext(-0.085), ext(-0.10), pz0, pz0 + ph, mp)
                    A.boite(px0 + 0.04, px0 + pw_ - 0.04, ext(-0.078), ext(-0.085), pz0 + 0.04, pz0 + ph - 0.04, m)
        else:                                                                                     # métal : cadre, traverses, rivets
            for (pa, pb, pc, pd) in ((a, a + 0.05, z0, z1 - e), (b - 0.05, b, z0, z1 - e), (a, b, z0, z0 + 0.06), (a, b, z1 - e - 0.06, z1 - e),
                                     (a, b, z0 + (z1 - z0) * 0.33 - 0.03, z0 + (z1 - z0) * 0.33 + 0.03), (a, b, z0 + (z1 - z0) * 0.66 - 0.03, z0 + (z1 - z0) * 0.66 + 0.03)):
                A.boite(pa, pb, ext(-0.088), ext(-0.10), pc, pd, mp)
            for zz in (z0 + 0.25, z0 + (z1 - z0) * 0.5, z1 - 0.35):
                for xx in (a + 0.12, b - 0.12): A.boite(xx - 0.012, xx + 0.012, ext(-0.083), ext(-0.10), zz - 0.012, zz + 0.012, fer())
        hx = (b - 0.10) if (feuilles == 1 or k == 0) else (a + 0.10)
        A.boite(hx - 0.015, hx + 0.015, ext(-0.04), ext(-0.10), z0 + 0.98, z0 + 1.10, alu())   # poignée
    A.boite(x0 - 0.05, x1 + 0.05, ext(0.14), ext(-0.15), z0 - 0.04, z0 + 0.035, pierre())        # seuil

def rideau(A, x0, x1, z0, z1, ext, sgn, c=(0.62, 0.63, 0.64)):
    m = materiau('rideau', sature(c), rough=0.45, metal=0.7); mf = materiau('rideau', eclaircir(sature(c), 0.75), rough=0.5, metal=0.7)
    n = max(8, int((z1 - z0) / 0.075))
    for j in range(n):                                                                            # lames ondulées
        zc = z0 + (j + 0.5) * (z1 - z0) / n; d = -0.035 if j % 2 else -0.05
        A.boite(x0 + 0.04, x1 - 0.04, ext(d + 0.01), ext(d - 0.01), zc - (z1 - z0) / n / 2, zc + (z1 - z0) / n / 2, m if j % 2 else mf)
    A.boite(x0 + 0.04, x1 - 0.04, ext(-0.02), ext(-0.06), z0, z0 + 0.07, mf)                      # lame finale
    for (a, b) in ((x0, x0 + 0.06), (x1 - 0.06, x1)): A.boite(a, b, ext(0.04), ext(-0.07), z0, z1, mf)   # glissières
    A.boite(x0 - 0.04, x1 + 0.04, ext(0.24), ext(-0.02), z1, z1 + 0.33, mf)                       # caisson
    xm = (x0 + x1) / 2; A.boite(xm - 0.05, xm + 0.05, ext(-0.015), ext(-0.04), z0 + 0.10, z0 + 0.18, fer())   # serrure

def vitrine(A, x0, x1, z0, z1, ext, sgn):
    w = x1 - x0; n = max(1, int(w / 1.2))
    A.boite(x0, x1, ext(-0.20), ext(-0.21), z0 + 0.45, z1 - 0.06, verre())
    A.boite(x0, x1, ext(-0.16), ext(-0.22), z0, z0 + 0.45, materiau('soubassement_vitrine', (0.30, 0.30, 0.32), rough=0.5, metal=0.5))
    for j in range(n + 1):
        xx = x0 + j * w / n; A.boite(max(x0, xx - 0.035), min(x1, xx + 0.035), ext(-0.15), ext(-0.22), z0, z1, alu())
    for zz in (z0 + 0.45, z1 - 0.06, z0 + (z1 - z0) * 0.78): A.boite(x0, x1, ext(-0.15), ext(-0.22), zz - 0.03, zz + 0.03, alu())
    A.boite(x0 - 0.05, x1 + 0.05, ext(0.14), ext(-0.20), z0 - 0.04, z0 + 0.035, pierre())

def ventelle(A, x0, x1, z0, z1, ext, sgn):
    A.boite(x0, x1, ext(-0.09), ext(-0.10), z0, z1, sombre())
    for j in range(1, 4):
        zz = z0 + j * (z1 - z0) / 4; A.boite(x0 + 0.02, x1 - 0.02, ext(-0.01), ext(-0.04), zz - 0.012, zz + 0.012, materiau('ventelle', (0.55, 0.54, 0.50), rough=0.7), rx=math.radians(30) * sgn)
    for (a, b, c, d) in ((x0 - 0.03, x0, z0 - 0.03, z1 + 0.03), (x1, x1 + 0.03, z0 - 0.03, z1 + 0.03), (x0, x1, z0 - 0.03, z0), (x0, x1, z1, z1 + 0.03)):
        A.boite(a, b, ext(0.03), ext(-0.01), c, d, pierre())

def est_bois(c):
    """porte en bois si la couleur relevée est brune / rouge (sinon métal peint)."""
    r, g, b = c; return r > g * 1.08 and r > b * 1.25 and r - b > 0.06
