"""Masques des bâtiments rendus indépendants (tools/independants/decouper.py) : triangles retirés de chaque tuile / bloc.
tools/zone24/retirer.py repart des originaux (.avant_zone24) : sans ces masques, il remettrait dans les tuiles / blocs les
bâtiments déjà posés à part (doublons). Clé « nœud|k » : k = n-ième primitive non vide du nœud (même ordre partout)."""
import json
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon
OUT = Path('C:/dev/game/assets/independants')

def masques(url):
    """{'nœud|k': masque de triangles} pour 'tuiles/tile_-1_-1.glb' ou 'assets/..._parts/x.glb' ({} si aucun)."""
    f = OUT / 'masques' / (url.replace('\\', '/').replace('/', '__') + '.npz')
    if not f.exists(): return {}
    z = np.load(f); return {k: z[k] for k in z.files}

def avec(url, choisir):
    """choisir(node, P, I) de glb_outils.degenerer, plus les triangles des bâtiments indépendants."""
    M = masques(url)
    if not M: return choisir
    vus = {}
    def ch(node, P, I):
        k = vus.get(node, 0); vus[node] = k + 1
        r = choisir(node, P, I); m = M.get('%s|%d' % (node, k))
        if m is None or len(m) != len(I): return r
        return m.copy() if r is None else (np.asarray(r, bool) | m)
    return ch

def pour_sans_index(url, masques_be):
    """Même chose pour degenerer_sans_index de retirer.py (clés (nœud, k))."""
    out = dict(masques_be or {})
    for k, m in masques(url).items():
        n, i = k.rsplit('|', 1); c = (n, int(i))
        out[c] = (out[c] | m) if c in out and len(out[c]) == len(m) else m
    return out

def retires_par_zone(Z, seuil=0.4):
    """Bâtiments indépendants à au moins 40 % dans les zones vidées (même règle que retirer.py) : écrits dans
    assets/independants/retires_par_zone.json ; l'import ne les pose pas (ni ne les recrée)."""
    f = OUT / 'batiments.json'
    if not f.exists(): return []
    ids = []
    for b in json.loads(f.read_text(encoding='utf8'))['batiments']:
        if len(b['emprise']) < 3: continue
        p = Polygon(b['emprise']).buffer(0)
        if p.area > 1e-6 and p.intersection(Z).area / p.area >= seuil: ids.append(b['id'])
    (OUT / 'retires_par_zone.json').write_text(json.dumps(ids), encoding='utf8'); return ids
