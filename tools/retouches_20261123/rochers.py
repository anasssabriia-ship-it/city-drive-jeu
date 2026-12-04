"""Rochers (2026-11-23, l'utilisateur : « en bleu il y a des rochers là-bas, il faut les supprimer ; remplace les autres rochers
par rocher_concarneau_lite.glb ; en bleu ciel c'est une zone vide, mets-y rocher_beach_rocks13_lite.glb avec une fluidité »)
— sur instances.bin, rejouable (appelé à la fin de tools/villas_reference/murs_hauts.py) :
  - rochers d'El Hank et d'Anfa (SM_Rocher_Bloc / SM_Rocher_Dalle, sortes tree_rochers_elhank / _anfa) : supprimés dans le
    tracé bleu 20 (+ 3 m) ; les autres deviennent SM_Rocher_Concarneau (rocher de 9,4 x 11,6 x 1,75 m à l'échelle 1) à
    la même place, même cap, taille ramenée à celle du bloc d'origine (plus long côté), un peu plus haut, enfoncé ;
  - zones vides (zones_rochers.json) : plaques de sol rocheux SM_Rocher_Plage13 (2,2 x 1,7 x 0,38 m), en nappes qui
    « coulent » : un champ de bruit lissé (somme de gaussiennes à 3 échelles) décide de la densité, les plaques suivent la
    direction des courbes de niveau du champ (allongées dans le sens du flux), plus grandes au cœur des nappes, plus
    petites et clairsemées sur les bords ; posées sur le sol (sol_rochers.npz), légèrement enfoncées.
    python tools/retouches_20261123/rochers.py"""
from pathlib import Path
import json, math, struct, sys
import numpy as np, shapely
from shapely.geometry import shape
from scipy.ndimage import gaussian_filter, map_coordinates
sys.path.insert(0, 'C:/dev/game/tools/villas_reference'); from haies_taillees import lire
ICI = Path(__file__).parent; BIN = Path(r'C:\dev\Casa\Donnees\instances.bin')
SORTES = ('tree_rochers_concarneau', 'tree_rochers_plage')
CONC = dict(L=11.65, base=0.0)           # plus long côté, bas du maillage (preparer_rochers.py : origine au bas)
# (2026-11-23, « mets celui-là ») les blocs du rivage sont désormais SM_Rocher_Nordic (Nordic Beach Rock Formation,
# Megascans, 6,22 x 4,93 x 2,83 m) : même place, même cap, même longueur que le bloc d'origine, hauteur x0,75..1,0.
NORD = dict(L=6.22, H=2.83, nom='SM_Rocher_Nordic')
BLOC_L = {'SM_Rocher_Bloc': 3.3, 'SM_Rocher_Dalle': 5.6}

def matrices(rows):
    a = np.array(rows, float); t = np.radians(a[:, 3]); c, s = np.cos(t), np.sin(t); m = np.zeros((len(a), 12), '<f4')
    m[:, 0] = a[:, 4] * c; m[:, 1] = a[:, 4] * s; m[:, 3] = -a[:, 5] * s; m[:, 4] = a[:, 5] * c; m[:, 8] = a[:, 6]; m[:, 9:12] = a[:, :3] * 100
    return m

def appliquer(chemin=BIN):
    Z = json.loads((ICI / 'zones_rochers.json').read_text()); sans = shape(Z['sans_rochers']); vide = shape(Z['vide'])
    shapely.prepare(sans); shapely.prepare(vide)
    S = np.load(ICI / 'sol_rochers.npz'); HAUT, (X0, Y0), RES = S['haut'], S['origine'], float(S['res'])
    def sol(x, y):
        h = map_coordinates(HAUT, [[(y - Y0) / RES], [(x - X0) / RES]], order=1, mode='nearest')[0]
        return float(h) if h > -50 else 0.0
    tete, groupes = lire(chemin.read_bytes()); groupes = [g for g in groupes if g[0][1] not in SORTES]
    rng = np.random.default_rng(23112026); conc = []; st = dict(supprimes=0, concarneau=0)
    garde = []
    for (nom, sorte), m in groupes:
        if sorte not in ('tree_rochers_elhank', 'tree_rochers_anfa') or nom not in BLOC_L: garde.append(([nom, sorte], m)); continue
        x, y = m[:, 9] / 100, m[:, 10] / 100; dedans = shapely.contains_xy(sans, x, y); st['supprimes'] += int(dedans.sum())
        for k in np.nonzero(~dedans)[0]:
            ech = np.linalg.norm(m[k, 0:3]); cap = math.degrees(math.atan2(m[k, 1], m[k, 0]))
            s = BLOC_L[nom] * ech / NORD['L'] * rng.uniform(1.0, 1.25)
            hz = s * rng.uniform(0.75, 1.0)
            z = m[k, 11] / 100 - 0.15 * NORD['H'] * hz
            conc.append([x[k], y[k], z, cap + rng.uniform(-25, 25), s, s * rng.uniform(.85, 1.15), hz])
    groupes = garde; st['concarneau'] = len(conc)
    if conc: groupes.append(([NORD['nom'], 'tree_rochers_concarneau'], matrices(conc)))
    # nappes « fluides » de sol rocheux
    x0, y0, x1, y1 = vide.bounds; R = 2.0; nx, ny = int((x1 - x0) / R) + 2, int((y1 - y0) / R) + 2
    champ = sum(w * gaussian_filter(rng.standard_normal((ny, nx)), sig) for w, sig in ((1.0, 14), (0.55, 6), (0.25, 2.5)))
    champ = (champ - champ.mean()) / champ.std()
    gy, gx = np.gradient(gaussian_filter(champ, 3))
    plaques = []; pas = 4.8
    for yy in np.arange(y0, y1, pas):
        for xx in np.arange(x0, x1, pas):
            x = xx + rng.uniform(-.45, .45) * pas; y = yy + rng.uniform(-.45, .45) * pas
            if not vide.contains(shapely.Point(x, y)): continue
            i, j = (y - y0) / R, (x - x0) / R
            c = map_coordinates(champ, [[i], [j]], order=1)[0]
            bord = min(1.0, vide.exterior.distance(shapely.Point(x, y)) / 6.0) if vide.geom_type == 'Polygon' else min(1.0, vide.boundary.distance(shapely.Point(x, y)) / 6.0)
            p = 1 / (1 + math.exp(-(c - 0.05) * 3.2)) * (0.35 + 0.65 * bord)
            if rng.random() > p: continue
            # sens du flux : le long des lignes de niveau du champ
            g1 = map_coordinates(gx, [[i], [j]], order=1)[0]; g2 = map_coordinates(gy, [[i], [j]], order=1)[0]
            cap = math.degrees(math.atan2(g1, -g2)) + rng.uniform(-30, 30)
            k = (2.1 + 2.0 * max(0.0, min(1.0, (c + 0.6) / 2.0))) * rng.uniform(.85, 1.15) * (0.7 + 0.3 * bord)
            hz = k * rng.uniform(.55, .85)
            z = sol(x, y) - 0.06 * hz
            plaques.append([x, y, z, cap, k * rng.uniform(1.05, 1.3), k, hz])
    st['plaques'] = len(plaques)
    if plaques: groupes.append((['SM_Rocher_Plage13', 'tree_rochers_plage'], matrices(plaques)))
    out = bytearray(tete); struct.pack_into('<I', out, 8, len(groupes))
    for noms, m in groupes:
        for t_ in noms: b = t_.encode(); out += struct.pack('<H', len(b)) + b
        out += struct.pack('<I', len(m)) + m.astype('<f4').tobytes()
    chemin.write_bytes(out); print('rochers :', st); return st

def vers_nordic(chemin=BIN):
    """Conversion sur place des rochers Concarneau déjà posés (instances.bin actuel) en Nordic, avec les mêmes règles."""
    tete, groupes = lire(chemin.read_bytes()); rng = np.random.default_rng(23112027); out = []; n = 0
    for (nom, sorte), m in groupes:
        if nom == 'SM_Rocher_Concarneau':
            rows = []
            for k in range(len(m)):
                sx = math.hypot(m[k, 0], m[k, 1]); cap = math.degrees(math.atan2(m[k, 1], m[k, 0])); sz = m[k, 8]
                sol = m[k, 11] / 100 + 0.25 * 1.75 * sz                  # sol d'origine (z = sol - 0,25 x 1,75 x hz)
                s = sx * CONC['L'] / NORD['L']; hz = s * rng.uniform(0.75, 1.0)
                rows.append([m[k, 9] / 100, m[k, 10] / 100, sol - 0.15 * NORD['H'] * hz, cap, s, s * rng.uniform(.85, 1.15), hz])
            m = matrices(rows); nom = NORD['nom']; n += len(rows)
        out.append(([nom, sorte], m))
    o = bytearray(tete); struct.pack_into('<I', o, 8, len(out))
    for noms, m in out:
        for t_ in noms: bb = t_.encode(); o += struct.pack('<H', len(bb)) + bb
        o += struct.pack('<I', len(m)) + m.astype('<f4').tobytes()
    chemin.write_bytes(o); print('rochers -> Nordic :', n)

if __name__ == '__main__': appliquer()
