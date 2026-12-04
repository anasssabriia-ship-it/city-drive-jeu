# Terre-pleins à bouts arrondis (2026-11-12, demande de l'utilisateur : « les trottoirs doivent finir avec un arc et le
# gazon doit avoir la même forme »). Refait le corps du terre-plein du jeu (src/median.js : gazon sur le dessus, bordure
# de 22 cm sur les bords, face de la bordure jusqu'à la route) pour tous les terre-pleins du modèle (assets/median/
# median.json, sidi_mohammed.json, moulay_youssef.json), mais chaque bout est un demi-cercle (rayon = demi-largeur) et
# le gazon suit l'arc concentrique, 22 cm en retrait. Les coins libérés par l'arc (la route est découpée sous le
# terre-plein carré) : le terre-plein est d'abord prolongé jusqu'au bout du pavé des tuiles qui dépassait (mesuré
# par terre_plein_bouts.py), puis fermé par un arc (flèche ≤ 1,5 m) : le pavé carré est entièrement recouvert.
# Écrit export_unreal_systemes/reperes_traites/SM_sys_median_corps.glb (même origine que sys_median_corps.glb) ;
# import : terre_plein_import.py (Unreal).
import json, math, os, struct
import numpy as np

JEU = r'C:\dev\game'
SORTIE = os.path.join(JEU, 'export_unreal_systemes', 'reperes_traites', 'SM_sys_median_corps.glb')
ORIGINE = (12.71368, 0.0, 703.67908)
ROAD_Y, HAUT, CURB = 0.05, 0.18, 0.22
TOP = ROAD_Y + HAUT
LAWN_U, LAWN_V = 3.2, 1.4

BOUTS = {(b['fichier'], b['segment'], b['bout']): b for b in json.load(open(os.path.join(JEU, 'export_unreal_systemes', 'bouts_terre_pleins.json')))}
FLECHE_MAX = 1.5      # m : l'arc avance au plus de 1,5 m au-delà du bout du pavé
PROLONGEMENT_MAX = 4.0

def segments():
    """(ligne prolongée, demi-largeurs, longueur droite ajoutée et flèche de l'arc à chaque bout)."""
    out = []
    for f in ('median', 'sidi_mohammed', 'moulay_youssef'):
        d = json.load(open(os.path.join(JEU, 'assets', 'median', f + '.json')))
        for k, s in enumerate(d.get('segments') or [{'line': d['line'], 'widths': [d['width']] * len(d['line'])}]):
            ligne, demi = np.array(s['line'], float), np.array(s['widths'], float) / 2
            bouts = []
            for bout in (0, 1):
                info = BOUTS.get((f, k, bout), {})
                ext = info.get('prolongement', 0.0)
                if ext > PROLONGEMENT_MAX: ext = 0.0          # le pavé rejoint un autre trottoir : on ne prolonge pas
                h = demi[0] if bout == 0 else demi[-1]
                fleche = min(0.45 * h, FLECHE_MAX)
                p = ligne[0] if bout == 0 else ligne[-1]; q = ligne[1] if bout == 0 else ligne[-2]
                t = (p - q) / np.linalg.norm(p - q)
                pts = [p + t * (ext + fleche)]
                if bout == 0: ligne = np.vstack([pts, ligne]); demi = np.concatenate([[h], demi])
                else: ligne = np.vstack([ligne, pts]); demi = np.concatenate([demi, [h]])
                bouts.append((ext, fleche))
            out.append((ligne, demi, bouts))
    return out

def echantillons(ligne, demi, fl0, fl1):
    """Points le long de la ligne : tous les 0,5 m, tous les 5 cm près des bouts ; (s, x, z, demi, normale)."""
    seg = np.linalg.norm(np.diff(ligne, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)]); L = cum[-1]
    s = set(np.arange(0, L, 0.5).tolist()) | {L} | set(cum.tolist())
    for a in np.arange(0, 6, 0.05): s.add(min(a, L)); s.add(max(L - a, 0))
    s = np.array(sorted(s))
    x = np.interp(s, cum, ligne[:, 0]); z = np.interp(s, cum, ligne[:, 1]); h = np.interp(s, cum, demi)
    # normale (direction entre voisins, calculée sur la ligne d'origine pour ne pas tordre les bouts)
    dx = np.gradient(x); dz = np.gradient(z); n = np.hypot(dx, dz); n[n == 0] = 1
    nx, nz = -dz / n, dx / n
    return s, x, z, h, nx, nz, L

class Maillage:
    def __init__(self): self.p, self.n, self.uv = [], [], []
    def tri(self, a, b, c, ua, ub, uc, vers):
        a, b, c = np.array(a), np.array(b), np.array(c)
        nn = np.cross(b - a, c - a)
        if np.dot(nn, vers) < 0: b, c, ub, uc = c, b, uc, ub; nn = -nn
        l = np.linalg.norm(nn)
        if l < 1e-9: return
        nn = nn / l
        for p, u in ((a, ua), (b, ub), (c, uc)): self.p.append(p); self.n.append(nn); self.uv.append(u)
    def quad(self, a, b, c, d, ua, ub, uc, ud, vers):
        self.tri(a, b, c, ua, ub, uc, vers); self.tri(a, c, d, ua, uc, ud, vers)

gazon, bordure, route = Maillage(), Maillage(), Maillage()
HAUT_V = np.array([0, 1, 0])
for ligne, demi, ((ext0, fl0), (ext1, fl1)) in segments():
    s, x, z, h, nx, nz, L = echantillons(ligne, demi, fl0, fl1)
    def larg(i):
        """demi-largeur extérieure (arc de cercle de flèche fl aux bouts) et du gazon (arc concentrique, 22 cm dedans)."""
        w, g = h[i], h[i] - CURB
        for e, fl in ((s[i], fl0), (L - s[i], fl1)):
            hh = h[i]
            R = (hh * hh + fl * fl) / (2 * fl)
            if e < fl: w = min(w, math.sqrt(max(R * R - (R - e) ** 2, 0)))
            if e < R: g = min(g, math.sqrt(max((R - CURB) ** 2 - (R - e) ** 2, 0)))
        return w, max(g, 0.0)
    W = [larg(i) for i in range(len(s))]
    P = lambda i, off, y: (x[i] + nx[i] * off, y, z[i] + nz[i] * off)
    for i in range(len(s) - 1):
        (w0, g0), (w1, g1) = W[i], W[i + 1]
        s0, s1 = s[i], s[i + 1]
        if g0 > 0 or g1 > 0:
            gazon.quad(P(i, -g0, TOP), P(i + 1, -g1, TOP), P(i + 1, g1, TOP), P(i, g0, TOP),
                       (s0 / LAWN_U, -g0 / LAWN_V), (s1 / LAWN_U, -g1 / LAWN_V), (s1 / LAWN_U, g1 / LAWN_V), (s0 / LAWN_U, g0 / LAWN_V), HAUT_V)
        for sg in (-1, 1):
            bordure.quad(P(i, sg * g0, TOP + 0.01), P(i + 1, sg * g1, TOP + 0.01), P(i + 1, sg * w1, TOP + 0.01), P(i, sg * w0, TOP + 0.01),
                         (s0, 0), (s1, 0), (s1, 0.25), (s0, 0.25), HAUT_V)
            e0, e1 = P(i, sg * w0, ROAD_Y - 0.05), P(i + 1, sg * w1, ROAD_Y - 0.05)
            f0, f1 = P(i, sg * w0, TOP + 0.01), P(i + 1, sg * w1, TOP + 0.01)
            dehors = np.array([nx[i] * sg, 0, nz[i] * sg])
            dl = np.array(e1) - np.array(e0); dl[1] = 0
            if np.linalg.norm(dl) > 1e-6:
                t = dl / np.linalg.norm(dl); cand = np.array([t[2], 0, -t[0]])
                dehors = cand if np.dot(cand, dehors) >= 0 else -cand
            bordure.quad(e0, e1, f1, f0, (s0, 0), (s1, 0), (s1, 0.25), (s0, 0.25), dehors)

# ---------------------------------------------------------------- glb (positions du monde, noeud décalé de -origine)
corps, vues, acces, mailles, noeuds = bytearray(), [], [], [], []
def ajouter(tab, typ, mn=False):
    global corps
    a = np.asarray(tab, np.float32); off = len(corps); corps += a.tobytes()
    while len(corps) % 4: corps += b'\0'
    vues.append({'buffer': 0, 'byteOffset': off, 'byteLength': a.nbytes, 'target': 34962})
    d = {'bufferView': len(vues) - 1, 'componentType': 5126, 'count': len(a), 'type': typ}
    if mn: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
    acces.append(d); return len(acces) - 1
noms = ['M_1uh6xkr', 'M_slpurm', 'M_102865n']
for k, m in enumerate((gazon, bordure, route)):
    if not m.p: continue
    p = ajouter(m.p, 'VEC3', True); n = ajouter(m.n, 'VEC3'); uv = ajouter(m.uv, 'VEC2')
    mailles.append({'primitives': [{'attributes': {'POSITION': p, 'NORMAL': n, 'TEXCOORD_0': uv}, 'material': k}]})
    noeuds.append({'name': 'SM_sys_median_corps', 'mesh': len(mailles) - 1, 'translation': [-ORIGINE[0], -ORIGINE[1], -ORIGINE[2]]})
gl = {'asset': {'version': '2.0', 'generator': 'terre_plein_arrondi.py'}, 'scene': 0, 'scenes': [{'name': 'SM_sys_median_corps', 'nodes': list(range(len(noeuds)))}],
      'nodes': noeuds, 'meshes': mailles, 'materials': [{'name': n, 'doubleSided': True} for n in noms],
      'buffers': [{'byteLength': len(corps)}], 'bufferViews': vues, 'accessors': acces}
j = json.dumps(gl).encode('utf8')
while len(j) % 4: j += b' '
glb = b'glTF' + struct.pack('<II', 2, 12 + 8 + len(j) + 8 + len(corps)) + struct.pack('<I', len(j)) + b'JSON' + j + struct.pack('<I', len(corps)) + b'BIN\0' + bytes(corps)
open(SORTIE, 'wb').write(glb)
print('terre-pleins arrondis :', len(gazon.p) // 3, 'triangles de gazon,', len(bordure.p) // 3, 'de bordure,', len(route.p) // 3, "d'asphalte ->", SORTIE)
