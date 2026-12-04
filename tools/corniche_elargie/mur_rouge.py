"""Murs = les traits rouges de l'utilisateur (2026-11-08, « supprime tous les murs qui ne sont pas sur la ligne rouge et
fais les murs comme la ligne rouge ; ceux qui ne sont pas visibles sur les captures sont corrects »).
Entrées : traits_20261108.json (traits_20261108.py : red = polylignes monde, foot = emprises des captures),
mur_plan_net.json (le mur de la corniche d'avant). Sortie : mur_plan_rouge.json (lu en priorité par build_mur.py) =
les morceaux de l'ancien tracé HORS des emprises + les traits rouges tels quels.
Le mur Opéra -> Val d'Anfa (opera_val_anfa/build.py) est ouvert dans les emprises par MUR_ROUGE=1 (même fichier).
    python3 tools/corniche_elargie/mur_rouge.py"""
import json, numpy as np
from pathlib import Path
from matplotlib.path import Path as MP
HERE = Path(__file__).resolve().parent
T = json.loads((HERE / 'traits_20261108.json').read_text())
FOOT = [MP(np.array(f)) for f in T['foot']]
inside = lambda P: np.any([f.contains_points(P) for f in FOOT], axis=0)
def sample(l, s=.25):
    l = np.array(l, float); out = [l[0]]
    for a, b in zip(l[:-1], l[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / s)))
        out += [a + (b - a) * t for t in np.arange(1, n + 1) / n]
    return np.array(out)
def dp(P, tol=.05):
    if len(P) < 3: return P
    a, b = P[0], P[-1]; ab = b - a; L = np.linalg.norm(ab)
    d = np.abs(ab[0] * (P[:, 1] - a[1]) - ab[1] * (P[:, 0] - a[0])) / L if L > 1e-6 else np.linalg.norm(P - a, axis=1)
    i = int(d.argmax())
    return np.vstack([dp(P[:i + 1], tol)[:-1], dp(P[i:], tol)]) if d[i] > tol else np.array([a, b])
old = json.loads((HERE / 'mur_plan_net.json').read_text())['lines']
kept, gone, keptL = [], 0., 0.
for l in old:
    S = sample(l); m = ~inside(S)
    gone += (~m).sum() * .25
    i = 0
    while i < len(S):
        if not m[i]: i += 1; continue
        j = i
        while j + 1 < len(S) and m[j + 1]: j += 1
        piece = S[i:j + 1]
        if (j - i) * .25 >= 1.5: kept.append(np.round(dp(piece), 2).tolist()); keptL += (j - i) * .25
        i = j + 1
red = T['red']
# (2026-11-08) les tronçons que les clôtures des maisons posées sur les repères de l'utilisateur remplacent
# (tools/villa_corniche/plan.json 'coupes' : la villa du palmier, la maison collée à l'Opéra)
CUTS = [MP(np.array(c)) for c in json.loads((HERE.parent / 'villa_corniche/plan.json').read_text())['coupes']] if (HERE.parent / 'villa_corniche/plan.json').exists() else []
# (2026-11-09) le mur végétal (trait jaune) et le vieux mur blanc (trait vert) remplacent ces tronçons (tools/cafe_vagues/plan.json)
CUTS += [MP(np.array(c)) for c in json.loads((HERE.parent / 'cafe_vagues/plan.json').read_text())['coupes']] if (HERE.parent / 'cafe_vagues/plan.json').exists() else []
def cut(lines):
    out_, gone_ = [], 0.
    for l in lines:
        S = sample(l); m = ~np.any([c.contains_points(S) for c in CUTS], axis=0) if CUTS else np.ones(len(S), bool)
        gone_ += (~m).sum() * .25; i = 0
        while i < len(S):
            if not m[i]: i += 1; continue
            j = i
            while j + 1 < len(S) and m[j + 1]: j += 1
            if (j - i) * .25 >= 1.0: out_.append(np.round(dp(S[i:j + 1]), 2).tolist())
            i = j + 1
    return out_, gone_
kept, g1 = cut(kept); red, g2 = cut(red)
print('coupes (maisons) : %.0f m de mur retirés' % (g1 + g2))
redL = sum(np.linalg.norm(np.diff(np.array(l), axis=0), axis=1).sum() for l in red)
json.dump({'_doc': "mur_rouge.py : ancien mur hors des captures annotées du 2026-11-08 + les traits rouges de l'utilisateur",
           'lines': kept + red}, open(HERE / 'mur_plan_rouge.json', 'w'))
print('ancien mur gardé hors captures %.0f m (%d morceaux), retiré %.0f m ; traits rouges %.0f m (%d)' % (keptL, len(kept), gone, redL, len(red)))
