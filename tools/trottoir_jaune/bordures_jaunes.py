"""Vraies bordures de trottoir (2026-11-27, l'utilisateur, capture : « je ne sais pas pourquoi tu supprimes les bordures de
trottoir... le trottoir doit être tout en jaune ») comme la bordure de son modèle (assets/trottoir_ref/source.glb : face
droite, arête arrondie, dessus de 12 cm).
Cause trouvée : assets/bordures_larges (dessus de 25 cm, 2026-11-23) lisait les sommets BRUTS des tuiles (déjà en
coordonnées du monde) et leur ajoutait l'origine de la tuile : en jeu, ces bandes étaient décalées de 0,5 à 10 km (lignes
peintes au milieu des routes, rien au bord des trottoirs). Elles sont supprimées (CASA_SUPPRIMER) et remplacées par :
le long de l'arête haute de chaque face de bordure des tuiles (M_ihuu3v), un profil
    face avant 1,5 cm devant la face des tuiles, du bas de la bordure jusqu'au haut, arrondi, dessus de 16 cm à +1,2 cm
même matériau M_ihuu3v (maître M_Casa_Bordure : jaune, rouge / blanc aux ronds-points), u = u des tuiles (m / 3).
Sortie : assets/bordures_jaunes/j_<i>_<j>.glb (coordonnées du monde, repère à l'identité), un par groupe de 2 x 2 tuiles.
    python tools/trottoir_jaune/bordures_jaunes.py"""
import json, sys, math, collections
from pathlib import Path
import numpy as np
from shapely.geometry import LineString, Point
sys.path.insert(0, r'C:\dev\game\tools\trottoirs'); import bordures_larges as bl
sys.path.insert(0, r'C:\dev\game\tools\presque_gratuit'); import glbw
EX = Path('C:/dev/game/export_unreal'); OUT = Path(r'C:\dev\game\assets\bordures_jaunes'); OUT.mkdir(parents=True, exist_ok=True)
TOL = 0.03
# (distance vers le trottoir, hauteur par rapport au haut de la face) : face avant, arrondi, dessus
PROFIL = [(-0.015, -0.185), (-0.015, -0.004), (0.004, 0.012), (0.16, 0.012)]   # (arrondi = un chanfrein : -25 % de triangles)
cumv = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(PROFIL, PROFIL[1:])])]; VV = cumv / cumv[-1]


def construire(tuiles):
    morceaux = []
    for t in tuiles:
        for P, I, UV in bl.lire_bordures(EX / t['fichier']):        # sommets bruts = monde (PAS d'origine à ajouter)
            lignes, aretes, haut = bl.bande(P, I, UV)
            for ch in lignes:
                if len(ch) < 2: continue
                us = []; ns = []
                for a, b in zip(ch, ch[1:]):
                    if (a, b) in aretes: ua, ub, nn = aretes[(a, b)]
                    else: ub, ua, nn = aretes[(b, a)]
                    us.append((ua, ub)); ns.append(nn)
                ls = LineString(ch); Q = np.array(ls.simplify(TOL).coords)
                if len(Q) < 2 or ls.length < 0.3: continue
                cum = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(ch, ch[1:])])]
                uo = np.r_[us[0][0], [u[1] for u in us]]
                # (2026-11-27, « le rouge et blanc est bizarre ») u des tuiles irrégulier dans les courbes : u = abscisse
                # curviligne propre (m / 3, comme les tuiles), bandes de même longueur partout
                uq = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))] / 3.0
                T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
                Nn = np.c_[-T[:, 1], T[:, 0]]
                nm = np.mean(ns, axis=0)
                if np.mean(Nn @ nm) > 0: Nn = -Nn                                   # Nn -> vers le trottoir (opposé à la face)
                nr = len(PROFIL); Pv = np.zeros((len(Q) * nr, 3)); UVv = np.zeros((len(Q) * nr, 2))
                for j, (d, h) in enumerate(PROFIL):
                    Pv[j::nr] = np.c_[Q[:, 0] + Nn[:, 0] * d, np.full(len(Q), haut + h), Q[:, 1] + Nn[:, 1] * d]
                    UVv[j::nr, 0] = uq; UVv[j::nr, 1] = VV[j]
                Ii = []
                for k in range(len(Q) - 1):
                    for j in range(nr - 1):
                        a = k * nr + j; b = a + nr; Ii += [(a, b, a + 1), (a + 1, b, b + 1)]
                Ii = np.array(Ii)
                # sens : le dessus (dernière bande) doit regarder vers le haut
                tq = Ii[-1]; n_ = np.cross(Pv[tq[1]] - Pv[tq[0]], Pv[tq[2]] - Pv[tq[0]])
                if n_[1] < 0: Ii = Ii[:, [0, 2, 1]]
                morceaux.append((Pv, Ii, UVv))
    return morceaux


def ecrire(nom, morceaux):
    if not morceaux: return 0
    P = np.concatenate([m[0] for m in morceaux]); off = np.cumsum([0] + [len(m[0]) for m in morceaux[:-1]])
    I = np.concatenate([m[1] + o for m, o in zip(morceaux, off)]); UV = np.concatenate([m[2] for m in morceaux])
    glbw.ecrire(OUT / (nom + '.glb'), [('M_ihuu3v', P.astype(np.float32), I, UV.astype(np.float32), None)], nom); return len(I)


if __name__ == '__main__':
    man = json.loads((EX / 'manifeste.json').read_text())
    noms = set(sys.argv[1:])
    groupes = collections.defaultdict(list)
    for t in man['tuiles']:
        if noms and Path(t['fichier']).stem not in noms: continue
        i, j = map(int, Path(t['fichier']).stem.split('_')[1:3]); groupes[(i // 2, j // 2)].append(t)
    tot = 0; urls = []
    for (gi, gj), ts in sorted(groupes.items()):
        nom = 'j_%d_%d' % (gi, gj); n = ecrire(nom, construire(ts)); tot += n
        if n: urls.append('assets/bordures_jaunes/%s.glb' % nom)
        print(nom, len(ts), 'tuiles', n, 'triangles', flush=True)
    (OUT / 'urls.txt').write_text(','.join(urls))
    print('TOTAL', tot, 'triangles', len(urls), 'fichiers')
