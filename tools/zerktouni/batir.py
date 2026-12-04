"""Zerktouni (2026-11-26) : construit un immeuble d'après sa fiche (tools/zerktouni/fiches/<cle>.py) et les textures
redressées de sa planche (tools/zerktouni/prep.py).
Principe (comme les immeubles v8 que l'utilisateur a trouvés « trop bien faits ») : chaque façade porte la photo de la
planche, redressée ; tout relief (pilastres, loggias en creux, balcons, auvents, corniches) reçoit la MÊME photo projetée à
plat (projection plane de la façade) : de face on retrouve exactement l'image de référence, de biais le relief et les ombres.
Repère : x le long de la façade avant, y vers l'arrière (avant en y = 0, face à -y), z vers le haut, sol = 0 ;
contours au sol dans le sens trigonométrique (extérieur = à droite du sens de parcours).
La fiche définit :
  PLANS    : {nom: dict(tex=nom de texture (défaut = nom), o=(x, y), d=(dx, dy), l=m, z0=m, z1=m)} : la texture couvre
             le plan o + d*[0, l] x [z0, z1] ;
  MURS     : [dict(sol=[(x, y), ...], z0, z1, plans=[nom de plan | None par arête], toit=dict(z=, acrotere=True, mat=))]
  RELIEFS  : {plan: [(u0, z0, u1, z1, profondeur), ...]}  (u en m dans le plan ; profondeur > 0 en saillie, < 0 en creux ;
             appliqués aux arêtes de mur posées sur la ligne du plan ; le dernier rectangle l'emporte)
  DALLES   : [dict(chemin=[(x, y), ...], z, ep, saillie, plan=None, gc=dict(h, style='tubes'|'barreaux'|'plein'))]
  AUVENTS  : [dict(plan, u0, u1, zh, zb, saillie, joue=0.22)]
  OBJETS   : [('boite', x, y, w, d, z, h[, mat]), ('cylindre', x, y, r, z, h[, mat]), ('parabole', x, y, z, az°),
              ('antenne', x, y, z, h), ('cheminee', x, y, z, w, h), ('clim', plan, u, z)]
  COULEURS : {nom: (r, g, b)} (enduit, beton, metal, toit, ... ; enduit relevé sur la texture 'avant' par défaut)
  GARDE_CORPS : [dict(chemin, z, h, style)] ; ECHELLES : {matériau: m par répétition (projection boîte)}
  EXTRA(k) : fonction appelée à la fin avec les fonctions du kit (k['face'], k['face_plan'], k['dalle'], k['boite_axe'], ...)
    blender -b --python tools/zerktouni/batir.py -- <cle>   -> assets/zerktouni/<cle>.glb"""
import bpy, sys, math, os, importlib.util
import numpy as np
R = 'C:/dev/game/'
cle = sys.argv[sys.argv.index('--') + 1]
_sp = importlib.util.spec_from_file_location('fiche', R + 'tools/zerktouni/fiches/%s.py' % cle)
F = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(F)
import glob as _g; DOS = lambda c: 'assets/%s/' % _g.glob('C:/dev/game/assets/*/planches/%s.png' % c)[0].replace(chr(92), '/').split('/')[-3]   # (dossier de la planche : zerktouni, bourgonne...)
TEX = R + DOS(cle) + 'textures/%s/' % cle; OUT = R + DOS(cle) + '%s.glb' % cle
bpy.ops.wm.read_factory_settings(use_empty=True)
PLANS = getattr(F, 'PLANS', {}); RELIEFS = getattr(F, 'RELIEFS', {})

# ---------------------------------------------------------------- matériaux
NOMS = []; MATS = []
def _principled(nom):
    mt = bpy.data.materials.new(nom); mt.use_nodes = True; b = mt.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.88; return mt, b
def _image(nom):
    f = TEX + nom + '.jpg'; im = bpy.data.images.load(f); return im
COUL = dict(beton=(0.62, 0.6, 0.56), metal=(0.09, 0.09, 0.09), toit=(0.58, 0.56, 0.53), toile=(0.85, 0.8, 0.68),
            verre=(0.12, 0.16, 0.2), blanc=(0.85, 0.84, 0.8), parabole=(0.82, 0.82, 0.8))
def _mediane_claire(nom):
    im = _image(nom); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4)[:, :3]
    L = a.mean(1); k = L > np.percentile(L, 55); return tuple(float(v) for v in np.median(a[k], 0))
if 'avant' in getattr(F, 'TEXTURES', {}) and os.path.exists(TEX + 'avant.jpg'):
    e = _mediane_claire('avant'); COUL['enduit'] = e; COUL['beton'] = tuple(c * 0.9 for c in e)
else: COUL['enduit'] = (0.8, 0.76, 0.68)
COUL.update(getattr(F, 'COULEURS', {}))
def mat(nom):
    if nom in NOMS: return NOMS.index(nom)
    mt, b = _principled(nom)
    # Ne charger que les textures déclarées par la fiche courante. Les anciens
    # exports peuvent laisser un .jpg obsolète (ex. un ancien toit photographié)
    # qui masquerait la couleur de matériau prévue pour cette partie du modèle.
    if nom in getattr(F, 'TEXTURES', {}) and os.path.exists(TEX + nom + '.jpg'):
        t = mt.node_tree.nodes.new('ShaderNodeTexImage'); t.image = _image(nom); t.interpolation = 'Linear'
        mt.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    else:
        c = COUL.get(nom, COUL['enduit']); b.inputs['Base Color'].default_value = (*c, 1)
        if nom == 'metal': b.inputs['Metallic'].default_value = 0.6; b.inputs['Roughness'].default_value = 0.5
        if nom == 'verre': b.inputs['Roughness'].default_value = 0.15
    NOMS.append(nom); MATS.append(mt); return len(NOMS) - 1

# ---------------------------------------------------------------- géométrie accumulée
V = []; FA = []; UV = []; FM = []; POSE = {}
ECH = dict(toit=4.0, mur=2.5); ECH.update(getattr(F, 'ECHELLES', {}))      # projection boîte : mètres par répétition de texture
MUR = 'mur' if 'mur' in getattr(F, 'TEXTURES', {}) else 'enduit'          # murs nus (édicules, acrotères) : texture de mur nu si la fiche en donne une
def face(pts, nom_mat, uvs=None, normale=None):
    """pts : liste de (x, y, z) ; uvs : liste de (u, v) ou None (projection boîte 4 m) ; normale voulue : inverse l'ordre si besoin."""
    P = np.array(pts, float)
    if normale is not None:
        n = np.cross(P[1] - P[0], P[2] - P[0])
        if np.linalg.norm(n) < 1e-12 and len(P) > 3: n = np.cross(P[2] - P[0], P[3] - P[0])
        if np.dot(n, normale) < 0:
            P = P[::-1]; uvs = uvs[::-1] if uvs is not None else None
    if uvs is None:
        n = np.cross(P[1] - P[0], P[2] - P[0]); ax = int(np.argmax(np.abs(n)))
        k = ECH.get(nom_mat, 4.0); uvs = [((p[1] if ax == 0 else p[0]) / k, (p[1] if ax == 2 else p[2]) / k) for p in P]
    i0 = len(V); V.extend([tuple(p) for p in P]); FA.append(list(range(i0, i0 + len(P)))); UV.append(list(uvs)); FM.append(mat(nom_mat))

def puv(pl, p):
    """UV de la projection plane du plan pl pour le point p (x, y, z)."""
    q = PLANS[pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d = d / np.linalg.norm(d)
    return (float(np.dot(np.array(p[:2]) - o, d) / q['l']), float((p[2] - q['z0']) / (q['z1'] - q['z0'])))
def ptex(pl): return PLANS[pl].get('tex', pl)
def face_plan(pts, pl, normale):
    if pl is None: face(pts, 'enduit', None, normale)
    else: face(pts, ptex(pl), [puv(pl, p) for p in pts], normale)

def normale_ext(a, b):
    e = np.array(b, float) - np.array(a, float); e /= np.linalg.norm(e); return np.array([e[1], -e[0]])

# ---------------------------------------------------------------- façade en relief (champ de hauteur)
def facade(a, b, z0, z1, pl):
    a = np.array(a, float); b = np.array(b, float); L = np.linalg.norm(b - a); e = (b - a) / L; n2 = normale_ext(a, b)
    n3 = np.array([n2[0], n2[1], 0.0])
    rects = []
    if pl is not None and pl in RELIEFS:
        q = PLANS[pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d)
        sens = 1 if np.dot(e, d) > 0 else -1                           # (2026-11-26) plan dans le sens de l'arête ou à rebours
        if abs(e[0] * d[1] - e[1] * d[0]) < 0.02 and abs(np.dot(a - o, np.array([d[1], -d[0]]))) < 0.08:
            s0 = float(np.dot(a - o, d)); POSE.setdefault(pl, []).append((s0, s0 + L, z0, z1, sens) if sens > 0 else (s0 - L, s0, z0, z1, sens))
            for r_ in RELIEFS[pl]:
                (u0, za, u1, zb, p), kd = r_[:5], (r_[5] if len(r_) > 5 else '')
                if sens > 0: sa, sb = max(0.0, u0 - s0), min(L, u1 - s0)
                else: sa, sb = max(0.0, s0 - u1), min(L, s0 - u0)
                za, zb = max(z0, za), min(z1, zb)
                if sb - sa > 1e-3 and zb - za > 1e-3: rects.append((sa, za, sb, zb, p, kd))
    S = sorted(set([0.0, L] + [r[0] for r in rects] + [r[2] for r in rects])); Z = sorted(set([z0, z1] + [r[1] for r in rects] + [r[3] for r in rects]))
    S = [s for i, s in enumerate(S) if i == 0 or s - S[i - 1] > 1e-4]; Z = [z for i, z in enumerate(Z) if i == 0 or z - Z[i - 1] > 1e-4]
    ns, nz = len(S) - 1, len(Z) - 1; D = np.zeros((ns, nz)); K = np.zeros((ns, nz), bool)
    for (sa, za, sb, zb, p, kd) in rects:
        for i in range(ns):
            if not (S[i] >= sa - 1e-6 and S[i + 1] <= sb + 1e-6): continue
            for j in range(nz):
                if Z[j] >= za - 1e-6 and Z[j + 1] <= zb + 1e-6: D[i, j] = p; K[i, j] = (kd == 'f')
    def face_t(pts, pl_, nv, t):                                       # tableaux des baies : enduit peint (pas de photo étirée)
        if t: face(pts, 'tableau', None, nv)
        else: face_plan(pts, pl_, nv)
    P = lambda s, z, dp: (*(a + e * s + n2 * dp), z)
    # cellules (on fusionne les cellules voisines de même profondeur le long de z pour alléger)
    for i in range(ns):
        j = 0
        while j < nz:
            k = j
            while k + 1 < nz and D[i, k + 1] == D[i, j]: k += 1
            dp = D[i, j]; face_plan([P(S[i], Z[j], dp), P(S[i + 1], Z[j], dp), P(S[i + 1], Z[k + 1], dp), P(S[i], Z[k + 1], dp)], pl, n3)
            j = k + 1
    # raccords verticaux (entre colonnes, et aux deux bouts : profondeur 0 au-delà)
    for i in range(ns + 1):
        for j in range(nz):
            g = D[i - 1, j] if i > 0 else 0.0; dr = D[i, j] if i < ns else 0.0
            if abs(g - dr) < 1e-6: continue
            s = S[i]; nv = -e if g < dr else e                       # vers le côté le moins profond
            t = (i > 0 and K[i - 1, j]) or (i < ns and K[i, j])
            face_t([P(s, Z[j], g), P(s, Z[j], dr), P(s, Z[j + 1], dr), P(s, Z[j + 1], g)], pl, np.array([nv[0], nv[1], 0.0]), t)
    # raccords horizontaux (dessus / dessous des saillies)
    for i in range(ns):
        for j in range(nz + 1):
            bas = D[i, j - 1] if j > 0 else 0.0; haut = D[i, j] if j < nz else 0.0
            if abs(bas - haut) < 1e-6: continue
            z = Z[j]; nv = np.array([0, 0, 1.0]) if haut < bas else np.array([0, 0, -1.0])
            t = (j > 0 and K[i, j - 1]) or (j < nz and K[i, j])
            face_t([P(S[i], z, bas), P(S[i + 1], z, bas), P(S[i + 1], z, haut), P(S[i], z, haut)], pl, nv, t)

def decaler(pts, dist, ferme=True):
    """Décale un contour / chemin de dist vers l'extérieur (à droite du sens de parcours), angles en onglet."""
    P = np.array(pts, float); n = len(P); Q = []
    for k in range(n):
        if ferme or 0 < k < n - 1:
            a = P[k - 1] if (k > 0 or ferme) else P[k]; c = P[(k + 1) % n] if (k < n - 1 or ferme) else P[k]
            n1 = normale_ext(a, P[k]); n2 = normale_ext(P[k], c); m = n1 + n2; m /= np.linalg.norm(m)
            Q.append(P[k] + m * dist / max(0.25, np.dot(m, n1)))
        else:
            Q.append(P[k] + (normale_ext(P[0], P[1]) if k == 0 else normale_ext(P[-2], P[-1])) * dist)
    return Q

def mur(sol, z0, z1, plans, toit=None):
    n = len(sol)
    for i in range(n):
        facade(sol[i], sol[(i + 1) % n], z0, z1, plans[i] if plans else None)
    if toit:
        zt = toit.get('z', z1); mt = toit.get('mat', 'toit')
        if toit.get('acrotere', True) and z1 - zt > 0.05:
            I = decaler(sol, -0.22)
            face([(*p, zt) for p in I][::-1], mt, None, np.array([0, 0, 1.0]))
            for i in range(n):
                a, b = I[i], I[(i + 1) % n]; nn = -normale_ext(a, b)
                face([(*a, zt), (*b, zt), (*b, z1), (*a, z1)], MUR, None, np.array([nn[0], nn[1], 0]))
                A, B = sol[i], sol[(i + 1) % n]
                face([(*A, z1), (*B, z1), (*b, z1), (*a, z1)], 'beton', None, np.array([0, 0, 1.0]))
        else:
            face([(*p, z1) for p in sol][::-1], mt, None, np.array([0, 0, 1.0]))

def boite_axe(p0, p1, zb, zh, w, nom='metal', w2=None):
    """Barre / boîte de section w (largeur) entre deux points au sol, de zb à zh."""
    p0 = np.array(p0, float); p1 = np.array(p1, float); L = np.linalg.norm(p1 - p0)
    if L < 1e-4: return
    e = (p1 - p0) / L; n = np.array([e[1], -e[0]]) * (w2 if w2 else w) / 2; t = e * 0
    c = [p0 + n, p1 + n, p1 - n, p0 - n]
    for k in range(4):
        a, b = c[k], c[(k + 1) % 4]; m = (a + b) / 2 - (p0 + p1) / 2; nn = np.array([m[0], m[1], 0.0])
        face([(*a, zb), (*b, zb), (*b, zh), (*a, zh)], nom, None, nn)
    face([(*p, zh) for p in c], nom, None, np.array([0, 0, 1.0])); face([(*p, zb) for p in c], nom, None, np.array([0, 0, -1.0]))

def garde_corps(chemin, z, h, style='tubes'):
    P = [np.array(p, float) for p in chemin]
    for k in range(len(P) - 1):
        a, b = P[k], P[k + 1]; L = np.linalg.norm(b - a)
        if L < 1e-3: continue
        e = (b - a) / L
        if style == 'plein':
            continue
        boite_axe(a, b, z + h - 0.05, z + h, 0.05)                                   # main courante
        if style == 'barreaux':
            boite_axe(a, b, z + 0.06, z + 0.1, 0.03)
            m = max(1, int(L / 0.12))
            for t in range(m + 1): q = a + e * L * t / m; boite_axe(q - e * 0.009, q + e * 0.009, z + 0.1, z + h - 0.05, 0.018)
        else:
            for f in (0.33, 0.66): boite_axe(a, b, z + h * f - 0.015, z + h * f + 0.015, 0.025)
            m = max(1, int(math.ceil(L / 1.5)))
            for t in range(m + 1): q = a + e * L * t / m; boite_axe(q - e * 0.02, q + e * 0.02, z, z + h, 0.04)

def dalle(chemin, z, ep, saillie, plan=None, gc=None, ferme=False):
    P = [np.array(p, float) for p in chemin]; Q = decaler(chemin, saillie, ferme=ferme); n = len(P); up = np.array([0, 0, 1.0])
    rng = range(n) if ferme else range(n - 1)
    for k in rng:
        a, b, c, d = P[k], P[(k + 1) % n], Q[(k + 1) % n], Q[k]
        face([(*a, z), (*b, z), (*c, z), (*d, z)], 'beton', None, up)
        face([(*a, z - ep), (*b, z - ep), (*c, z - ep), (*d, z - ep)], 'beton', None, -up)
        nn = normale_ext(d, c); face_plan([(*d, z - ep), (*c, z - ep), (*c, z), (*d, z)], plan, np.array([nn[0], nn[1], 0]))
    if not ferme:
        for (a, d, sg) in ((P[0], Q[0], -1), (P[-1], Q[-1], 1)):
            e = (P[1] - P[0]) if sg < 0 else (P[-1] - P[-2]); e = e / np.linalg.norm(e) * sg
            face_plan([(*a, z - ep), (*d, z - ep), (*d, z), (*a, z)], plan, np.array([e[0], e[1], 0]))
    if gc:
        I = decaler(chemin, saillie - 0.05, ferme=ferme)
        garde_corps(I + ([I[0]] if ferme else []), z, gc.get('h', 0.95), gc.get('style', 'tubes'))

def auvent(plan, u0, u1, zh, zb, saillie, joue=0.22):
    q = PLANS[plan]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
    A, B = o + d * u0, o + d * u1; Ao, Bo = A + n * saillie, B + n * saillie
    nh = np.array([n[0], n[1], 1.0 / max(0.2, (zh - zb) / saillie)])
    face_plan([(*A, zh), (*B, zh), (*Bo, zb), (*Ao, zb)], plan, nh)
    face([(*A, zh - 0.015), (*B, zh - 0.015), (*Bo, zb - 0.015), (*Ao, zb - 0.015)], 'toile', None, -nh)
    face_plan([(*Ao, zb - joue), (*Bo, zb - joue), (*Bo, zb), (*Ao, zb)], plan, np.array([n[0], n[1], 0]))
    for (P0, P1, sg) in ((A, Ao, -1), (B, Bo, 1)):
        face_plan([(*P0, zh), (*P1, zb), (*P1, zb - joue)], plan, np.array([d[0] * sg, d[1] * sg, 0]))

def cylindre(x, y, r, z, h, nom='blanc', seg=14):
    c = [(x + r * math.cos(2 * math.pi * k / seg), y + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    for k in range(seg):
        a, b = c[k], c[(k + 1) % seg]; m = ((a[0] + b[0]) / 2 - x, (a[1] + b[1]) / 2 - y)
        face([(*a, z), (*b, z), (*b, z + h), (*a, z + h)], nom, None, np.array([m[0], m[1], 0]))
    face([(*p, z + h) for p in c], nom, None, np.array([0, 0, 1.0]))

def objets():
    for o in getattr(F, 'OBJETS', []):
        t = o[0]
        if t == 'boite':
            x, y, w, d, z, h = o[1:7]; nm = o[7] if len(o) > 7 else MUR
            boite_axe((x, y + d / 2), (x + w, y + d / 2), z, z + h, d, nm)
        elif t == 'cylindre': cylindre(*o[1:6], *(o[6:7] or ['blanc']))
        elif t == 'cheminee':
            x, y, z, w, h = o[1:6]; boite_axe((x, y + w / 2), (x + w, y + w / 2), z, z + h, w, MUR)
            boite_axe((x - 0.06, y + w / 2), (x + w + 0.06, y + w / 2), z + h, z + h + 0.08, w + 0.12, 'beton')
        elif t == 'parabole':
            x, y, z, az = o[1:5]; a = math.radians(az); dd = np.array([math.sin(a), -math.cos(a)])
            boite_axe((x, y), (x + 0.04, y), z, z + 1.0, 0.04, 'metal')
            c = np.array([x, y]) + dd * 0.1; r = 0.42; seg = 12; up = np.array([0, 0, 1.0]); dn = np.array([dd[0], dd[1], 0.35]); dn /= np.linalg.norm(dn)
            u = np.cross(dn, up); u /= np.linalg.norm(u); v = np.cross(u, dn)
            C = np.array([c[0], c[1], z + 1.05]); pts = [C + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * r for k in range(seg)]
            face(pts, 'parabole', None, dn); face(pts, 'parabole', None, -dn)
        elif t == 'antenne':
            x, y, z, h = o[1:5]; boite_axe((x - 0.025, y), (x + 0.025, y), z, z + h, 0.05, 'metal')
            for k, f in enumerate((0.55, 0.72, 0.88)):
                L = 1.2 - 0.3 * k; boite_axe((x - L / 2, y), (x + L / 2, y), z + h * f, z + h * f + 0.03, 0.03, 'metal')
        elif t == 'clim':
            pl, u, z = o[1:4]; q = PLANS[pl]; oo = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
            p = oo + d * u + n * 0.18; boite_axe(p - d * 0.4, p + d * 0.4, z, z + 0.55, 0.3, 'blanc')

# ---------------------------------------------------------------- ouvertures (2026-11-26, « de vraies fenêtres »)
# OUVERTURES = {plan: dict(auto=True (détection tools/zerktouni/ouvertures.py -> <tex>.ouv.json), zmin, zmax, umin, umax,
#   exclure=[(u0, z0, u1, z1) : zones sans fenêtre auto], ajouter=[dict(u0, z0, u1, z1, etat='vitre'|'roulant'|'volets',
#   volet=part fermée en haut, c_volet=(r, g, b))], profondeur=0.30, appui=True, cadre=(r, g, b) | None, barreaux=False)}
# Chaque baie est creusée dans le relief (tableaux en enduit peint) et reçoit une menuiserie modélisée
# (tools/menuiseries : dormant, vitrage brillant, petits bois, appui et linteau en pierre ; volet roulant à lames).
import json as _json
sys.path.insert(0, R + 'tools/menuiseries'); import menuiseries as mn
COUL.setdefault('tableau', tuple(c * 0.93 for c in COUL['enduit']))
OUVS = []
def _prof(pl, u, z):
    p = 0.0
    for r_ in RELIEFS.get(pl, []):
        if r_[0] <= u <= r_[2] and r_[1] <= z <= r_[3]: p = r_[4]
    return p
for pl, cfg in getattr(F, 'OUVERTURES', {}).items():
    q = PLANS[pl]; tx = q.get('tex', pl); L_ = q['l']; za_, zb_ = q['z0'], q['z1']; lst = []
    if cfg.get('auto', True) and os.path.exists(TEX + tx + '.ouv.json'):
        for o in _json.load(open(TEX + tx + '.ouv.json')):
            o = dict(o); o.update(u0=o['u0'] * L_, u1=o['u1'] * L_, z0=za_ + o['v0'] * (zb_ - za_), z1=za_ + o['v1'] * (zb_ - za_)); lst.append(o)
    def garde(o, cfg=cfg):
        uc, zc = (o['u0'] + o['u1']) / 2, (o['z0'] + o['z1']) / 2
        if not (cfg.get('zmin', -1e9) <= zc <= cfg.get('zmax', 1e9) and cfg.get('umin', -1e9) <= uc <= cfg.get('umax', 1e9)): return False
        return not any(a <= uc <= b and c <= zc <= d for (a, c, b, d) in cfg.get('exclure', []))
    lst = [o for o in lst if garde(o)]
    for o in cfg.get('ajouter', []):
        o2 = dict(etat='vitre', volet=0.0); o2.update(o); lst.append(o2)
    P_ = cfg.get('profondeur', 0.30)
    for o in lst:
        base = _prof(pl, (o['u0'] + o['u1']) / 2, (o['z0'] + o['z1']) / 2)
        RELIEFS.setdefault(pl, []).append((o['u0'], o['z0'], o['u1'], o['z1'], base - P_, 'f'))
        OUVS.append((pl, o, base, cfg))

def roulant(A, x0, x1, z0, z1, ext, frac, c):
    # volet roulant : lames horizontales ondulées sur la part haute frac de la baie, lame finale, glissières
    m = mn.materiau('volet_roulant', mn.sature(c), rough=0.55); mf = mn.materiau('volet_roulant', mn.eclaircir(mn.sature(c), 0.8), rough=0.6)
    zb = z1 - frac * (z1 - z0); n = max(2, int((z1 - zb) / 0.055))
    for j in range(n):
        za = zb + j * (z1 - zb) / n; zc = za + (z1 - zb) / n; d = -0.045 if j % 2 else -0.055
        A.boite(x0 + 0.05, x1 - 0.05, ext(d + 0.008), ext(d - 0.008), za, zc, m if j % 2 else mf)
    A.boite(x0 + 0.05, x1 - 0.05, ext(-0.035), ext(-0.07), zb, zb + 0.04, mf)
    for (a, b) in ((x0 + 0.02, x0 + 0.06), (x1 - 0.06, x1 - 0.02)): A.boite(a, b, ext(-0.03), ext(-0.08), z0, z1, mf)

def menuiseries():
    par_plan = {}
    for (pl, o, base, cfg) in OUVS:
        uc, zc = (o['u0'] + o['u1']) / 2, (o['z0'] + o['z1']) / 2
        sn = [sg for (a, b, c, d, sg) in POSE.get(pl, []) if a - 1e-3 <= uc <= b + 1e-3 and c <= zc <= d]
        if not sn: continue                                            # pas de mur sur ce plan ici
        par_plan.setdefault((pl, sn[0]), []).append((o, base, cfg))
    from mathutils import Matrix
    # (2026-11-26) fenêtres réellement posées, par texture (contrôle : tools/zerktouni/controle_fenetres.py)
    poses = {}
    for (pl, sg), lst in par_plan.items():
        q = PLANS[pl]; tx = q.get('tex', pl)
        for (o, base, cfg) in lst:
            poses.setdefault(tx, []).append(dict(plan=pl, u0=o['u0'] / q['l'], u1=o['u1'] / q['l'], v0=(o['z0'] - q['z0']) / (q['z1'] - q['z0']),
                                                 v1=(o['z1'] - q['z0']) / (q['z1'] - q['z0']), etat=o.get('etat', 'vitre'), volet=o.get('volet', 0)))
    _json.dump(poses, open(TEX + '_fenetres_posees.json', 'w'))
    for (pl, sg), lst in par_plan.items():
        q = PLANS[pl]; d = np.array(q['d'], float); d /= np.linalg.norm(d); nn = np.array([d[1], -d[0]]); oo = np.array(q['o'], float)
        A = mn.Atelier('menuiseries_%s%s' % (pl, '' if sg > 0 else '_r'))
        for (o, base, cfg) in lst:
            ext = (lambda b_: (lambda dd: -(b_ + dd)))(base); z0, z1 = o['z0'], o['z1']
            x0, x1 = (o['u0'], o['u1']) if sg > 0 else (-o['u1'], -o['u0'])   # (plan à rebours : repère retourné, x = -u)
            cad = cfg.get('cadre'); et = o.get('etat', 'vitre')
            if et == 'volets':
                mn.fenetre(A, x0, x1, z0, z1, ext, -1, etat='closed', c_volet=tuple(o.get('c_volet', (0.45, 0.3, 0.2))), c_cadre=cad, barreaux=cfg.get('barreaux', False), appui=cfg.get('appui', True))
                continue
            mn.fenetre(A, x0, x1, z0, z1, ext, -1, etat='glass', c_cadre=cad, barreaux=cfg.get('barreaux', False), appui=cfg.get('appui', True))
            if et == 'roulant' and o.get('volet', 0) > 0.05:
                roulant(A, x0, x1, z0, z1, ext, min(1.0, o['volet']), tuple(o.get('c_volet', (0.6, 0.58, 0.55))))
        ob = A.fin()
        if sg > 0: M = Matrix(((d[0], -nn[0], 0, oo[0]), (d[1], -nn[1], 0, oo[1]), (0, 0, 1, 0), (0, 0, 0, 1)))
        else: M = Matrix(((-d[0], nn[0], 0, oo[0]), (-d[1], nn[1], 0, oo[1]), (0, 0, 1, 0), (0, 0, 0, 1)))
        ob.data.transform(M); ob.data.update()
        print('MENUISERIES', pl, len(lst))

# ---------------------------------------------------------------- construction
for m_ in getattr(F, 'MURS', []): mur(m_['sol'], m_['z0'], m_['z1'], m_.get('plans'), m_.get('toit'))
menuiseries()
for d_ in getattr(F, 'DALLES', []): dalle(d_['chemin'], d_['z'], d_['ep'], d_['saillie'], d_.get('plan'), d_.get('gc'), d_.get('ferme', False))
for g_ in getattr(F, 'GARDE_CORPS', []): garde_corps(g_['chemin'], g_['z'], g_.get('h', 0.95), g_.get('style', 'tubes'))
for a_ in getattr(F, 'AUVENTS', []): auvent(a_['plan'], a_['u0'], a_['u1'], a_['zh'], a_['zb'], a_['saillie'], a_.get('joue', 0.22))
objets()
if hasattr(F, 'EXTRA'): F.EXTRA(globals())          # éléments propres à un immeuble (fonctions du kit passées en dictionnaire)
me = bpy.data.meshes.new(cle); me.from_pydata(V, [], FA); me.update()
for mt in MATS: me.materials.append(mt)
uvl = me.uv_layers.new(name='UVMap')
for p, uvs, mi in zip(me.polygons, UV, FM):
    p.material_index = mi
    for li, uv in zip(p.loop_indices, uvs): uvl.data[li].uv = uv
ob = bpy.data.objects.new(cle, me); bpy.context.scene.collection.objects.link(ob)
for p in me.polygons: p.use_smooth = False
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=90)
print('IMMEUBLE', cle, len(me.polygons), 'faces', len(NOMS), 'matériaux ->', OUT)
