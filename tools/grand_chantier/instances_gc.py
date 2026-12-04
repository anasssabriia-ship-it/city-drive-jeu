"""Grand chantier (2026-11-24) sur instances.bin, rejouable (appelé à la fin de tools/retouches_20261123/instances.py) :
  - palmiers longs (lot A, #11 / #12) : palmier de la corniche tree_18 (3 morceaux SM_I_w0wk67 / 228l6f / x6wsuy, mêmes
    matrices, échelle 1,72 = 25 m), sorte « tree_grand_chantier » (refaite à chaque passage) ; plantes déjà posées à moins
    de 2,5 m d'un nouveau palmier retirées ;
  - plantes posées sur la chaussée rendue (chaussee_<lot>.json) ou sous les terre-pleins neufs : retirées ;
  - lot B (couverture_B.py -> rochers_B.npz) : rochers déjà posés retirés dans rochers_B_vider.json (#4, bande de #5, zones
    couvertes), puis nappe jointive SM_Rocher_Plage13 (sorte tree_rochers_plage_gc) et Concarneau le long de #5
    (tree_rochers_concarneau_gc).
    python tools/grand_chantier/instances_gc.py"""
from pathlib import Path
import json, math, struct, sys, shutil
import numpy as np, shapely
from shapely.geometry import shape, Polygon
ICI = Path(__file__).parent
sys.path.insert(0, 'C:/dev/game/tools/villas_reference'); from haies_taillees import lire
BIN = Path(r'C:\dev\Casa\Donnees\instances.bin'); SORTE = 'tree_grand_chantier'
SORTES_GC = (SORTE, 'tree_rochers_plage_gc', 'tree_rochers_concarneau_gc', 'tree_grand_chantier_canaries', 'tree_grand_chantier_fosses')
PALMIER = ('SM_I_w0wk67', 'SM_I_228l6f', 'SM_I_x6wsuy'); ECH = 1.72

def ecrire(chemin, tete, groupes):
    o = bytearray(tete); struct.pack_into('<I', o, 8, len(groupes))
    for noms, m in groupes:
        for t_ in noms: bb = t_.encode(); o += struct.pack('<H', len(bb)) + bb
        o += struct.pack('<I', len(m)) + np.asarray(m, '<f4').tobytes()
    chemin.write_bytes(o)

def rangs(pal):
    m = np.zeros((len(pal), 12), '<f4')
    for i, p in enumerate(pal):
        t = math.radians(p['cap']); e = ECH if p['grand'] else ECH * 19 / 25; c, s = math.cos(t), math.sin(t)
        m[i, [0, 1, 3, 4, 8]] = (e * c, e * s, -e * s, e * c, e); m[i, 9:12] = (p['x'] * 100, p['y'] * 100, p['z'] * 100)
    return m

def appliquer(chemin=BIN):
    tete, groupes = lire(chemin.read_bytes()); groupes = [g for g in groupes if g[0][1] not in SORTES_GC]
    if (ICI / 'rochers_B_vider.json').exists():                        # (lot B) rochers déjà posés dans les zones refaites
        VB = shape(json.loads((ICI / 'rochers_B_vider.json').read_text())); shapely.prepare(VB); nb = 0; g2 = []
        for (a, b), m in groupes:
            if b.startswith('tree_rochers') and len(m):
                k = shapely.contains_xy(VB, m[:, 9] / 100, m[:, 10] / 100); nb += int(k.sum()); m = m[~k]
            g2.append(((a, b), m))
        groupes = g2; print('lot B : %d rochers retirés' % nb)
    pal = []
    for f in sorted(ICI.glob('palmiers_*.json')):
        if f.name not in ('palmiers_10.json', 'palmiers_fosses.json'): pal += json.loads(f.read_text())
    libres = [Polygon(t['poly'], t['trous']).buffer(0) for f in sorted(ICI.glob('chaussee_*.json')) for t in json.loads(f.read_text())['trous']]
    libres += [Polygon(json.loads(f.read_text())['poly']).buffer(0) for f in sorted(ICI.glob('terre_plein_*.json'))]
    mm = Path('C:/dev/game/tools/morocco_mall/plan.json')                # (lot E) tout ce qui est posé sous le nouveau Morocco Mall
    MALL_ACTIF = False                                                   # (2026-11-24 : « reviens à la version précédente, on le fera après »)
    if MALL_ACTIF and mm.exists():
        Pm = json.loads(mm.read_text()); vid = [Polygon(Pm['batiment']), Polygon(Pm['lagune'])] + [shapely.Point(*Pm[k]['c']).buffer(Pm[k]['r']) for k in ('sphere', 'chapiteau')]
        libres.append(shapely.union_all(vid).buffer(1.0))
    if (ICI / 'grillage_19_21.json').exists():                          # (#19-#21) arbres restés hors de l'enceinte redressée
        G = json.loads((ICI / 'grillage_19_21.json').read_text()); près = shapely.union_all([shapely.LineString(l).buffer(15) for l in G['lignes']])
        libres.append(shape(G['ancienne']).difference(shape(G['nouvelle'])).union(shapely.union_all([shapely.LineString(l).buffer(0.8) for l in G['lignes']])).intersection(près))
    Z = shapely.union_all(libres + [shapely.Point(p['x'], p['y']).buffer(2.5) for p in pal]).buffer(0.5) if libres or pal else Polygon()
    shapely.prepare(Z); n = 0; out = []
    for (a, b), m in groupes:
        if (b.startswith('tree') or b.startswith('median')) and b != 'tree_pit' and len(m) and not Z.is_empty:   # (fosses gardées)
            k = shapely.contains_xy(Z, m[:, 9] / 100, m[:, 10] / 100); n += int(k.sum()); m = m[~k]
        out.append(([a, b], m))
    if MALL_ACTIF and mm.exists():
        Zm = shapely.union_all(vid).buffer(1.0); shapely.prepare(Zm); nm = 0; o2 = []
        for (a, b), m in out:
            if len(m) and b not in SORTES_GC:
                k = shapely.contains_xy(Zm, m[:, 9] / 100, m[:, 10] / 100); nm += int(k.sum()); m = m[~k]
            o2.append(([a, b], m))
        out = o2; print('Morocco Mall : %d instances retirées sous le bâtiment' % nm)
    for f, sorte_ in (('palmiers_10.json', 'tree_grand_chantier_canaries'), ('palmiers_fosses.json', 'tree_grand_chantier_fosses')):
        if (ICI / f).exists():                                           # palmiers des Canaries (#10 jardin, fosses d'arbres vides)
            pc = json.loads((ICI / f).read_text()); m = np.zeros((len(pc), 12), '<f4')
            for i, p in enumerate(pc):
                t = math.radians(p['cap']); e = p['ech']; m[i, [0, 1, 3, 4, 8]] = (e * math.cos(t), e * math.sin(t), -e * math.sin(t), e * math.cos(t), e); m[i, 9:12] = (p['x'] * 100, p['y'] * 100, p['z'] * 100)
            out.append((['SM_ClotureJardin_PalmierCanaries', sorte_], m)); print(f, len(pc))
    tj = Path('C:/dev/game/tools/clotures_villas/trottoirs.json')          # (2026-11-24) dallage rose des villas régénéré
    if tj.exists():
        out = [g_ for g_ in out if g_[0][1] != 'kit_trottoir_villa']
        for t_ in json.loads(tj.read_text())['poses']:
            m = np.zeros((1, 12), '<f4'); m[0, [0, 4, 8]] = 1; m[0, 9:12] = (t_['x'] * 100, t_['y'] * 100, 0); out.append(([t_['nom'], 'kit_trottoir_villa'], m))
    rj = Path('C:/dev/game/tools/ilots_ville/retires.json')                # (2026-11-24) îlots « sans sens » retirés en ville
    if rj.exists():
        Zi = shape(json.loads(rj.read_text())['emprise']).buffer(0.3); shapely.prepare(Zi); ni = 0; o2 = []
        fj = rj.with_name('feux_deplaces.json'); FEUX = json.loads(fj.read_text()) if fj.exists() else {}
        for (a, b), m in out:
            if len(m) and b not in SORTES_GC and not b.startswith('trafficlight'):
                k = shapely.contains_xy(Zi, m[:, 9] / 100, m[:, 10] / 100); ni += int(k.sum()); m = m[~k]
            elif len(m) and b.startswith('trafficlight') and FEUX:                 # feux déplacés sur le trottoir voisin
                m = m.copy()
                for i in range(len(m)):
                    nv = FEUX.get('%d,%d' % (round(float(m[i, 9])), round(float(m[i, 10]))))
                    if nv: m[i, 9:12] = nv
            o2.append(([a, b], m))
        out = o2; print('îlots retirés : %d objets posés dessus retirés' % ni)
    _ZONES = json.loads(Path('C:/dev/game/tools/zone24/zones.json').read_text()) if Path('C:/dev/game/tools/zone24/zones.json').exists() else []
    for ej in [Path('C:/dev/game') / z['assets'] / 'emprises.json' for z in _ZONES] + [Path('C:/dev/game/assets/enceinte_25_28/emprise.json')]:   # (2026-11-25) quartiers en rangées (#24, #29/#30...) + enceinte #25..#28
      if ej.exists():
        Ze = shape(json.loads(ej.read_text())).buffer(0.5); shapely.prepare(Ze); nz = 0; o2 = []
        for (a, b), m in out:
            if len(m):
                k = shapely.contains_xy(Ze, m[:, 9] / 100, m[:, 10] / 100); nz += int(k.sum()); m = m[~k]
            o2.append(([a, b], m))
        out = o2; print('%s : %d objets retirés' % (ej.parent.name, nz))
    for zj in [Path('C:/dev/game') / z['json'] for z in _ZONES]:     # (2026-11-25) anciens bâtiments instanciés (sorte « batiment »)
      if zj.exists():                                                    # restés entre / devant les rangées des quartiers : retirés
        _z = json.loads(zj.read_text()); Zb = (shape(_z['vider']) if 'vider' in _z else Polygon(_z['pts'])).buffer(1.0); shapely.prepare(Zb); nb = 0; o2 = []
        for (a, b), m in out:
            if b == 'batiment' and len(m):
                k = shapely.contains_xy(Zb, m[:, 9] / 100, m[:, 10] / 100); nb += int(k.sum()); m = m[~k]
            o2.append(([a, b], m))
        out = o2; print('%s : %d bâtiments instanciés retirés' % (zj.stem, nb))
    if pal:
        r = rangs(pal); out += [([nom, SORTE], r) for nom in PALMIER]
    if (ICI / 'rochers_B.npz').exists():
        sys.path.insert(0, 'C:/dev/game/tools/retouches_20261123'); from rochers import matrices
        d = np.load(ICI / 'rochers_B.npz')
        if len(d['plaques']): out.append((['SM_Rocher_Plage13', 'tree_rochers_plage_gc'], matrices(d['plaques'])))
        if len(d['concarneau']): out.append((['SM_Rocher_Concarneau', 'tree_rochers_concarneau_gc'], matrices(d['concarneau'])))
        print('lot B : %d plaques, %d Concarneau' % (len(d['plaques']), len(d['concarneau'])))
    ecrire(chemin, tete, out); print('grand chantier : %d plantes retirées, %d palmiers posés' % (n, len(pal)))

if __name__ == '__main__':
    sv = BIN.with_name(BIN.name + '.bak-20261124-grand-chantier')
    if not sv.exists(): shutil.copy2(BIN, sv)
    appliquer()
