"""Zone #24 : IMMEUBLES D'ANGLE sur mesure (2026-11-25, l'utilisateur : « essaye de gérer les coins, tu peux générer des
immeubles qui ont la même forme du coin » ; puis « les nouveaux immeubles n'ont pas la texture, je veux qu'ils aient
exactement la même texture ; réduis un peu le nombre de portes de magasin ; le bas de l'immeuble n'est pas bien fait »).
Entrée assets/zone24/coins.json (implanter.py : emprise exacte du coin entre les deux rangées, bord réel du trottoir, arêtes
sur rue, sol) + tools/zone24/sources_facades.json (sources_facades.py : les 6 façades v8, photo calée en mètres, ouvertures,
corniches). Chaque immeuble d'angle prend UNE des 6 façades v8 (et ses teintes ocre / claire) :
  - chaque arête sur rue = suite de morceaux de cette façade, coupés seulement ENTRE deux travées (jamais dans une baie),
    façade entière répétée si besoin, largeur ajustée x 0,92..1,08 au plus : même photo, mêmes baies, mêmes menuiseries
    modélisées (tools/menuiseries), mêmes corniches que l'immeuble v8 ; mur épais percé, tableaux peints couleur du mur ;
  - pan coupé trop court pour une travée : mur en enduit des planches (côtés v7) + corniches ;
  - murs mitoyens / arrière : côté de la planche du même immeuble (comme les v7), terrasse 1,10 m sous le haut de la
    façade, acrotère + couvertine en pierre, cage d'escalier ;
  - le bas de façade est celui de la photo (soubassement v8), posé au niveau du trottoir.
Sortie : NG GLB par secteur assets/zone24/coins/coins_XX.glb (repère translaté : coins_ancres.json).
(v1 procédurale, enduits des planches + menuiseries au hasard : remplacée le même jour.)
    blender -b --python tools/zone24/coins.py   [CASA_COINS=autre.json] [CASA_COINS_OUT=dossier/] [CASA_COINS_MAX=n]"""
import bpy, bmesh, json, math, random, os, sys
from mathutils import Vector, Matrix
sys.path.insert(0, 'C:/dev/game/tools/menuiseries'); import menuiseries as mn
R = 'C:/dev/game/'
SRC_C = os.environ.get('CASA_COINS', R + 'assets/zone24/coins.json'); OUT = os.environ.get('CASA_COINS_OUT', R + 'assets/zone24/coins/')
os.makedirs(OUT, exist_ok=True)
COINS = json.load(open(SRC_C))['coins'][:int(os.environ.get('CASA_COINS_MAX', '100000'))]
SF = json.load(open(R + 'tools/zone24/sources_facades.json'))
CJ = json.load(open(R + 'assets/immeubles_residence_v6/cotes/cotes.json'))
COTE = {'v7_bbc': 'bbc_g', 'v7_6e85': 'bbc_g', 'v7_14f6': '14f6_g', 'v7_974a': '974a_g', 'v7_9fd5': '9fd5_g', 'v7_atlas': 'atlas_g'}
EP, HT = 0.30, 1.10                                                      # épaisseur du mur de façade, terrasse sous le haut

def _lames_legeres(A, a, b, z0, z1, ext, d0, d1, m, sgn, cadre=True):    # volets : lames tous les 11 cm (immeubles uniques)
    if b - a < 0.08: return
    e = 0.045
    if cadre:
        A.boite(a, a + e, ext(d0), ext(d1), z0, z1, m); A.boite(b - e, b, ext(d0), ext(d1), z0, z1, m)
        A.boite(a, b, ext(d0), ext(d1), z1 - 0.07, z1, m); A.boite(a, b, ext(d0), ext(d1), z0, z0 + 0.09, m)
    n = max(3, int((z1 - z0 - 0.18) / 0.11))
    for j in range(n):
        zc = z0 + 0.11 + j * (z1 - z0 - 0.20) / max(1, n - 1)
        A.boite(a + e, b - e, ext(d0 - 0.005), ext(d1 + 0.005), zc - 0.045, zc + 0.045, m, rx=math.radians(38) * sgn)
mn._lames = _lames_legeres

def m_img(nom, chemin, rough=0.88):
    if nom in bpy.data.materials: return bpy.data.materials[nom]
    m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(chemin)
    m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; return m

def photo(s, teinte):
    S = SF[s]
    chemin = R + 'assets/zone24/teintes/%s_%s_%s.png' % (s, S['tex_base'], teinte) if teinte else S['tex']
    if not os.path.exists(chemin): chemin = S['tex']
    return m_img('photo_%s_%s' % (s, teinte or 'orig'), chemin, 0.85)

class Maille:
    """boîtes à faces explicites : face avant (-Y) = 'avant' avec UV uvf(x, z), autres faces = 'autres' ; uvf2(x, y, z)
    donne les UV de toutes les faces s'il est fourni."""
    def __init__(s, nom): s.nom = nom; s.bm = bmesh.new(); s.uv = s.bm.loops.layers.uv.new(); s.mats = []
    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def boite(s, x0, x1, y0, y1, z0, z1, avant, autres, uvf=None, uvf2=None):
        V = {}
        for x in (x0, x1):
            for y in (y0, y1):
                for z in (z0, z1): V[(x, y, z)] = s.bm.verts.new((x, y, z))
        F = [((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)), ((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)),
             ((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)), ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)),
             ((x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)), ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        for k, q in enumerate(F):
            f = s.bm.faces.new([V[p] for p in q]); f.material_index = s.mi(avant if k == 0 else autres)
            for l, p in zip(f.loops, q):
                if uvf2: l[s.uv].uv = uvf2(*p)
                elif k == 0 and uvf: l[s.uv].uv = uvf(p[0], p[2])
                else: l[s.uv].uv = ((p[0] + p[1]) / 4, p[2] / 4)
    def fin(s, M=None):
        me = bpy.data.meshes.new(s.nom); s.bm.to_mesh(me); s.bm.free()
        for m in s.mats: me.materials.append(m)
        o = bpy.data.objects.new(s.nom, me); bpy.context.collection.objects.link(o)
        if M is not None: o.matrix_world = M
        return o

def coupes(S):
    """positions de coupe entre deux travées (aucune baie coupée) : bords de la façade + milieux des trumeaux"""
    iv = sorted((o['x0'] - 0.12, o['x1'] + 0.12) for o in S['ouvertures'])     # (appuis / linteaux débordent de 8 cm)
    fus = []
    for a, b in iv:
        if fus and a <= fus[-1][1]: fus[-1][1] = max(fus[-1][1], b)
        else: fus.append([a, b])
    C = [S['fx0'], S['fx1']] + [(b0 + a1) / 2 for (a0, b0), (a1, b1) in zip(fus, fus[1:]) if a1 - b0 > 0.05]
    return sorted(set(round(c, 4) for c in C))

def nb_rideaux(S, a, b): return sum(1 for o in S['ouvertures'] if o['kind'] == 'rolling' and o['x0'] > a - 0.01 and o['x1'] < b + 0.01)

def ajuster(S, Le, tol=0.10):
    """travées de la façade S enchaînées en boucle (suite contiguë, façade répétée si besoin) et échelle k pour couvrir Le ;
    (2026-11-25, « réduis un peu le nombre de portes de magasin ») pénalité par rideau de boutique au-delà du premier"""
    C = coupes(S); B = [(C[t], C[t + 1]) for t in range(len(C) - 1)]; nb = len(B); best = None
    for t in range(nb):
        tot = 0.0; seq = []
        for m in range(1, nb * 8 + 1):
            jb = (t + m - 1) % nb; seq.append(jb); tot += B[jb][1] - B[jb][0]
            if tot > Le * (1 + tol) + 0.01: break
            k = Le / tot
            if k > 1 + tol: continue
            pieces = []
            for q in seq:
                if pieces and q == pieces[-1][2] + 1: pieces[-1] = (pieces[-1][0], B[q][1], q)
                else: pieces.append((B[q][0], B[q][1], q))
            nr = sum(nb_rideaux(S, a, b) for a, b, _ in pieces)
            sc = abs(math.log(k)) + 0.003 * len(pieces) + 0.03 * max(0, nr - 1)
            if best is None or sc < best[0]: best = (sc, k, [(a, b) for a, b, _ in pieces])
    if best and 1 - tol <= best[1] <= 1 + tol: return best[2], best[1], best[0]
    return None, None, 9.9

def choisir_source(c, P, rnd):
    """la façade v8 qui couvre le mieux toutes les arêtes sur rue de ce coin (au hasard parmi les meilleures)"""
    Ls = [(P[(i + 1) % len(P)] - P[i]).length for i in range(len(P))]
    notes = {}
    for s in sorted(SF):
        n = 0.0
        for L, f in zip(Ls, c['facades']):
            if not f or L < 1.6: continue
            m, k, sc = ajuster(SF[s], L)
            n += sc if m else (1.0 + L / 10)
        notes[s] = n
    b = min(notes.values()); bons = [s for s in sorted(notes) if notes[s] <= b + 0.06]
    return rnd.choice(bons)

def immeuble(c, ax, ay, zb, rnd):
    P = [Vector((x - ax, -(y - ay))) for x, y in c['poly']]; nP = len(P)
    aire = sum(P[i].x * P[(i + 1) % nP].y - P[(i + 1) % nP].x * P[i].y for i in range(nP)) / 2; ccw = aire > 0
    s = choisir_source(c, P, rnd); teinte = rnd.choices(['', 'ocre', 'clair'], [0.5, 0.25, 0.25])[0]; S = SF[s]
    fz0, fz1 = S['fz0'], S['fz1']; fzs = S.get('fz_sol', fz0); H = fz1 - fzs; Ht = H - HT; z0 = c['sol'] - zb   # (fzs : vrai sol de la photo)
    OUV = [dict(o, z0=fzs) if (o['kind'] in ('door', 'rolling') and o['z0'] - fzs < 1.0) else o for o in S['ouvertures']]   # portes / rideaux jusqu'au trottoir
    M_PH = photo(s, teinte); M_TAB = mn.materiau('tableau', S['c_mur'], rough=0.9)
    ct = COTE[s]; M_CO = m_img('cote_' + ct, R + 'assets/immeubles_residence_v6/cotes/%s.jpg' % ct); ASP = CJ[ct]['taille'][0] / CJ[ct]['taille'][1]
    M_PIERRE = mn.materiau('pierre_couvertine', (0.62, 0.58, 0.52), rough=0.8); M_CHAPE = mn.materiau('chape_terrasse', (0.36, 0.34, 0.31), rough=0.95)
    au, av = S['au'], S['av']; uvp = lambda x, z: (au[0] * x + au[1], av[0] * max(z, fz0) + av[1])
    uvc = lambda x, y, z: ((x + y) / (H * ASP), min(max((z - fzs) / H, 0.0), 0.999))
    objs = []; A_ = []
    for i in range(nP):
        p, q = P[i], P[(i + 1) % nP]; L = (q - p).length; e = (q - p) / max(L, 1e-9)
        r = Vector((e.y, -e.x)); nrm = r if ccw else -r
        if e.x * (-nrm.y) - e.y * (-nrm.x) > 0: o, X, deb = p, e, i
        else: o, X, deb = q, -e, (i + 1) % nP
        Y = -nrm; M = Matrix(((X.x, Y.x, 0, o.x), (X.y, Y.y, 0, o.y), (0, 0, 1, z0 - fzs), (0, 0, 0, 1)))   # z de la photo (sol réel au trottoir)
        A_.append(dict(L=L, e=e, M=M, deb=deb, fac=bool(c['facades'][i]) and L >= 0.4))
    def convexe(v):
        ea, eb = A_[v - 1]['e'], A_[v]['e']; return ((ea.x * eb.y - ea.y * eb.x) > 0) == ccw
    def retour(i, v):                                                     # retour de corniche au sommet v de l'arête i
        autre = (i - 1) % nP if v == i else (i + 1) % nP
        return 0.30 if (A_[autre]['fac'] and convexe(v)) else 0.0
    # --- volume : murs mitoyens (côté de planche), terrasse ---
    me = bpy.data.meshes.new('coin_%d_prisme' % c['graine']); bm = bmesh.new(); uvl = bm.loops.layers.uv.new()
    me.materials.append(M_CO); me.materials.append(M_CHAPE)
    bas = [bm.verts.new((p.x, p.y, z0 - 0.6)) for p in P]; haut = [bm.verts.new((p.x, p.y, z0 + Ht)) for p in P]; acc = 0.0
    for i in range(nP):
        j = (i + 1) % nP; L = A_[i]['L']
        if not A_[i]['fac']:
            vs = [bas[i], bas[j], haut[j], haut[i]] if ccw else [bas[j], bas[i], haut[i], haut[j]]
            f = bm.faces.new(vs); f.material_index = 0
            for l in f.loops:
                t = 0.0 if l.vert in (bas[i], haut[i]) else L
                l[uvl].uv = ((acc + t) / (H * ASP), min(max((l.vert.co.z - z0) / H, 0.0), 0.999))
        acc += L
    f = bm.faces.new(haut if ccw else list(reversed(haut))); f.material_index = 1
    for l in f.loops: l[uvl].uv = (l.vert.co.x / 2, l.vert.co.y / 2)
    bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(me.name, me); bpy.context.collection.objects.link(ob); objs.append(ob)
    # --- façades ---
    ext = lambda d: -d
    for i, a in enumerate(A_):
        L = a['L']; v0 = a['deb']; v1 = (i + 1) % nP if v0 == i else i
        r0, r1 = (retour(i, v0), retour(i, v1)) if a['fac'] else (0.0, 0.0)
        Wm = Maille('coin_%d_facade_%d' % (c['graine'], i))
        if not a['fac']:                                                  # acrotère mitoyen (côté de planche) + couvertine
            Wm.boite(0, L, 0, 0.22, fzs + Ht, fz1, M_CO, M_CO, uvf2=uvc)
            Wm.boite(0, L, -0.04, 0.26, fz1, fz1 + 0.08, M_PIERRE, M_PIERRE)
        else:
            morceaux, k, _ = ajuster(S, L) if L >= 1.6 else (None, None, None)
            if morceaux is None and L >= 3.0: morceaux, k, _ = ajuster(S, L, tol=0.16)   # (plutôt qu'un long mur aveugle)
            if morceaux is None:                                          # pan coupé court : enduit de planche + corniches
                Wm.boite(0, L, 0, EP, fzs - 0.6, fz1, M_CO, M_TAB, uvf2=uvc)
                for z in S['corniches']:
                    if z > fz1 - HT - 0.2: continue
                    Wm.boite(-r0, L + r1, -0.30, 0.01, z + 0.06, z + 0.20, M_TAB, M_TAB); Wm.boite(-r0 * 0.75, L + r1 * 0.75, -0.22, 0.01, z - 0.02, z + 0.06, M_TAB, M_TAB)
                Wm.boite(-r0 * 0.2, L + r1 * 0.2, -0.06, 0.28, fz1, fz1 + 0.08, M_PIERRE, M_PIERRE)
            else:
                cur = 0.0
                for km_, (xa, xb) in enumerate(morceaux):
                    Mp = a['M'] @ Matrix.Translation((cur, 0, 0)) @ Matrix.Diagonal((k, 1, 1, 1)) @ Matrix.Translation((-xa, 0, 0))
                    Pm = Maille('coin_%d_f%d_%d' % (c['graine'], i, km_)); Am = mn.Atelier('coin_%d_m%d_%d' % (c['graine'], i, km_))
                    ops = [o for o in OUV if o['x0'] > xa - 0.01 and o['x1'] < xb + 0.01]
                    xs = sorted(set([xa, xb] + [v for o in ops for v in (o['x0'], o['x1'])]))
                    zs = sorted(set([fzs - 0.6, fz1] + [v for o in ops for v in (o['z0'], o['z1'])]))
                    for ix in range(len(xs) - 1):
                        for iz in range(len(zs) - 1):
                            cx, cz = (xs[ix] + xs[ix + 1]) / 2, (zs[iz] + zs[iz + 1]) / 2
                            if any(o['x0'] < cx < o['x1'] and o['z0'] < cz < o['z1'] for o in ops): continue
                            Pm.boite(xs[ix], xs[ix + 1], 0, EP, zs[iz], zs[iz + 1], M_PH, M_TAB, uvf=uvp)
                    for o in ops:                                         # menuiseries de la photo (comme v8)
                        x0_, x1_, oz0, oz1 = o['x0'], o['x1'], o['z0'], o['z1']; cc = tuple(o['c'])
                        if o['kind'] == 'win':
                            mn.fenetre(Am, x0_, x1_, oz0, oz1, ext, -1, etat=o['state'], c_volet=cc, barreaux=o.get('bars', False), verre_x=tuple(o['vx']) if o.get('vx') else None)
                        elif o['kind'] == 'door':
                            mn.porte(Am, x0_, x1_, oz0, oz1, ext, -1, matiere=o.get('mat', 'metal'), c=cc, vitree=o.get('vitree', False))
                        elif o['kind'] == 'rolling': mn.rideau(Am, x0_, x1_, oz0, oz1, ext, -1, c=cc)
                        elif o['kind'] == 'vent': mn.ventelle(Am, x0_, x1_, oz0, oz1, ext, -1)
                    ra = r0 / k if km_ == 0 else 0.0; rb = r1 / k if km_ == len(morceaux) - 1 else 0.0
                    uv3 = lambda x, y, z: uvp(x, z)
                    for z in S['corniches']:                              # corniches (photo, comme v8), retours aux angles saillants
                        if z > fz1 - HT - 0.2: continue
                        Pm.boite(xa - ra, xb + rb, -0.30, 0.01, z + 0.06, z + 0.20, M_PH, M_PH, uvf2=uv3)
                        Pm.boite(xa - ra * 0.75, xb + rb * 0.75, -0.22, 0.01, z - 0.02, z + 0.06, M_PH, M_PH, uvf2=uv3)
                    Pm.boite(xa - ra * 0.2, xb + rb * 0.2, -0.06, 0.28, fz1, fz1 + 0.08, M_PIERRE, M_PIERRE)   # couvertine
                    objs.append(Pm.fin(Mp))
                    if Am.mats: ob = Am.fin(); ob.matrix_world = Mp; objs.append(ob)
                    else: Am.bm.free()
                    cur += (xb - xa) * k
        if Wm.mats: objs.append(Wm.fin(a['M']))
        else: Wm.bm.free()
    # --- cage d'escalier sur la terrasse ---
    cx = sum(p.x for p in P) / nP; cy = sum(p.y for p in P) / nP
    def pip(pt):
        x, y = pt; ins = False
        for i in range(nP):
            (x1, y1), (x2, y2) = P[i], P[(i + 1) % nP]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
        return ins
    if rnd.random() < 0.7 and all(pip((cx + dx, cy + dy)) for dx in (-1.8, 1.8) for dy in (-1.8, 1.8)):
        To = Maille('coin_%d_toit' % c['graine']); zt = z0 + Ht
        To.boite(cx - 1.25, cx + 1.25, cy - 1.25, cy + 1.25, zt, zt + 2.4, M_CO, M_CO, uvf2=lambda x, y, z: ((x + y) / (H * ASP), (z - zt) / H))
        To.boite(cx - 1.35, cx + 1.35, cy - 1.35, cy + 1.35, zt + 2.4, zt + 2.5, M_PIERRE, M_PIERRE); objs.append(To.fin())
    return objs

par_ilot = {}
for c in COINS: par_ilot.setdefault(c['ilot'], []).append(c)
# (textures partagées : peu de fichiers) îlots regroupés en NG secteurs d'ouest en est, à peu près autant d'immeubles chacun
NG = int(os.environ.get('CASA_COINS_GROUPES', '3')); cle = lambda bi: sum(p[0] for c in par_ilot[bi] for p in c['poly']) / sum(len(c['poly']) for c in par_ilot[bi])
ordre = sorted(par_ilot, key=cle); tot = len(COINS); groupes = {}; acc = 0
for bi in ordre:
    g = min(NG - 1, int(acc * NG / max(tot, 1))); groupes.setdefault(g, []).extend(par_ilot[bi]); acc += len(par_ilot[bi])
ancres = {}
for g, cs in sorted(groupes.items()):
    bpy.ops.wm.read_factory_settings(use_empty=True); mn._MATS.clear()
    pts = [p for c in cs for p in c['poly']]; ax = round(sum(p[0] for p in pts) / len(pts), 2); ay = round(sum(p[1] for p in pts) / len(pts), 2)
    zb = round(min(c['sol'] for c in cs), 3); objs = []
    for c in cs: objs += immeuble(c, ax, ay, zb, random.Random(c['graine'] * 7 + 3))
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ob = bpy.context.view_layer.objects.active; ob.name = 'coins_%02d' % g
    for p in ob.data.polygons: p.use_smooth = False
    bpy.ops.export_scene.gltf(filepath=OUT + 'coins_%02d.glb' % g, export_format='GLB', use_selection=False)
    ancres['coins_%02d' % g] = dict(ancre=[ax, ay], sol=zb, n=len(cs), graines=[c['graine'] for c in cs], tris=sum(len(p.vertices) - 2 for p in ob.data.polygons))
    print('COINS secteur', g, len(cs), 'immeubles', ancres['coins_%02d' % g]['tris'], 'triangles')
json.dump(ancres, open(OUT + 'coins_ancres.json', 'w'), indent=1)
print('COINS OK', len(ancres))
