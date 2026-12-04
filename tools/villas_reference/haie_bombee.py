"""Haie bombée et naturelle au-dessus des murets (comme la photo réelle d'Anfa), à la place de la haie taillée au carré :
le feuillage de assets/plants/haie_haute.glb déformé en boudin irrégulier (2 m x ~0,75 m x ~0,85 m) — section arrondie,
plus large à mi-hauteur, dessus bosselé (bosses de 0,4-0,8 m), bouts arrondis — normales lissées vers l'extérieur.
Sortie : tools/clotures_villas/modeles/HaieBombee.glb + job dans tools/clotures_villas/modeles.json.
    python tools/villas_reference/haie_bombee.py"""
from pathlib import Path
import sys, json, math
import numpy as np
sys.path.insert(0, r'C:\dev\game\tools\clotures_villas'); sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts')
from mesh_builder import Builder
import modeliser as M
rng = np.random.default_rng(1121); b = Builder((0, 0))
ph = rng.uniform(0, 6.3, 4)
for r, p, n, uv, ids in M.geometrie(M.PLANTES / 'haie_haute.glb'):
    x = np.clip(p[:, 0] / 1.02, -1.05, 1.05); y = np.clip(p[:, 2] / .5, -1.1, 1.1); z = np.clip(p[:, 1] / .87, 0, 1.05)
    X = x * 1.0
    bosse = 1 + .12 * np.sin(X * 3.3 + ph[0]) + .07 * np.sin(X * 7.9 + ph[1]) + .035 * np.sin(X * 15 + ph[2])   # dessus bosselé
    H = .85 * bosse
    e = np.clip((np.abs(x) - .55) / .52, 0, 1); bout = np.clip(np.sqrt(1 - e ** 2), .35, 1)                                          # bouts arrondis
    Z = z * H * (1 - .45 * np.clip(np.abs(y), 0, 1) ** 2 * z ** 3) * (.45 + .55 * bout)                       # arêtes du dessus arrondies
    Y = y * .37 * (1 + .35 * np.sin(np.pi * np.clip(z, 0, 1)) - .15 * z ** 2) * bout * (1 + .06 * np.sin(X * 6 + ph[3]))
    q = np.c_[X, Z, Y]
    # normales : 70 % vers l'extérieur depuis l'axe du boudin (à 40 % de la hauteur), 30 % d'origine
    c = np.c_[X, .4 * H * bout, np.zeros_like(X)]; rad = q - c; rad[:, 0] *= .25
    rad /= np.linalg.norm(rad, axis=1, keepdims=True) + 1e-9
    nn = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9); nn *= np.sign((nn * rad).sum(1, keepdims=True) + 1e-6)
    nn = .7 * rad + .3 * nn; nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
    M.ajoute(b, r, q, nn, uv, ids)
p = M.OUT / 'HaieBombee.glb'; tris = b.save(p)
J = M.ICI / 'modeles.json'; jobs = [j for j in json.loads(J.read_text()) if j['name'] != 'SM_ClotureJardin_HaieBombee']
jobs.append(dict(name='SM_ClotureJardin_HaieBombee', source=str(p), kind='vegetation', triangles=tris)); J.write_text(json.dumps(jobs, indent=1))
print('HaieBombee', tris, 'triangles')
