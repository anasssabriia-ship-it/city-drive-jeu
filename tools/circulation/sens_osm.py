"""Sens uniques réels (OpenStreetMap) sur le réseau du jeu.
assets/roads.json vient des maillages de route (squelette) : il ne connaît que les doubles chaussées. Ici on reporte sur
chaque tronçon les tags OSM oneway=yes/-1 et junction=roundabout (sources : resultats_codex/projection_openstreetmap/sources/*.osm,
tracés projetés : C:/dev/Casa/Donnees/projection_osm.json, même repère, écart médian ~3 m).
Un tronçon reçoit le sens d'une voie OSM à sens unique si >= 70 % de ses points en sont à moins de max(5 m, largeur/2 + 2 m)
et que les directions sont parallèles (|cos| >= 0,9). Résultat : export_unreal/sens_osm.json {indice tronçon: +1 (a->b) | -1 (b->a)},
appliqué par tools/unreal/routes_bin.py.
    python tools/circulation/sens_osm.py"""
from pathlib import Path
import json, glob, collections
import xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial import cKDTree

SRC = Path(r'C:\dev\game\resultats_codex\projection_openstreetmap\sources')
VOITURES = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street', 'service',
            'motorway_link', 'trunk_link', 'primary_link', 'secondary_link', 'tertiary_link'}
sens = {}
for f in sorted(glob.glob(str(SRC / '*.osm'))):
    for _, el in ET.iterparse(f):
        if el.tag != 'way': continue
        t = {k.get('k'): k.get('v') for k in el.findall('tag')}
        if t.get('highway') in VOITURES:
            o = t.get('oneway', ''); s = 0
            if o in ('yes', 'true', '1'): s = 1
            elif o == '-1' or o == 'reverse': s = -1
            elif t.get('junction') in ('roundabout', 'circular') and o != 'no': s = 1
            elif t.get('highway') in ('motorway', 'motorway_link') and o != 'no': s = 1
            if s: sens[int(el.get('id'))] = s
        el.clear()
print('voies OSM à sens unique', len(sens), flush=True)

proj = json.loads(Path(r'C:\dev\Casa\Donnees\projection_osm.json').read_text())
seg_a, seg_b, seg_s = [], [], []
for w in proj['ways']:
    s = sens.get(w['id'])
    if not s or len(w['points']) < 2: continue
    p = np.array(w['points'], float)
    if s < 0: p = p[::-1]
    for a, b in zip(p[:-1], p[1:]):                           # sous-échantillonne les segments longs (pas 2 m)
        n = max(1, int(np.linalg.norm(b - a) / 2))
        for k in range(n):
            seg_a.append(a + (b - a) * k / n); seg_b.append(a + (b - a) * (k + 1) / n)
A = np.array(seg_a); Bv = np.array(seg_b); M = (A + Bv) / 2; D = Bv - A; D /= np.linalg.norm(D, axis=1)[:, None] + 1e-9
arbre = cKDTree(M); print('segments OSM orientés', len(M), flush=True)

r = json.loads(Path(r'C:\dev\game\assets\roads.json').read_text(encoding='utf8'))
res = {}; stats = collections.Counter()
for k, e in enumerate(r['edges']):
    w = e[2] / 10; pts = np.array(e[5:], float).reshape(-1, 2) / 10
    if len(pts) < 2: continue
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    if L[-1] < 3: continue
    s_ = np.linspace(0, L[-1], max(3, int(L[-1] / 3)))
    q = np.c_[np.interp(s_, L, pts[:, 0]), np.interp(s_, L, pts[:, 1])]
    dq = np.gradient(q, axis=0); dq /= np.linalg.norm(dq, axis=1)[:, None] + 1e-9
    tol = max(5., w / 2 + 2.)
    dist, idx = arbre.query(q, distance_upper_bound=tol)
    ok = np.isfinite(dist)
    if ok.mean() < .7: continue
    c = np.einsum('ij,ij->i', dq[ok], D[idx[ok]])
    par = np.abs(c) >= .9
    if par.mean() < .7: continue
    vote = np.sign(c[par]).mean()
    if abs(vote) < .6: stats['ambigu'] += 1; continue
    nouveau = 1 if vote > 0 else -1
    stats['avant_' + str(e[4]) + '_osm_' + str(nouveau)] += 1
    res[k] = nouveau
Path(r'C:\dev\game\export_unreal').mkdir(exist_ok=True)
Path(r'C:\dev\game\export_unreal\sens_osm.json').write_text(json.dumps(res))
print('tronçons à sens unique OSM', len(res), dict(stats))
