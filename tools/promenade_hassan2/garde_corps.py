"""Garde-corps de la promenade Hassan II d'après la photo de l'utilisateur (resultats_codex/48372754_….jpg, 2026-11-21) :
muret bas en béton beige (0,40 m au-dessus du dallage, 0,36 m d'épaisseur, arêtes chanfreinées) et garde-corps en métal
sombre : montants plats inclinés vers la mer, main courante ronde, deux lisses. Module de 2 m (x -1..1), +z = côté mer,
base au sol (0), dallage à 0,21 m. Sortie tools/clotures_villas/modeles/GardeCorpsCorniche.glb + job modeles.json
(rôles gc_beton / gc_metal -> ClotureVillasAffinage/M_Role_*, promenade_hassan2/unreal.py).
    python tools/promenade_hassan2/garde_corps.py"""
from pathlib import Path
import json, math, sys
import numpy as np
sys.path.insert(0, r'C:\dev\game\tools\clotures_villas'); sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts')
from mesh_builder import Builder
import modeliser as M
DALLE = 0.21; H_MUR = DALLE + 0.40; E_MUR = 0.36; L = 2.0
b = Builder((0, 0))

def prisme(role, section, x0, x1):
    """extrusion le long de x d'une section [(z, y), ...] (sens trigo vue depuis +x)."""
    S = np.array(section, float); n = len(S); P, N, UV, I = [], [], [], []
    for k in range(n):                                              # faces latérales
        (z0, y0), (z1, y1) = S[k], S[(k + 1) % n]; e = np.array([0, y1 - y0, z1 - z0]); nn = np.array([0, e[2], -e[1]])
        nn = nn / (np.linalg.norm(nn) + 1e-9); o = len(P); ln = math.hypot(z1 - z0, y1 - y0)
        P += [[x0, y0, z0], [x1, y0, z0], [x1, y1, z1], [x0, y1, z1]]; N += [nn] * 4
        UV += [[x0, 0], [x1, 0], [x1, ln], [x0, ln]]; I += [[o, o + 2, o + 1], [o, o + 3, o + 2]]
    for x, sgn in ((x0, -1), (x1, 1)):                              # bouts
        o = len(P); P += [[x, y, z] for z, y in S]; N += [[sgn, 0, 0]] * n; UV += [[z, y] for z, y in S]
        for k in range(1, n - 1): I.append([o, o + k + 1, o + k] if sgn < 0 else [o, o + k, o + k + 1])
    M.ajoute(b, role, np.array(P), np.array(N), np.array(UV), np.array(I))

def barre(role, a, c, w, h):
    """barre de section w (horizontal, en travers) x h de a à c (points [x, y, z])."""
    a, c = np.array(a, float), np.array(c, float); t = c - a; Lb = np.linalg.norm(t); t /= Lb
    u = np.cross(t, [0, 1, 0]); u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array([0, 0, 1.0]); v = np.cross(u, t)
    cs = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    P, N, I = [], [], []
    for k in range(4):
        (p0, q0), (p1, q1) = cs[k], cs[(k + 1) % 4]; nn = u * (p0 + p1) + v * (q0 + q1); nn /= np.linalg.norm(nn)
        o = len(P); P += [a + u * p0 + v * q0, c + u * p0 + v * q0, c + u * p1 + v * q1, a + u * p1 + v * q1]; N += [nn] * 4
        I += [[o, o + 1, o + 2], [o, o + 2, o + 3]]
    M.ajoute(b, role, np.array(P), np.array(N), np.zeros((len(P), 2)), np.array(I))

# muret : section chanfreinée (z en travers, y hauteur)
e, c = E_MUR / 2, 0.035
prisme('gc_beton', [(-e, -0.05), (e, -0.05), (e, H_MUR - c), (e - c, H_MUR), (-e + c, H_MUR), (-e, H_MUR - c)], -L / 2, L / 2)
# garde-corps : montants tous les 1 m, inclinés de 14° vers la mer (+z), 1,0 m de haut
INC = math.radians(14); HM = 1.0; Z0 = 0.06
for x in (-0.5, 0.5):
    pied = [x, H_MUR, Z0]; tete = [x, H_MUR + HM * math.cos(INC), Z0 + HM * math.sin(INC)]
    barre('gc_metal', pied, tete, 0.06, 0.018)
    barre('gc_metal', pied, [x, H_MUR + 0.004, Z0 + 0.09], 0.09, 0.012)          # platine
def le_long(f):                                                       # point de la ligne inclinée à la fraction f de hauteur
    return H_MUR + HM * math.cos(INC) * f, Z0 + HM * math.sin(INC) * f
for f, d in ((1.0, 0.05), (0.62, 0.025), (0.28, 0.025)):              # main courante + deux lisses (continues entre modules)
    y, z = le_long(f); barre('gc_metal', [-L / 2, y, z], [L / 2, y, z], d, d)
tris = b.save(M.OUT / 'GardeCorpsCorniche.glb')
J = M.ICI / 'modeles.json'; jobs = [j for j in json.loads(J.read_text()) if j['name'] != 'SM_GardeCorps_Corniche']
jobs.append(dict(name='SM_GardeCorps_Corniche', source=str(M.OUT / 'GardeCorpsCorniche.glb'), kind='mur', triangles=tris)); J.write_text(json.dumps(jobs, indent=1))
print('GardeCorpsCorniche', tris, 'triangles')
