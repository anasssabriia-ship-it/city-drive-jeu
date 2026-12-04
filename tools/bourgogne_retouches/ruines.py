"""#6 (2026-11-26, l'utilisateur : « supprime ces 3 immeubles, remplace-les par des ruines ») : ruines de 3 petits
immeubles sur le polygone #6, découpé en trois le long de son grand axe :
  - murs en briques + poteaux ciment (assets/zone24/briques_ciment.png, 5,76 x 3,35 m), en colonnes de ~1 m de hauteurs
    variées (2 à 9 m, arête supérieure cassée), baies vides aux étages (3 m), porte au rez-de-chaussée ;
  - enduit usé dehors (assets/hotel_cloture/tex/enduit_vieilli.jpg) tombé par plaques, restes de peinture dedans
    (tex/peint_<couleur>.jpg) ;
  - planchers effondrés en biais (béton) et bouts de plancher encore accrochés, ferrailles rouillées qui dépassent ;
  - tas de gravats (tex/gravats.jpg) dedans et au pied des murs, blocs épars ; dalle fissurée du rez-de-chaussée.
    blender -b --python tools/bourgogne_retouches/ruines.py  ->  assets/bourgogne_retouches/ruines.glb"""
import sys; sys.path.insert(0, 'C:/dev/game/tools/bourgogne_retouches')
import bpy
from commun import *
bpy.ops.wm.read_factory_settings(use_empty=True); rnd = random.Random(6)
HC = R / 'assets/hotel_cloture/tex'
M = {'briques': mat('ru_briques_ciment', tex=R / 'assets/zone24/briques_ciment.png', rough=.92),
     'enduit': mat('ru_enduit_use', tex=TEX / 'enduit_sale.jpg', rough=.95),
     'bleu': mat('ru_peinture_bleue', tex=TEX / 'peint_bleu.jpg', rough=.9), 'rose': mat('ru_peinture_rose', tex=TEX / 'peint_rose.jpg', rough=.9),
     'vert': mat('ru_peinture_verte', tex=TEX / 'peint_vert.jpg', rough=.9), 'ocre': mat('ru_peinture_ocre', tex=TEX / 'peint_ocre.jpg', rough=.9),
     'beton': mat('ru_beton', (200, 196, 188), .95, tex=HC / 'beton_cloture.jpg'),
     'dalle': mat('ru_dalle_fissuree', tex=R / 'assets/hank_garden_concrete.jpg', rough=.95),
     'gravats': mat('ru_gravats', tex=TEX / 'gravats.jpg', rough=1.),
     'terre': mat('ru_terre', tex=TEX / 'terre.jpg', rough=1.),
     'fer': mat('ru_ferraille_rouillee', (105, 58, 34), .7, .45)}
g = Geo(M, {'briques': (5.76, 3.35), 'enduit': (4., 2.), 'bleu': (4., 2.), 'rose': (4., 2.), 'vert': (4., 2.), 'ocre': (4., 2.),
            'beton': (3., 3.), 'dalle': (4., 4.), 'gravats': (3., 3.), 'terre': (8., 8.)})
P = poly(6, tol=.5)
if aire(P) < 0: P = P[::-1]
print('coins', P.round(1).tolist())
g.sol('terre', P, .02)
# grand axe (ACP) et découpe en trois
c = P.mean(0); C = np.cov((P - c).T); w_, v_ = np.linalg.eigh(C); AX = v_[:, 1]; NY = np.array([-AX[1], AX[0]])
U = (P - c) @ AX


def coupe_v(u):
    """étendue (vmin, vmax) du polygone sur la droite u = cte"""
    vs = []
    for i in range(len(P)):
        a, b = P[i] - c, P[(i + 1) % len(P)] - c; ua, ub = a @ AX, b @ AX
        if (ua - u) * (ub - u) <= 0 and ua != ub:
            t = (u - ua) / (ub - ua); vs.append((a + (b - a) * t) @ NY)
    return min(vs), max(vs)


LOC = lambda u, v: c + AX * u + NY * v
bornes = np.linspace(U.min() + .6, U.max() - .6, 4)
TEINTES = ['bleu', 'rose', 'vert', 'ocre']; rnd.shuffle(TEINTES)
H_MAX = [8.6, 5.2, 7.0]                                                      # hauteur restante max de chaque immeuble


def colonnes(L):
    out, s = [], 0.
    while s < L - .3:
        w = min(rnd.uniform(.8, 1.3), L - s); out.append((s, s + w)); s += w
    if out and L - out[-1][1] > 1e-3: out[-1] = (out[-1][0], L)
    return out


def pan(p, q, nout, z0, z1, prof, k_in, k_out, enduit_bas):
    """une colonne de mur entre p et q (carte), de z0 à z1, arête haute prof (si non None) ; noyau briques 0,22 m,
    peau peinte dedans, enduit dehors (à partir de enduit_bas, jusqu'à 0,2-1,2 m sous le haut)."""
    g.mur('briques', p, q, z0, z1, .22, haut=prof)
    top = min(z for _, z in prof) if prof else z1
    if k_in and top - .3 > z0:
        g.mur(k_in, p - nout * .125, q - nout * .125, z0 + .02, min(z1, top - rnd.uniform(.1, .6)), .03, bouts=False)
    hb = max(z0, enduit_bas); ht = min(z1, top - rnd.uniform(.2, 1.2))
    if k_out and ht - hb > .3:
        g.mur(k_out, p + nout * .125, q + nout * .125, hb, ht, .03, bouts=False)


def fo(k, f, want):
    """face orientée vers want"""
    n_ = np.cross(f[1] - f[0], f[2] - f[0]) if len(f) == 3 else np.cross(f[2] - f[0], f[3] - f[1])
    g.face(k, f if n_.dot(want) >= 0 else f[::-1])


fers = []                                                                     # ferrailles : (point Blender, direction, longueur)
tas = []                                                                      # tas de gravats : (centre carte, rayons, hauteur)
for k in range(3):
    u0, u1 = bornes[k] + .35, bornes[k + 1] - .35
    va, vb = coupe_v((u0 + u1) / 2); vlo, vhi = coupe_v(u0); vlo2, vhi2 = coupe_v(u1)
    v0, v1 = max(va, vlo, vlo2) + .6, min(vb, vhi, vhi2) - .6
    if v1 - v0 < 4: m_ = (v0 + v1) / 2; v0, v1 = m_ - 2.2, m_ + 2.2
    R4 = [LOC(u0, v0), LOC(u1, v0), LOC(u1, v1), LOC(u0, v1)]
    g.sol('dalle', R4, .05)
    Hb = H_MAX[k]; teinte = TEINTES[k]; cote_haut = rnd.randrange(4)         # le côté le mieux conservé
    for j in range(4):
        a, b = R4[j], R4[(j + 1) % 4]; L = np.linalg.norm(b - a); t = (b - a) / L
        nout = -interieur_normale(np.array(R4), a, b)
        etat = 1. if j == cote_haut else (.6 if (j - cote_haut) % 2 == 0 else rnd.uniform(.35, .8))
        cols = colonnes(L + .22); nfen = 0; bas_mur = rnd.choice([0., 0., .15, .9]); p_end = rnd.uniform(.8, .95)   # (enduit : même bas pour tout le pan)
        for i_c, (s0, s1) in enumerate(cols):
            p, q = a - t * .11 + t * s0, a - t * .11 + t * s1; tm = ((s0 + s1) / 2) / (L + .22)
            # hauteur : profil penché + bruit, entre 2 et Hb (bouts de mur près des coins plus hauts : les poteaux)
            pente = (1 - tm) if (j + k) % 2 else tm
            h = Hb * etat * (.45 + .55 * pente) + rnd.uniform(-.8, .8)
            if i_c in (0, len(cols) - 1): h += 1.2
            h = float(np.clip(h, 2., 9.))
            prof = [(0, h + rnd.uniform(-.5, .2)), (rnd.uniform(.3, .7), h + rnd.uniform(-.2, .35)), (1, h + rnd.uniform(-.5, .2))]
            prof = [(tt, float(np.clip(z, 1.8, 9.))) for tt, z in prof]
            fen = (i_c % 2 == 1) and 0 < i_c < len(cols) - 1 and s1 - s0 > .7
            porte = fen and j == (cote_haut + 2) % 4 and nfen == 0
            k_out = 'enduit' if rnd.random() < p_end else None
            bas = bas_mur + (rnd.choice([0., 0., 0., 1.2]) if rnd.random() < .3 else 0.)
            if not fen:
                pan(p, q, nout, -.1, max(z for _, z in prof), prof, teinte, k_out, bas)
            else:
                nfen += 1; zs = [(-.1, 0.0 if porte else .9)]                # (allège / trumeaux entre les baies)
                for f in range(3):
                    zs.append((f * 3 + 2.3, (f + 1) * 3 + .9))
                for z0, z1 in zs:
                    top = max(z for _, z in prof)
                    if z1 - z0 < .05 or z0 >= top - .2: continue
                    if z1 >= min(z for _, z in prof): pan(p, q, nout, z0, top, prof, teinte, k_out, bas); break
                    pan(p, q, nout, z0, z1, None, teinte, k_out, bas)
            if i_c in (0, len(cols) - 1) and rnd.random() < .8:               # fers en attente au sommet des poteaux
                for _ in range(3):
                    base = W((p + q) / 2 + t * rnd.uniform(-.1, .1), max(z for _, z in prof) - .05)
                    d = np.array([rnd.uniform(-.25, .25), rnd.uniform(-.25, .25), 1.]); fers.append((base, d, rnd.uniform(.4, 1.1)))
        tas.append(((a + b) / 2 + nout * .45, (L * .25, .6), rnd.uniform(.35, .7)))
    # planchers : un effondré en biais (bord haut posé sur le côté conservé, bord bas sur les gravats) + un bout accroché
    if Hb > 4.5:
        ja = cote_haut; a, b = R4[ja], R4[(ja + 1) % 4]; nin = interieur_normale(np.array(R4), a, b)
        L = np.linalg.norm(b - a); t = (b - a) / L; dep = np.linalg.norm(R4[(ja + 2) % 4] - R4[(ja + 1) % 4])
        s0, s1 = L * rnd.uniform(.05, .25), L * rnd.uniform(.7, .95); haut_, bas_ = 3.0, .5
        A_, B_ = a + t * s0 + nin * .15, a + t * s1 + nin * .15; prof_ = dep * rnd.uniform(.55, .8)
        P4 = [W(A_, haut_), W(B_, haut_ - .25), W(B_ + nin * prof_, bas_ + .3), W(A_ + nin * prof_, bas_)]
        nrm = np.cross(P4[1] - P4[0], P4[3] - P4[0]); nrm /= np.linalg.norm(nrm); e_ = nrm * .1 * (1 if nrm[2] > 0 else -1)
        g.face('beton', [p_ + e_ for p_ in P4]); g.face('beton', [p_ - e_ for p_ in P4][::-1])
        for i in range(4): g.face('beton', [P4[i] - e_, P4[(i + 1) % 4] - e_, P4[(i + 1) % 4] + e_, P4[i] + e_])
        for s in np.arange(s0 + .2, s1 - .1, .3):                              # fers qui sortent du bord cassé (en bas)
            base = W(A_ + (B_ - A_) * ((s - s0) / (s1 - s0)) + nin * prof_, bas_ + .15)
            fers.append((base, np.array([*(np.array([nin[0], -nin[1]]) * 1.), -.6 * rnd.random()]), rnd.uniform(.3, .8)))
        tas.append(((A_ + B_) / 2 + nin * (prof_ + .8), (L * .3, 1.4), rnd.uniform(.8, 1.4)))
        jb = (ja + 1) % 4; a, b = R4[jb], R4[(jb + 1) % 4]; nin = interieur_normale(np.array(R4), a, b)   # bout accroché
        L = np.linalg.norm(b - a); t = (b - a) / L
        pts = [a + t * .1, b - t * .1] + [b - t * .1 + nin * 1.4] + [a + t * (L * x) + nin * rnd.uniform(.5, 1.6) for x in np.linspace(.9, .1, 5)]
        zt = 3.0
        g.sol('beton', pts, zt + .18)
        fo('beton', [W(p_, zt) for p_ in pts], -UP)                            # dessous
        cg = np.mean(pts, 0)
        for i in range(len(pts)):
            p_, q_ = pts[i], pts[(i + 1) % len(pts)]; f = [W(p_, zt), W(q_, zt), W(q_, zt + .18), W(p_, zt + .18)]
            fo('beton', f, W((p_ + q_) / 2 - cg))
            if i >= 2 and rnd.random() < .9:
                for x in np.linspace(0, 1, 3)[1:]:
                    base = W(p_ + (q_ - p_) * x, zt + .09); dd = np.array([nin[0], -nin[1], -.8 * rnd.random()])
                    fers.append((base, dd, rnd.uniform(.3, .9)))
    tas.append((LOC((u0 + u1) / 2 + rnd.uniform(-1, 1), (v0 + v1) / 2), ((u1 - u0) * .35, (v1 - v0) * .3), rnd.uniform(.9, 1.8)))

# ferrailles : barres de 12 mm, coudées une fois
for base, d, L in fers:
    d = d / np.linalg.norm(d); mid = base + d * L * .6; bout = mid + (d + np.array([rnd.uniform(-.5, .5), rnd.uniform(-.5, .5), -.4])) / 1.4 * L * .4
    g.boite('fer', base, mid, np.array([1., 0, 0]) if abs(d[2]) > .9 else UP, .014, .014)
    g.boite('fer', mid, bout, UP if abs(bout[2] - mid[2]) < .9 * np.linalg.norm(bout - mid) else np.array([1., 0, 0]), .014, .014)

# tas de gravats : demi-ellipsoïdes bosselés
for (cc, (ra, rb), hh) in tas:
    cc = np.array(cc, float); ang = rnd.uniform(0, math.pi); ca, sa = math.cos(ang), math.sin(ang); NU, NV = 12, 4
    def pt(i, j):
        th = 2 * math.pi * i / NU; ph = (math.pi / 2) * j / NV; rr = 1 + rnd.uniform(-.12, .12) if j < NV else 1
        x, y = ra * math.cos(th) * math.cos(ph) * rr, rb * math.sin(th) * math.cos(ph) * rr
        return W(cc + np.array([x * ca - y * sa, x * sa + y * ca]), hh * math.sin(ph) * (1 + rnd.uniform(-.1, .1)) - .05)
    G_ = [[pt(i, j) for i in range(NU)] for j in range(NV)]; top_ = W(cc, hh)
    for j in range(NV - 1):
        for i in range(NU):
            g.face('gravats', [G_[j][i], G_[j][(i + 1) % NU], G_[j + 1][(i + 1) % NU], G_[j + 1][i]])
    for i in range(NU): g.face('gravats', [G_[NV - 1][i], G_[NV - 1][(i + 1) % NU], top_])
    for _ in range(int(6 + ra * 4)):                                         # blocs épars autour
        q = cc + np.array([rnd.uniform(-1, 1), rnd.uniform(-1, 1)]) * (ra + 1.2); s_ = rnd.uniform(.15, .55)
        a3 = W(q, s_ * .3); d3 = np.array([rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-.3, .3)]); d3 /= np.linalg.norm(d3)
        g.boite(rnd.choice(['briques', 'beton', 'gravats']), a3 - d3 * s_ / 2, a3 + d3 * s_ / 2, UP, s_ * rnd.uniform(.5, .9), s_ * rnd.uniform(.3, .6))
g.objets('ruines_')
exporter(OUT / 'ruines.glb')
