"""Clôtures des villas comme la capture validée par l'utilisateur (comparaisons/villas_photo_20261119/passe6/005_m04_haut.png),
murs plus hauts (2026-11-20) — sur C:/dev/Casa/Donnees/instances.bin (après haies_taillees.py) :
  - MurBas / PilierChapeau x1,35 en hauteur (haut du muret 1,89 -> 2,48 m, comme les entrées) ; haies taillées +0,59 m ;
  - retombées de verdure côté rue remises (sauvegarde *.bak-20261120-haies), +0,59 m ;
  - bac planté au pied des murs côté rue qui n'en ont pas : bordure blanche à 1,35 m du mur + crotons / agaves / buissons ;
  - palmiers de rue des villas (tree_villa_rue) recentrés sur leur carreau de trottoir (tree_pit le plus proche).
Rejouable : repart de la sauvegarde *.bak-20261120-murs (état après haies_taillees.py).
    python tools/villas_reference/murs_hauts.py"""
from pathlib import Path
import struct, shutil, collections, pickle, ast, sys
import numpy as np, shapely
from shapely.geometry import shape
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).parent)); from haies_taillees import lire
BIN = Path(r'C:\dev\Casa\Donnees\instances.bin'); RC = Path(r'C:\dev\game\resultats_codex')
F = 1.35; DZ = 59.0; SORTE_BAC = 'median_bac_villa'; SORTE_BORD = 'kit_bac_villa'

def ecrire(chemin, tete, groupes):
    out = bytearray(tete); struct.pack_into('<I', out, 8, len(groupes))
    for noms, m in groupes:
        for t in noms: b = t.encode(); out += struct.pack('<H', len(b)) + b
        out += struct.pack('<I', len(m)) + m.astype('<f4').tobytes()
    chemin.write_bytes(out)

def poses(rows):
    a = np.array(rows, float); t = np.radians(a[:, 3]); c, s = np.cos(t), np.sin(t); m = np.zeros((len(a), 12), '<f4')
    m[:, 0] = a[:, 4] * c; m[:, 1] = a[:, 4] * s; m[:, 3] = -a[:, 5] * s; m[:, 4] = a[:, 5] * c; m[:, 8] = a[:, 6]; m[:, 9:12] = a[:, :3]
    return m

def appliquer(chemin=BIN, nouvelle_base=False):
    sv = chemin.with_name(chemin.name + '.bak-20261120-murs')
    if nouvelle_base or not sv.exists(): shutil.copy2(chemin, sv)     # installer.py : base = état après jardins_zones
    tete, groupes = lire(sv.read_bytes()); groupes = [g for g in groupes if g[0][1] not in (SORTE_BAC, SORTE_BORD, 'kit_trottoir_villa')]
    # (2026-11-21) groupes ajoutés par d'autres scripts APRÈS la sauvegarde de base (sinon perdus à chaque relance :
    # la bordure de la promenade de Codex, 671 pièces, l'a été) : repris de la version courante, ou de la sauvegarde -lierre
    GARDER = ('kit_bordure_promenade',)
    _src = chemin if any(b in GARDER for (a, b), m in lire(chemin.read_bytes())[1]) else chemin.with_name(chemin.name + '.bak-20261121-lierre')
    _gardes = [([a, b], m) for (a, b), m in lire(_src.read_bytes())[1] if b in GARDER] if _src.exists() else []
    groupes = [g for g in groupes if g[0][1] not in GARDER] + _gardes
    import json                                                       # trottoirs régénérés (tools/clotures_villas/trottoirs.py)
    for t in json.loads(Path('C:/dev/game/tools/clotures_villas/trottoirs.json').read_text())['poses']:
        groupes.append(([t['nom'], 'kit_trottoir_villa'], poses([[t['x'] * 100, t['y'] * 100, 0, 0, 1, 1, 1]])))
    st = collections.Counter(); rng = np.random.default_rng(2012)
    # (2026-11-20) balustrades blanches à grille (panneau de 3,4 m à côté du portail) -> même mur que le reste :
    # muret (avant rehausse), piliers aux deux bouts, haie taillée dessus ; la rehausse et le bac sont faits plus bas
    MB, PI, HT, reste = [], [], [], []
    for (a, b), m in groupes:
        if a.startswith('SM_ClotureJardin_Balustrade_') and len(m):
            yaw = np.arctan2(m[:, 1], m[:, 0]); u = np.c_[np.cos(yaw), np.sin(yaw)]; y = np.degrees(yaw)
            for p, uu, yy in zip(m[:, 9:12], u, y):
                MB.append([p[0], p[1], p[2], yy, 1.7, 1, 1.15])
                for s in (-1, 1): PI.append([p[0] + s * uu[0] * 170, p[1] + s * uu[1] * 170, p[2], yy, 1, 1, 1.15])
                HT.append([p[0], p[1], 149, yy, 1.77, 1.15, rng.uniform(1.6, 2.0)])
            st['balustrades remplacées'] += len(m)
        else: reste.append(((a, b), m))
    groupes = [([a, b], m) for (a, b), m in reste]
    if MB:
        for nom, rows, so in (('SM_ClotureJardin_MurBas', MB, 'kit_cloture_jardin'), ('SM_ClotureJardin_PilierChapeau', PI, 'kit_cloture_jardin'),
                              ('SM_ClotureJardin_HaieTaillee', HT, 'median_cloture_jardin')):
            groupes.append(([nom, so + '_bal'], poses(rows)))
    # (2026-11-20) murs des maillages de jardin de Codex devant les murets (murs_jardins.py) : muret épais par-dessus + haie
    import json
    MJ = json.loads(Path(__file__).with_name('murs_jardins.json').read_text())
    if MJ:
        a_ = np.array(MJ); t_ = np.radians(a_[:, 3]); n_ = np.c_[-np.sin(t_), np.cos(t_)]
        HJ = [[r[0], r[1], 149, r[3], r[4] * 1.04, 1.6, rng.uniform(1.6, 2.0)] for r in MJ]
        RJ = [[r[0] + n[0] * 32, r[1] + n[1] * 32, 83, r[3], r[4] * 2.05, .92, .84 * rng.uniform(.9, 1.15)] for r, n in zip(MJ, n_) if rng.random() < .7]
        groupes.append((['SM_ClotureJardin_MurBas', 'kit_cloture_jardin_mj'], poses(MJ)))
        groupes.append((['SM_ClotureJardin_HaieTaillee', 'median_cloture_jardin_mj'], poses(HJ)))
        groupes.append((['SM_ClotureJardin_Retombee', 'median_agave_jardin_mj'], poses(RJ)))   # (rehausse +0,59 m appliquée plus bas)
        st['murs de jardin recouverts'] = len(MJ)
        devant = cKDTree(a_[:, :2])
    else: devant = None
    pits = cKDTree(np.concatenate([m for (a, b), m in groupes if a == 'SM_I_1x84bq4'])[:, 9:11])
    for (a, b), m in groupes:
        if a in ('SM_ClotureJardin_MurBas', 'SM_ClotureJardin_PilierChapeau'): m[:, 6:9] *= F; st['murs rehaussés'] += len(m)
        elif a == 'SM_ClotureJardin_HaieTaillee' or (a == 'SM_ClotureJardin_Retombee' and b.endswith('_mj')): m[:, 11] += DZ
        elif b == 'tree_villa_rue' and len(m):
            d, i = pits.query(m[:, 9:11]); ok = d < 200; m[ok, 9:11] = pits.data[i[ok]]; st['palmiers recentrés'] += int(ok.sum())
    # retombées remises
    _, avant = lire(chemin.with_name(chemin.name + '.bak-20261120-haies').read_bytes())
    for (a, b), m in avant:
        if a == 'SM_ClotureJardin_Retombee' and len(m): m = m.copy(); m[:, 11] += DZ; groupes.append(([a, b], m)); st['retombées'] += len(m)
    # bacs plantés côté rue
    vs = pickle.loads((RC / 'villas_fideles_catalogue_20261119' / 'plan_parcelles.pkl').read_bytes())['placed']
    vs += pickle.loads((RC / 'villas_zones_rouges_20261119' / 'plan_parcelles.pkl').read_bytes())['placed']
    U = shapely.union_all([shape(ast.literal_eval(v['parcel']) if isinstance(v['parcel'], str) else v['parcel']) for v in vs]); shapely.prepare(U)
    W = np.concatenate([m for (a, b), m in groupes if a == 'SM_ClotureJardin_MurBas'])
    bord = cKDTree(np.concatenate([m for (a, b), m in groupes if a == 'SM_ClotureJardin_Bordure'])[:, 9:11])
    yaw = np.arctan2(W[:, 1], W[:, 0]); n = np.c_[-np.sin(yaw), np.cos(yaw)]; P = W[:, 9:11] / 100; sx = np.hypot(W[:, 0], W[:, 1])
    rue = ~shapely.contains_xy(U, *(P + n * 2.5).T) & shapely.contains_xy(U, *(P - n * 2.5).T)
    d, _ = bord.query(W[:, 9:11]); nouveau = rue & (d > 200)
    if devant is not None:                                            # muret caché derrière un mur de jardin : pas de bac
        dd, _ = devant.query(W[:, 9:11] + n * 100); cache = dd < 220
        mj = np.concatenate([np.full(len(m), b.endswith('_mj')) for (a, b), m in groupes if a == 'SM_ClotureJardin_MurBas'])
        nouveau = (nouveau | (rue & mj)) & ~(cache & ~mj); st['bacs évités derrière un mur de jardin'] = int((cache & ~mj & rue).sum())
    st['murs côté rue'] = int(rue.sum()); st['bacs ajoutés'] = int(nouveau.sum())
    B, PL = [], collections.defaultdict(list)
    for p, nn, y, s in zip(P[nouveau], n[nouveau], np.degrees(yaw[nouveau]), sx[nouveau]):
        c = (p + nn * 1.35) * 100; B.append([c[0], c[1], 17, y, s, 1, 1])
        t = np.array([nn[1], -nn[0]]); L = 2 * s
        for k in range(max(1, int(round(L / 1.4)))):
            q = (p + nn * rng.uniform(.6, .8) + t * ((k + .5) / max(1, int(round(L / 1.4))) - .5) * L * .9) * 100; r = rng.random()
            if r < .5: v = 'ABC'[rng.integers(3)]; kk = rng.uniform(.75, 1.0); PL['SM_ClotureJardin_Croton' + v].append([q[0], q[1], 17, rng.uniform(-180, 180), kk, kk, kk * rng.uniform(1.0, 1.3)])
            elif r < .75: kk = rng.uniform(1.1, 1.5); PL['SM_ClotureJardin_Agave'].append([q[0], q[1], 17, rng.uniform(-180, 180), kk, kk, kk])
            else: kk = rng.uniform(.7, 1.0); PL['SM_ClotureJardin_BuissonDore'].append([q[0], q[1], 17, rng.uniform(-180, 180), kk, kk, kk])
    if B: groupes.append((['SM_ClotureJardin_Bordure', SORTE_BORD], poses(B)))
    # haie taillée sur tout muret côté rue qui n'en a pas (déjà rehaussé : haie posée à 1,49 + 0,59 m)
    H = np.concatenate([m for (a, b), m in groupes if a == 'SM_ClotureJardin_HaieTaillee'])[:, 9:11]
    dh, _ = cKDTree(H).query(W[:, 9:11]); sans = rue & (dh > 150)
    HN = [[w[9], w[10], 149 + DZ, y, s * 1.04, 1.15, rng.uniform(1.6, 2.0)] for w, y, s in zip(W[sans], np.degrees(yaw[sans]), sx[sans])]
    if HN: groupes.append((['SM_ClotureJardin_HaieTaillee', 'median_cloture_jardin_ajout'], poses(HN))); st['haies ajoutées'] = len(HN)
    for nom, rows in PL.items(): groupes.append(([nom, SORTE_BAC], poses(rows))); st['plantes ' + nom[18:]] += len(rows)
    # (2026-11-21) ce qu'on ne voit pas : kit coincé derrière un mur de jardin (entre les deux murs) et massifs bas des jardins
    if devant is not None:
        _u = np.c_[np.cos(t_), np.sin(t_)]; _L = a_[:, 4] * 100
        CACHABLE = ('SM_ClotureJardin_MurBas', 'SM_ClotureJardin_PilierChapeau', 'SM_ClotureJardin_Bordure', 'SM_ClotureJardin_CrotonA',
                    'SM_ClotureJardin_CrotonB', 'SM_ClotureJardin_CrotonC', 'SM_ClotureJardin_Agave', 'SM_ClotureJardin_BuissonDore',
                    'SM_ClotureJardin_Retombee', 'SM_ClotureJardin_HaieTaillee')
        nouveaux = []
        for (a, b), m in groupes:
            if a in CACHABLE and not b.endswith('_mj') and len(m):
                d_, i_ = devant.query(m[:, 9:11], distance_upper_bound=300); ok = np.isfinite(d_); i_ = np.minimum(i_, len(a_) - 1)
                v = m[:, 9:11] - a_[i_, :2]; off = (v * n_[i_]).sum(1); al = np.abs((v * _u[i_]).sum(1))
                cache = ok & (off < -35) & (off > -240) & (al < _L[i_] + 50)
                st['caché derrière un mur de jardin'] += int(cache.sum()); m = m[~cache]
            if b == 'tree_villa_buissons': st['massifs bas des jardins retirés'] += len(m); continue
            nouveaux.append(([a, b], m))
        groupes = nouveaux
    # (2026-11-21) haies bombées et naturelles (tools/villas_reference/haie_bombee.py) à la place des haies taillées au carré
    for k, ((a, b), m) in enumerate(groupes):
        if a == 'SM_ClotureJardin_HaieTaillee': m[:, 0:3] *= 1.12; groupes[k] = (['SM_ClotureJardin_HaieBombee', b], m); st['haies bombées'] += len(m)
    # (2026-11-21) retombées -> lierre retombant (haie_vigne/modeles.py : 1,8 m de large au lieu de 0,91 m, d'où sx x0,55)
    nouveaux = []
    for (a, b), m in groupes:
        if a == 'SM_ClotureJardin_Retombee' and len(m):
            m = m.copy(); m[:, 0:3] *= .55; ab = rng.random(len(m)) < .5
            nouveaux += [(['SM_ClotureJardin_LierreA', b], m[ab]), (['SM_ClotureJardin_LierreB', b], m[~ab])]; st['lierres'] += len(m)
        else: nouveaux.append(([a, b], m))
    groupes = nouveaux
    # (2026-11-21) murs de clôture beige / blanc / blanc cassé, un tiers chacun, la même couleur pour toute une villa
    # (parcelle dont le centre est le plus proche) ; variantes faites par haie_vigne/unreal_materiaux.py
    cent = cKDTree(np.array([[g.centroid.x, g.centroid.y] for g in (shape(ast.literal_eval(v['parcel']) if isinstance(v['parcel'], str) else v['parcel']) for v in vs)]))
    classe = np.random.default_rng(1121).integers(0, 3, len(vs)); SUF = ('', '_Blanc', '_BlancCasse')
    COLORABLE = {'SM_ClotureJardin_MurBas', 'SM_ClotureJardin_PilierChapeau', 'SM_ClotureJardin_Mur'} | {'SM_ClotureJardin_Entree_%02d' % k for k in range(1, 51)}
    nouveaux = []
    for (a, b), m in groupes:
        if a in COLORABLE and len(m):
            _, i_ = cent.query(m[:, 9:11] / 100); c_ = classe[i_]
            for k_, suf in enumerate(SUF):
                if (c_ == k_).any(): nouveaux.append(([a + suf, b], m[c_ == k_])); st['murs' + (suf or '_beige')] += int((c_ == k_).sum())
        else: nouveaux.append(([a, b], m))
    groupes = nouveaux
    ecrire(chemin, tete, groupes); print('murs hauts :', dict(st))
    # (2026-11-21) complexe balnéaire : zone vidée, palmiers et haies (tools/complexe_balneaire_2/instances.py)
    sys.path.insert(0, 'C:/dev/game/tools/complexe_balneaire_2'); import instances as _cb; _cb.appliquer(chemin)
    # (2026-11-21) promenade Hassan II : palmiers seuls le long du boulevard, bordure au niveau du dallage
    import importlib.util as _iu; _s = _iu.spec_from_file_location('prom_h2', 'C:/dev/game/tools/promenade_hassan2/instances.py')
    _m = _iu.module_from_spec(_s); _s.loader.exec_module(_m); _m.appliquer(chemin)
    # (2026-11-21) rochers du rivage d'El Hank (tools/el_hank/instances.py)
    _s = _iu.spec_from_file_location('elhank', 'C:/dev/game/tools/el_hank/instances.py'); _m = _iu.module_from_spec(_s); _s.loader.exec_module(_m); _m.appliquer(chemin)
    # (2026-11-22) rochers de la plage devant Anfa Place (tools/anfa_cote/instances.py)
    _s = _iu.spec_from_file_location('anfa', 'C:/dev/game/tools/anfa_cote/instances.py'); _m = _iu.module_from_spec(_s); _s.loader.exec_module(_m); _m.appliquer(chemin)
    # (2026-11-23) piscines des jardins des villas (tools/presque_gratuit/piscines.py)
    _s = _iu.spec_from_file_location('piscines', 'C:/dev/game/tools/presque_gratuit/piscines.py'); _m = _iu.module_from_spec(_s); _s.loader.exec_module(_m); _m.appliquer(chemin)
    # (2026-11-23) Anfa / El Hank : arbres retirés, palmiers -> palmiers des Canaries (tools/presque_gratuit/arbres_zone.py)
    _s = _iu.spec_from_file_location('arbres_zone', 'C:/dev/game/tools/presque_gratuit/arbres_zone.py'); _m = _iu.module_from_spec(_s); _s.loader.exec_module(_m); _m.appliquer(chemin)
    # (2026-11-23b) retouches d'après la carte : clôtures des villas AjoutsAnfa, rochers Concarneau / nappes de sol rocheux,
    # plantes sur les trottoirs retirés au milieu de la route (tools/retouches_20261123/instances.py)
    _s = _iu.spec_from_file_location('retouches', 'C:/dev/game/tools/retouches_20261123/instances.py'); _m = _iu.module_from_spec(_s); _s.loader.exec_module(_m); _m.appliquer(chemin)
    return st

if __name__ == '__main__': appliquer()
