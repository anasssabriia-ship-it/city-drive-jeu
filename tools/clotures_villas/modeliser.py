"""Clôtures des villas de Codex affinées d'après les deux planches de l'utilisateur (2026-11-19) :
  - planche « végétalisée » (villas de modèle impair) : mur sable continu (sans piliers), jasmin retombant fleuri blanc,
    jardinière à bordure blanche plantée de crotons rouges/orange/jaunes et de plantes à feuilles en pointe ;
  - planche « piliers » (modèle pair) : mur plus bas entre piliers à chapeau, haie taillée au-dessus, mêmes crotons.
  - entrées : les murs latéraux de l'alcôve du portail perdaient des triangles au découpage (un « triangle » et un vide
    où l'on voyait le jardin) : refaits en blocs pleins.
Sorties : tools/clotures_villas/modeles/*.glb (+ modeles.json).
    python tools/clotures_villas/modeliser.py"""
from pathlib import Path
import sys, json, math
import numpy as np
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts')
from mesh_builder import Builder
from glb import GLB
ICI = Path(__file__).resolve().parent; OUT = ICI / 'modeles'; OUT.mkdir(exist_ok=True)
RC = Path(r'C:\dev\game\resultats_codex'); PLANTES = Path(r'C:\dev\game\assets\plants')
rng = np.random.default_rng(20261119); jobs = []

def save(name, b, kind, extra=None):
    p = OUT / (name + '.glb'); tris = b.save(p)
    jobs.append(dict(name='SM_ClotureJardin_' + name, source=str(p), kind=kind, triangles=tris, **(extra or {})))
    return tris

def geometrie(path, lod0=True):
    g = GLB(path)
    for node, prim, p, ids in g.geometry((0, 0, 0)):
        if lod0 and 'lod' in node and not node.startswith('lod0_'): continue
        n = g.read(prim['attributes']['NORMAL']).astype(float) if 'NORMAL' in prim['attributes'] else np.zeros_like(p)
        uv = g.read(prim['attributes']['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in prim['attributes'] else np.zeros((len(p), 2))
        yield g.doc['materials'][prim['material']]['name'], p.astype(float), n, uv, np.asarray(ids).reshape(-1, 3)

def ajoute(b, role, p, n, uv, ids):
    part = b.parts.setdefault(role, dict(p=[], n=[], uv=[], ids=[])); off = len(part['p'])
    part['p'].extend(p.tolist()); part['n'].extend(n.tolist()); part['uv'].extend(uv.tolist()); part['ids'].extend((ids.ravel() + off).tolist())

# ------------------------------------------------------------------ 1. entrées : murs latéraux pleins
def entrees():
    src = RC / 'clotures_villas_reference_20261119' / 'modeles'; rapport = {}
    for k in range(1, 51):
        b = Builder((0, 0)); murs = {-1: [], 1: []}; portail = []
        for role, p, n, uv, ids in geometrie(src / f'cloture_entree_{k:02d}.glb', lod0=False):
            c = p[ids].mean(1)
            lateral = (np.abs(c[:, 0]) > 1.86) & (np.abs(c[:, 0]) < 2.42) & (c[:, 2] < .35) & (c[:, 1] < 2.5)   # (pas le départ du mur de façade, au-delà)
            if role in ('enduit_sable', 'chaperon', 'salissures'):
                for s in (-1, 1):
                    m = lateral & (np.sign(c[:, 0]) == s)
                    if m.any(): murs[s].append(p[ids[m]].reshape(-1, 3))
                garde = ~lateral
            else:
                garde = np.ones(len(ids), bool)
                if role.startswith('ct_'): portail.append(p[ids].reshape(-1, 3))
            if garde.any(): ajoute(b, role, p, n, uv, ids[garde])
        Pp = np.concatenate(portail) if portail else None
        for s, L in murs.items():
            if not L: continue
            P = np.concatenate(L); x0, x1 = np.sort(np.abs([P[:, 0].min(), P[:, 0].max()]))
            # du bord du portail (pas de jour entre vantail et mur) jusqu'au bout du mur latéral
            if Pp is not None: x0 = min(x0, np.abs(Pp[:, 0]).max() - .01)
            z0, z1 = P[:, 2].min(), max(P[:, 2].max(), .02); h = P[:, 1].max()
            xa, xb = sorted([s * x0, s * x1]); cx = (xa + xb) / 2; w = xb - xa
            b.box('enduit_sable', [cx, z0], [cx, z1], w, 0, h - .08)                  # (axe du bloc : la profondeur)
            b.box('chaperon', [cx, z0 - .03], [cx, z1 + .03], w + .06, h - .08, h)
            rapport.setdefault(k, []).append(dict(cote=s, x=[round(xa, 3), round(xb, 3)], profondeur=[round(z0, 2), round(z1, 2)], hauteur=round(h, 2)))
        save(f'Entree_{k:02d}', b, 'entree')
    return rapport

# ------------------------------------------------------------------ 2. maçonnerie du style « piliers »
def maconnerie():
    b = Builder((0, 0))                                        # mur bas : 1,45 m + chaperon, panneau en retrait
    b.box('sable', [-1, 0], [1, 0], .22, 0, 1.40); b.box('creme', [-1, 0], [1, 0], .30, 1.40, 1.50)
    b.box('sable', [-1, 0], [1, 0], .26, 0, .14)               # (soubassement)
    save('MurBas', b, 'mur')
    b = Builder((0, 0))                                        # pilier à chapeau, plus haut que le mur
    b.box('sable', [-.21, 0], [.21, 0], .42, 0, 1.92); b.box('creme', [-.27, 0], [.27, 0], .54, 1.92, 2.02)
    b.box('creme', [-.18, 0], [.18, 0], .36, 2.02, 2.09)
    save('PilierChapeau', b, 'mur')

def brique():
    # bande de briques rouges au pied du mur sable (planche « végétalisée ») : dépasse de 2 cm de chaque côté
    b = Builder((0, 0)); b.box('brique', [-1, 0], [1, 0], .29, 0, .32); save('MurBrique', b, 'mur')

def pin_norfolk():
    # pin de Norfolk de la villa côtière (assets/plants, 16 m), LOD0 seulement (les LOD sont refaits dans Unreal)
    b = Builder((0, 0))
    for r, p, n, uv, ids in geometrie(PLANTES / 'pin_norfolk.glb'): ajoute(b, r, p, n, uv, ids)
    save('PinNorfolk', b, 'vegetation')

def palmier_canaries():
    # palmier des Canaries de la villa côtière (rendu_aerien.png), LOD0 : remplace les palmiers fins des jardins
    b = Builder((0, 0))
    for r, p, n, uv, ids in geometrie(PLANTES / 'palmier_canaries_grand.glb'): ajoute(b, r, p, n, uv, ids)
    save('PalmierCanaries', b, 'vegetation')

# ------------------------------------------------------------------ 3. plantes
def ixora():
    return [(r, p, n, uv, ids) for r, p, n, uv, ids in geometrie(PLANTES / 'ixora.glb')]

def crotons(IX):
    # croton : l'ixora sans fleurs, feuillage élargi, deux teintes mêlées par plant (comme sur les planches)
    teintes = {'A': ('croton_rouge', 'croton_orange'), 'B': ('croton_jaune', 'croton_rouge'), 'C': ('croton_orange', 'croton_vert_jaune')}
    for v, (t1, t2) in teintes.items():
        b = Builder((0, 0))
        for r, p, n, uv, ids in IX:
            if r == 'Ixora_bud': continue
            q = p.copy(); q[:, 0] *= 1.25; q[:, 2] *= 1.25; q[:, 1] *= 1.05
            role = {'Ixora_leaf_01a': t1, 'Ixora_leaf_01d': t2, 'Ixora_leaf_01e': t2, 'Ixora_leaf_01b': t1}.get(r, r)
            ajoute(b, role, q, n, uv, ids)
        save('Croton' + v, b, 'vegetation')

def agave():
    # plante à feuilles en pointe (comme au pied des murs des planches) : 16 lames arquées, deux faces
    b = Builder((0, 0))
    for i in range(16):
        a = i * 2.39996 + rng.uniform(-.2, .2); L = rng.uniform(.45, .70); w = rng.uniform(.045, .07); tilt = rng.uniform(.35, 1.05)
        d = np.array([math.cos(a), 0, math.sin(a)]); side = np.array([-math.sin(a), 0, math.cos(a)])
        pts = []
        for j in range(7):
            t = j / 6; r = L * t; up = math.cos(tilt * t * 1.4) * r; out = math.sin(tilt * t * 1.4) * r
            c = d * out + np.array([0, up, 0]); hw = w * (1 - t) ** .8 + .002
            pts.append((c - side * hw, c + side * hw, t))
        for j in range(6):
            (a0, a1, t0), (b0, b1, t1) = pts[j], pts[j + 1]
            quad = [a0, a1, b1, b0]; uv = [[0, t0], [1, t0], [1, t1], [0, t1]]
            b.face('agave', quad, uv); b.face('agave', quad[::-1], uv[::-1])
    save('Agave', b, 'vegetation')

def grappe(IX):
    # une grappe de fleurs d'ixora (boutons proches d'un même centre), recentrée à l'origine
    P = [(p, n, uv, ids) for r, p, n, uv, ids in IX if r == 'Ixora_bud'][0]
    p, n, uv, ids = P; c = p[ids].mean(1); k = np.argmax(c[:, 1]); m = np.linalg.norm(c - c[k], axis=1) < .07
    ids = ids[m]; u = np.unique(ids); inv = np.searchsorted(u, ids)
    q = p[u] - p[u].mean(0)
    return q, n[u], uv[u], inv

def fleurs(source, nom, densite, rayon_ext=True, role='fleur_blanche'):
    # fleurs blanches (jasmin) posées sur l'extérieur du feuillage de Codex (Couronne / Retombee), même repère
    b0 = Builder((0, 0)); V = []
    for r, p, n, uv, ids in geometrie(RC / 'clotures_jardins_reference_20261119' / 'modeles' / (source + '.glb'), lod0=False):
        V.append(p[ids].mean(1))
    V = np.concatenate(V)
    face = V                                                    # (des deux côtés : l'orientation rue/jardin dépend de l'instance)
    sel = face[rng.choice(len(face), size=min(len(face), densite), replace=False)]
    q, n, uv, ids = GRAPPE
    for c in sel:
        s = rng.uniform(1.6, 2.6); a = rng.uniform(0, 2 * math.pi)          # (2026-11-19 : fleurs de jasmin bien visibles)
        R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        ajoute(b0, role, (q * s) @ R.T + c, n @ R.T, uv, ids)
    save(nom, b0, 'vegetation')

def buisson_dore(IX):
    # buisson vert-jaune touffu des jardins (rendu_aerien.png) : feuillage d'ixora sans fleurs, arrondi et élargi
    b = Builder((0, 0))
    for r, p, n, uv, ids in IX:
        if r == 'Ixora_bud': continue
        q = p.copy(); q[:, 0] *= 2.2; q[:, 2] *= 2.2; q[:, 1] *= 1.5
        ajoute(b, 'feuille_doree' if r.startswith('Ixora_leaf') else r, q, n, uv, ids)
    save('BuissonDore', b, 'vegetation')

def haie_taillee():
    # haie taillée à plat au-dessus du mur bas (planche « piliers ») : la haie haute ramenée à un bloc 2 x 0,62 x 0,80 m
    b = Builder((0, 0))
    for r, p, n, uv, ids in geometrie(PLANTES / 'haie_haute.glb'):
        x = p[:, 0] / 1.02; y = p[:, 2] / .5; z = np.clip(p[:, 1] / .87, 0, 1)
        q = p.copy(); q[:, 0] = x * 1.0; q[:, 2] = y * .31 + .015 * np.sin(x * 23); q[:, 1] = z * .80 + .02 * np.sin(x * 17 + y * 5)
        ajoute(b, r, q, n, uv, ids)
    save('HaieTaillee', b, 'vegetation')

if __name__ == '__main__':
    rap = entrees(); maconnerie(); IX = ixora(); crotons(IX); agave(); GRAPPE = grappe(IX)
    fleurs('Retombee', 'FleursRetombee', 260); fleurs('Couronne', 'FleursCouronne', 180); haie_taillee(); buisson_dore(IX)
    fleurs('Retombee', 'FleursRetombeeRose', 300, role='fleur_bougainvillee'); fleurs('Couronne', 'FleursCouronneRose', 200, role='fleur_bougainvillee')
    brique(); pin_norfolk(); palmier_canaries()
    (ICI / 'modeles.json').write_text(json.dumps(jobs, indent=1)); (ICI / 'entrees_rapport.json').write_text(json.dumps(rap, indent=1))
    print('MODELES', [(j['name'], j['triangles']) for j in jobs if 'Entree' not in j['name']], len(rap), 'entrées refaites')
