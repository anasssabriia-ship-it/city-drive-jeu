"""Zone #24 : rangées d'immeubles le long des rues (2026-11-25 ; choix de l'utilisateur : « en rangées le long des rues »,
« jouer sur les couleurs et les hauteurs pour que les quartiers ne se ressemblent pas »).
  - îlots = zone #24 (comparaisons/zone24_20261125/zone24.json, tracée sur la capture de l'utilisateur) moins chaussées et
    trottoirs des tuiles ;
  - sur chaque bord d'îlot de plus de 7 m : modules (assets/zone24/modules/modules.json) collés les uns aux autres, façade
    à 0,3 m en retrait du bord, tournée vers la rue ; largeur ajustée (x 0,9..1,12) pour fermer la rangée ; profondeur réduite
    si l'îlot est étroit ; hauteur x 0,9..1,2 avec une tendance par îlot ; chaque îlot a sa palette (dominante rose, v7, mixte) ;
    grands modules (rangée de façades, appartement, bloc de rue) seulement sur les longs bords ; pas de chevauchement (> 10 %).
  - sortie : assets/zone24/placements.json (module, matrice du manifeste = glTF ligne, bornes), emprises (GeoJSON) et plan
    de contrôle comparaisons/zone24_20261125/plan_rangees.png.
    python tools/zone24/implanter.py [zone.json] [dossier_sortie]   (défaut : zone #24 -> assets/zone24 ; même méthode
    pour les autres quartiers : un JSON {"pts": contour en m du jeu, "vider": GeoJSON facultatif, "exclure": [[x, y, r], ...]})
(2026-11-25) angles : les rangées vont jusqu'au coin ; en cas de chevauchement on avance de 1 m au lieu de sauter tout un
immeuble, la rangée suivante s'arrête donc contre l'immeuble d'angle (plus de grands trous aux coins)."""
from pathlib import Path
import json, sys, math, random
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, mapping
from shapely.affinity import rotate
from scipy.spatial import cKDTree
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/grand_chantier')); from glb_outils import GLB
EX = J / 'export_unreal'; man = json.loads((EX / 'manifeste.json').read_text())
ZF = Path(sys.argv[1]) if len(sys.argv) > 1 else J / 'comparaisons/zone24_20261125/zone24.json'
SORTIE = Path(sys.argv[2]) if len(sys.argv) > 2 else J / 'assets/zone24'
_z = json.load(open(ZF)); Z0 = Polygon(_z['pts']).buffer(0)
from shapely.geometry import shape as _shape
Z = Z0.union(_shape(_z['ajout'])) if 'ajout' in _z else Z0                  # (2026-11-25) îlots ajoutés au nord-ouest
EXCL_POLY = _shape(_z['exclure_poly']) if 'exclure_poly' in _z else None     # (immeubles de la corniche gardés)
EXCL = [Point(*_z['chateau_eau']).buffer(7)] if 'chateau_eau' in _z else []
EXCL += [Point(x, y).buffer(r) for x, y, r in _z.get('exclure', [])]
CAT = json.load(open(Path(__import__('os').environ.get('CASA_MODULES', str(J / 'assets/zone24/modules'))) / 'modules.json'))   # (CASA_MODULES : essai d'un autre catalogue)
rnd = random.Random(24)
EXCLUS = set()                                                          # (2026-11-25 : la liste vient de modules.py, faite d'après le choix de l'utilisateur)
GRANDS = {'facades_rue', 'appartement_urbain', 'bloc_rue'}
GRANDS_PROFONDS = {'appartement_urbain'}                                # (29 m de profondeur : îlot assez profond seulement)
SZ_MIN = 0.7                                                            # (profondeur jamais réduite sous x 0,7 : murs latéraux pas écrasés)
mods = {k: v for k, v in CAT.items() if k not in EXCLUS and 'angle' not in v}   # (variantes d'angle choisies à part)
ANGLE_KO = {'rose_01', 'rose_02'}                                        # (avancée d'étages : façade d'angle étirée)
famille = lambda k: 'rose' if k.startswith('rose_') else 'v7' if k.startswith('v7_') else 'grand' if k.replace('_angle_g', '').replace('_angle_d', '') in GRANDS else 'ia'
PALETTES = {'rose': {'rose': 6, 'v7': 1, 'ia': 1, 'grand': 1}, 'v7': {'rose': 1, 'v7': 6, 'ia': 1, 'grand': 1}, 'mixte': {'rose': 3, 'v7': 3, 'ia': 2, 'grand': 1},
            'ia': {'rose': 2, 'v7': 2, 'ia': 4, 'grand': 1}, 'droite': {'v7': 1.0, 'grand': 0.06}}   # (2026-11-25) rue droite : immeubles v7
if __import__('os').environ.get('CASA_PALETTES'):                     # (2026-12-04, Zerktouni ouest : mélange imposé)
    PALETTES = json.loads(__import__('os').environ['CASA_PALETTES'])

# --- tuiles : chaussées + trottoirs, hauteurs des trottoirs ---
routes, trott, TP = [], [], []
for t in man['tuiles']:
    b = t['bornes']
    if not shapely.box(b[0], b[2], b[1], b[3]).intersects(Z.buffer(30)): continue
    o = np.array(t['origine'], float)
    for node, prim, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        n = node.lower(); P = np.asarray(P, float) + o; I = np.asarray(ids).reshape(-1, 3); I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2])]
        if not len(I): continue
        c = P[I].mean(1); m = shapely.contains_xy(Z.buffer(30), c[:, 0], c[:, 2])
        if not m.any(): continue
        if 'roads_' in n: routes += [Polygon(P[x][:, [0, 2]]) for x in I[m]]
        elif n.startswith('sidewalk'):
            top = I[m][np.all(P[I[m]][:, :, 1] > P[:, 1].max() - 0.01, 1)]
            trott += [Polygon(P[x][:, [0, 2]]) for x in top]; TP.append(P[np.unique(top)])
RS = shapely.union_all([g for g in routes + trott if g.is_valid and g.area > 1e-4]).buffer(0.25)
TP = np.vstack(TP); kd = cKDTree(TP[:, [0, 2]])
ilots_b = Z.buffer(-1.0).difference(RS)
for e in EXCL: ilots_b = ilots_b.difference(e)
if EXCL_POLY is not None: ilots_b = ilots_b.difference(EXCL_POLY)
ilots_b = [g for g in getattr(ilots_b, 'geoms', [ilots_b]) if g.geom_type == 'Polygon' and g.area > 150]
VRAIS = [g.buffer(0) for g in ilots_b]                                   # (2026-11-25) bord réel des trottoirs : contrôles, coins
ilots = [g.simplify(2.5) for g in ilots_b]                               # bords droits (rangées)
shapely.prepare(RS)
print('ILOTS', len(ilots), 'aire %.0f m2' % sum(g.area for g in ilots))

def profondeur_dispo(p, inw, poly):
    L = LineString([p + inw * 0.05, p + inw * 45]); x = L.intersection(poly)
    if x.is_empty: return 0
    g = min(getattr(x, 'geoms', [x]), key=lambda s: Point(p).distance(s))
    return Point(p).distance(Point(g.coords[-1])) if g.geom_type == 'LineString' else 0

def bord_reel(P, nrm, vrai):
    """(2026-11-25, « l'immeuble est trop avancé, il faut laisser de l'espace pour les piétons ») : où est le VRAI bord de
    l'îlot (trottoir) le long de la normale, en m depuis le point P du bord simplifié (+ = côté rue)."""
    x = LineString([P - nrm * 4, P + nrm * 4]).intersection(vrai.exterior)
    if x.is_empty: return 0.0
    pts = [np.array(c) for g in getattr(x, 'geoms', [x]) for c in g.coords]
    return min((float(np.dot(q - P, nrm)) for q in pts), key=abs)

ETROIT = 13.0                                                            # (2026-11-25, zone #29/#30 : ruelles parallèles) îlot plus étroit
SZ_MIN_ETROIT = 0.3                                                     # (2026-11-26) îlot étroit entre deux rues : rangées DOS À DOS (façade sur
# chaque rue, jamais un arrière sur une ruelle), profondeur réduite jusqu'à x 0,3 (murs latéraux cachés par les voisins / les angles)
LC, DC, RETRAIT_COIN = 8.0, 10.0, 0.6                                    # coins : réserve le long des rues, profondeur, retrait
poses, emprises, occup, coins_out, fps_mod = [], [], [], [], []
for bi, (poly, vrai) in enumerate(zip(ilots, VRAIS)):
    pal = rnd.choice(['rose', 'v7', 'mixte', 'ia']); bias = rnd.uniform(0.92, 1.15); gp_ilot = False
    ring = np.array(poly.exterior.coords)[:-1]; nE = len(ring)
    sens = 1 if Polygon(ring).exterior.is_ccw else -1
    E = []
    for k in range(nE):
        a, b = ring[k], ring[(k + 1) % nE]; L = float(np.linalg.norm(b - a)); e = (b - a) / max(L, 1e-9)
        inw = np.array([-e[1], e[0]]) * sens                              # vers l'intérieur de l'îlot
        if not poly.contains(Point(*(a + b) / 2 + inw * 0.5)): inw = -inw
        mid = (a + b) / 2
        rue = any(RS.contains(Point(*(mid - inw * r))) for r in (2.0, 3.5, 5.0))   # bord avec une rue devant (pas la limite de zone)
        E.append(dict(k=k, a=a, b=b, L=L, e=e, inw=inw, n=-inw, rue=rue))
    longs = [k for k in range(nE) if E[k]['L'] >= 8 and E[k]['rue']]   # (2026-11-25) pas de petits segments : rangées droites
    # (2026-11-25, « essaye de gérer les coins, tu peux générer des immeubles qui ont la même forme du coin ») : entre deux
    # bords de rangée qui se suivent (pan coupé / arrondi éventuel entre les deux), un IMMEUBLE D'ANGLE sur mesure
    coins = []
    for idx, i in enumerate(longs):
        j = longs[(idx + 1) % len(longs)]
        if j == i: continue
        ch = []; k = (i + 1) % nE
        while k != j: ch.append(k); k = (k + 1) % nE
        if any(not E[c]['rue'] for c in ch) or sum(E[c]['L'] for c in ch) > 25: continue
        ei, ej = E[i]['e'], E[j]['e']; cr = float(ei[0] * ej[1] - ei[1] * ej[0])
        ang = math.degrees(math.atan2(abs(cr), float(np.dot(ei, ej))))
        if ang < 3 and not ch: continue                                  # bords alignés : la rangée continue
        coins.append(dict(i=i, j=j, ch=ch, convexe=cr * sens > 0, ang=ang))
    l_deb, l_fin = {}, {}
    for c in coins: l_fin[c['i']] = min(LC, 0.4 * E[c['i']]['L']); l_deb[c['j']] = min(LC, 0.4 * E[c['j']]['L'])
    bornes_rangee = {}
    for Ed in sorted([E[k] for k in longs], key=lambda x: -x['L']):
        k, L, a, b, inw, n = Ed['k'], Ed['L'], Ed['a'], Ed['b'], Ed['inw'], Ed['n']
        d = np.array([n[1], -n[0]])                                      # repère du module : x = d, façade vers n
        depuis_a = float(np.dot(b - a, d)) > 0; a2 = a if depuis_a else b
        r_deb, r_fin = l_deb.get(k, 0.3), l_fin.get(k, 0.3)
        s, fin = (r_deb, L - r_fin) if depuis_a else (r_fin, L - r_deb)
        prec = None; refus = set(GRANDS_PROFONDS) if gp_ilot else set(); s_prem = s_dern = None
        pal_e = 'droite' if L >= 30 else pal                             # (2026-11-25) rue droite = rangée d'immeubles v7 (« comme ça »)
        def p0_aligne(s_, w_, av):
            tb = min(bord_reel(a2 + d * (s_ + w_ * f), n, vrai) for f in (0.06, 0.5, 0.94))
            return a2 + d * s_ + n * (float(np.clip(tb, -2.5, 2.5)) - 0.3 - av)   # façade à 0,3 m du VRAI bord (+ saillie)
        while fin - s >= 4.0:
            reste = fin - s
            # (2026-11-25, « des murs élastiqués ») : largeur x 0,97..1,03 en cours de rangée, x 0,92..1,08 au plus pour fermer la
            # rangée avec le module ou la PAIRE de modules dont la largeur tombe juste ; pas d'étirement en hauteur ; s'il y a un
            # immeuble d'angle au bout, il prend le reste (pas de module forcé)
            TOL = 0.08; W = {k_: v['largeur'] for k_, v in mods.items() if k_ not in GRANDS}; sx_force = None
            PW = lambda k_: PALETTES[pal_e].get(famille(k_), 0)
            angle_au_bout = (l_fin if depuis_a else l_deb).get(k) is not None
            if reste < 26:
                fit = [k_ for k_ in W if 1 - TOL <= reste / W[k_] <= 1 + TOL]
                if fit:
                    poids = {k_: PW(k_) for k_ in fit if k_ != prec and PW(k_) > 0} or {k_: 1 for k_ in fit}
                else:
                    paires = [(k1, k2) for k1 in W for k2 in W if 1 - TOL <= reste / (W[k1] + W[k2]) <= 1 + TOL and k1 != prec]
                    pp = [q for q in paires if PW(q[0]) > 0 and PW(q[1]) > 0] or paires
                    if pp:
                        k1, k2 = rnd.choice(pp); poids = {k1: 1}; sx_force = reste / (W[k1] + W[k2])
                    elif angle_au_bout:
                        break                                            # (l'immeuble d'angle prendra le reste)
                    else:
                        fit = [k_ for k_ in W if 0.85 <= reste / W[k_] <= 1.15]      # dernier recours (rare)
                        poids = {k_: 1 for k_ in fit}
            else:
                petit = min(W.values()) * (1 - TOL)
                poids = {k_: PW(k_) for k_ in mods if (k_ not in GRANDS or L > 45) and k_ != prec and PW(k_) > 0
                         and mods[k_]['largeur'] * 1.03 <= reste and not (0.3 < reste - mods[k_]['largeur'] < petit)}
            # (2026-11-25) profondeur : on préfère les modules qui tiennent dans l'îlot sans être comprimés (murs latéraux écrasés)
            p_ = a2 + d * (s + 4.0) + inw * 0.3; dsp = profondeur_dispo(p_, inw, poly)
            dos = RS.contains(Point(*(p_ + inw * (dsp + 1.5))))
            pm_ = min(15.0, dsp / 2 - 0.1 if dos else dsp - 0.4)             # (dos à dos dès que l'autre côté est une rue, même étroit)
            pm_g = dsp / 2 - 0.1 if dos else dsp - 0.5                       # (sans plafond : grands immeubles)
            etroit = dos and dsp < ETROIT
            if etroit: poids = {k_: v for k_, v in poids.items() if famille(k_) == 'v7'} or poids   # (2026-11-26) îlot étroit : rangées
            # comprimées dos à dos -> façades v7 (photo) ; sinon la « maison » d'IA, seule à tenir, se répétait 78 fois
            tient = {} if etroit else {k_: v for k_, v in poids.items() if mods[k_]['profondeur'] * 0.75 <= (pm_g if k_ in GRANDS_PROFONDS else pm_)}
            if not tient: poids = {k_: v for k_, v in poids.items() if k_ not in GRANDS_PROFONDS}
            poids = {k_: (v * 4 if k_ in GRANDS_PROFONDS else v) for k_, v in poids.items() if k_ not in refus} or poids
            if tient: poids = {k_: v for k_, v in poids.items() if k_ in tient} or poids
            elif poids and not etroit: poids = {k_: v for k_, v in poids.items() if mods[k_]['profondeur'] <= min(mods[x]['profondeur'] for x in poids) + 1.5}
            if not poids:
                if angle_au_bout: break
                cand = [k_ for k_ in W if W[k_] * 0.97 <= reste]
                if not cand: break
                poids = {k_: 1 for k_ in cand}
            km = rnd.choices(list(poids), list(poids.values()))[0]; m = mods[km]
            sx = sx_force if sx_force else (reste / m['largeur'] if reste < 26 and 0.85 <= reste / m['largeur'] <= 1.15 else rnd.uniform(0.97, 1.03))
            w = m['largeur'] * sx
            if reste - w < 0: sx = reste / m['largeur']; w = reste                # (ne déborde jamais du bord)
            p0 = p0_aligne(s, w, m.get('avance', 0.0))                          # (corniches / balcons : rien ne dépasse sur le trottoir)
            dispo = profondeur_dispo(p0 + d * w / 2, inw, poly)
            if dispo < 2.6: s += 0.5; continue                               # (îlot très étroit : immeubles peu profonds acceptés)
            # dos à dos : si l'autre côté de l'îlot donne aussi sur une rue, chaque rangée prend au plus la moitié
            fond = p0 + d * w / 2 + inw * (dispo + 1.5)
            prof_max = min(15.0, dispo / 2 - 0.1 if RS.contains(Point(*fond)) else dispo - 0.4)   # (15 m au plus : pas de long mur latéral sur la rue voisine ; îlot étroit : toute la largeur)
            if km in GRANDS_PROFONDS: prof_max = dispo / 2 - 0.1 if RS.contains(Point(*fond)) else dispo - 0.5   # (immeuble d'îlot entier)
            sz = min(1.0, prof_max / m['profondeur'])
            etroit2 = dispo < ETROIT and RS.contains(Point(*fond))             # (rangée dos à dos dans un îlot étroit)
            szm = SZ_MIN_ETROIT if etroit2 else SZ_MIN
            if km in GRANDS_PROFONDS and sz < SZ_MIN: refus.add(km); continue  # (grand immeuble jamais écrasé)
            if sz < (szm if famille(km) == 'v7' else SZ_MIN):                 # (2026-11-25) jamais écrasé : on prend le moins profond
                k2 = min((x for x in W if 0.85 <= w / W[x] <= 1.15 and (not etroit2 or famille(x) == 'v7')), key=lambda x: mods[x]['profondeur'], default=None)
                if k2 is None or prof_max / mods[k2]['profondeur'] < szm: s += 0.5; continue
                km, m = k2, mods[k2]; sx = w / m['largeur']; sz = min(1.0, prof_max / m['profondeur'])
                p0 = p0_aligne(s, w, m.get('avance', 0.0))
            sy = 1.0                                                          # (pas d'étirement vertical : la variété vient des modules)
            fp = Polygon([p0, p0 + d * w, p0 + d * w + inw * m['profondeur'] * sz, p0 + inw * m['profondeur'] * sz])
            # (2026-11-25) côté gauche / droit donnant sur une rue (angle) : variante d'angle (façade photo sur ce côté)
            base = km.replace('_ocre', '').replace('_clair', ''); prof = m['profondeur'] * sz
            exp_g = RS.contains(Point(*(p0 - d * 2.0 + inw * min(prof, 6) / 2)))
            exp_d = RS.contains(Point(*(p0 + d * (w + 2.0) + inw * min(prof, 6) / 2)))
            if base not in ANGLE_KO:
                if exp_g and base + '_angle_g' in CAT: km = base + '_angle_g'
                elif exp_d and base + '_angle_d' in CAT: km = base + '_angle_d'
            if fp.difference(vrai.buffer(0.15)).area > 0.4:                  # (2026-11-25) l'emprise déborde sur le trottoir (angle aigu) :
                sz2 = max(szm, sz * 0.6); fp2 = Polygon([p0, p0 + d * w, p0 + d * w + inw * m['profondeur'] * sz2, p0 + inw * m['profondeur'] * sz2])
                if fp2.difference(vrai.buffer(0.15)).area > 0.4:
                    if km in GRANDS: refus.add(km); continue                  # (grand immeuble : on en prend un autre, sans décaler)
                    s += 0.5; continue
                sz, fp = sz2, fp2                                                 # profondeur réduite, sinon décalé
            if any(fp.intersection(q).area > 0.04 * fp.area for q in occup):   # contre une autre rangée
                if km in GRANDS: refus.add(km); continue
                s += 0.5; continue
            if km in GRANDS_PROFONDS: gp_ilot = True; refus |= GRANDS_PROFONDS
            occup.append(fp)
            y = float(np.median(TP[kd.query(np.array([p0 + d * w / 2 - inw * 1.0]), 6)[1][0], 1])) - m.get('sol', 0.0)   # portes au niveau du trottoir
            M = [sx * d[0], 0, sx * d[1], 0,  0, sy, 0, 0,  sz * n[0], 0, sz * n[1], 0,  float(p0[0]), y, float(p0[1]), 1]
            cs = np.array([[x, h, z] for x in (0, m['largeur']) for h in (0, m['hauteur']) for z in (0, -m['profondeur'])])
            Mm = np.array(M).reshape(4, 4); W_ = cs @ Mm[:3, :3] + Mm[3, :3]
            poses.append(dict(module=km, matrice=[round(v, 5) for v in M], bornes=[W_.min(0).round(3).tolist(), W_.max(0).round(3).tolist()], ilot=bi, arete=round(L, 1)))
            emprises.append(fp); fps_mod.append(fp); prec = km
            if s_prem is None: s_prem = s
            s += w; s_dern = s
        if s_prem is not None:
            bornes_rangee[k] = (s_prem, L - s_dern) if depuis_a else (L - s_dern, s_prem)   # (depuis le sommet a, depuis le sommet b)
    # --- immeubles d'angle : la forme exacte du coin (bord réel du trottoir), jusqu'aux rangées voisines ---
    inset = vrai.buffer(-RETRAIT_COIN)
    for c in coins:
        Ei, Ej = E[c['i']], E[c['j']]
        li = min(bornes_rangee[c['i']][1] if c['i'] in bornes_rangee else Ei['L'] / 2, 16.0)
        lj = min(bornes_rangee[c['j']][0] if c['j'] in bornes_rangee else Ej['L'] / 2, 16.0)
        if li < 1.0 and lj < 1.0 and not c['ch']: continue
        bv, av_ = Ei['b'], Ej['a']
        ri = [bv - Ei['e'] * li - Ei['inw'] * 3, bv + Ei['e'] * 1.5 - Ei['inw'] * 3, bv + Ei['e'] * 1.5 + Ei['inw'] * DC, bv - Ei['e'] * li + Ei['inw'] * DC]
        rj = [av_ - Ej['e'] * 1.5 - Ej['inw'] * 3, av_ + Ej['e'] * lj - Ej['inw'] * 3, av_ + Ej['e'] * lj + Ej['inw'] * DC, av_ - Ej['e'] * 1.5 + Ej['inw'] * DC]
        chp = [bv] + [E[x]['b'] for x in c['ch']]
        if c['convexe']: reg = shapely.MultiPoint([tuple(p) for p in ri + rj + chp]).convex_hull
        else: reg = shapely.union_all([Polygon(ri).buffer(0), Polygon(rj).buffer(0)] + ([LineString(chp).buffer(DC / 2)] if len(chp) > 1 else []))
        fp = reg.intersection(inset)
        if occup: fp = fp.difference(shapely.union_all(occup).buffer(0.03))
        parts = [g for g in getattr(fp, 'geoms', [fp]) if g.geom_type == 'Polygon' and g.area > 12]
        if not parts: continue
        fp = min(parts, key=lambda g: g.distance(Point(*bv))).simplify(0.9)   # (arrondis en quelques pans : de vraies façades)
        if fp.geom_type != 'Polygon' or fp.area < 15: continue
        fp = shapely.geometry.polygon.orient(fp, 1.0)                    # sens trigonométrique (normale extérieure à droite)
        cs_ = np.array(fp.exterior.coords)[:-1]; fac = []
        for q in range(len(cs_)):
            p_, r_ = cs_[q], cs_[(q + 1) % len(cs_)]; Lq = float(np.linalg.norm(r_ - p_)); mid = (p_ + r_) / 2
            ext_ = np.array([r_[1] - p_[1], -(r_[0] - p_[0])]) / max(Lq, 1e-9)
            fac.append(bool(Lq > 0.4 and not vrai.contains(Point(*(mid + ext_ * (RETRAIT_COIN + 0.6))))
                            and RS.contains(Point(*(mid + ext_ * (RETRAIT_COIN + 2.5))))))
        if not any(fac): continue
        y = float(np.median(TP[kd.query(np.array([np.array(fp.centroid.coords[0])]), 10)[1][0], 1]))
        coins_out.append(dict(ilot=bi, poly=cs_.round(3).tolist(), facades=fac, etages=rnd.choice([3, 3, 3, 4]), sol=round(y, 3),
                              teinte=rnd.choice(['beige', 'blanc', 'ocre', 'beige']), graine=len(coins_out)))
        occup.append(fp); emprises.append(fp)
print('COINS', len(coins_out))
json.dump(dict(coins=coins_out), open(SORTIE / 'coins.json', 'w'))
print('POSES', len(poses), 'modules distincts', len({p['module'] for p in poses}))
json.dump(dict(zone=list(Z0.exterior.coords), poses=poses), open(SORTIE / 'placements.json', 'w'))
json.dump(mapping(shapely.union_all(emprises)), open(SORTIE / 'emprises.json', 'w'))
# plan de contrôle
from PIL import Image, ImageDraw
x0, y0, x1, y1 = Z.bounds; S = 1.6; im = Image.new('RGB', (int((x1 - x0) * S) + 20, int((y1 - y0) * S) + 20), (70, 70, 70)); dr = ImageDraw.Draw(im)
T = lambda p: ((p[0] - x0) * S + 10, (p[1] - y0) * S + 10)
for g in ilots: dr.polygon([T(p) for p in g.exterior.coords], fill=(110, 110, 100))
COUL = {'rose': (230, 130, 140), 'v7': (220, 190, 120), 'ia': (120, 170, 220), 'grand': (150, 120, 200)}
famille_ = famille; famille = lambda k: famille_(k)
for p, fp in zip(poses, fps_mod):
    dr.polygon([T(q) for q in fp.exterior.coords], fill=COUL[famille(p['module'])], outline=(0, 0, 0))
    c = np.array(fp.exterior.coords[0]); c2 = np.array(fp.exterior.coords[1]); dr.line([T(c), T(c2)], fill=(255, 255, 255), width=2)   # façade
for c_ in coins_out: dr.polygon([T(q) for q in c_['poly']], fill=(90, 200, 110), outline=(0, 0, 0))
dr.line([T(p) for p in Z0.exterior.coords], fill=(255, 0, 0), width=2)
for g_ in getattr(Z, 'geoms', [Z]): dr.line([T(p) for p in g_.exterior.coords], fill=(255, 160, 0), width=1)
im.save(ZF.parent / 'plan_rangees_v2.png')
