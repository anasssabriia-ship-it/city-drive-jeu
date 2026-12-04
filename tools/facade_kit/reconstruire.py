"""Phases 3 à 5 de l'algorithme Gemini (gemini_results/hi3d_immeuble_facade/ALGORITHME.md) à partir du relevé
(analyser.py -> layout.json, atlas.jpg) : reconstruction en géométrie propre d'un scan Hi3D de rangée d'immeubles.
  - un volume par immeuble relevé sur la façade avant (largeur, hauteur de toit), profondeur du scan ;
  - murs en enduit taloché PBR teinté de la couleur relevée (plus aucune tache / flou de scan) ;
  - ouvertures : 'image' = creux de 18 cm, tableaux en enduit, image nette du modèle au fond (volets, rideaux, portes,
    enseignes) ; 'verre' = vraie fenêtre 3D en verre PBR ; 'plat' = image nette à fleur de mur (zones mal reconnues) ;
  - bandeaux / corniches en saillie, flancs visibles entre immeubles de hauteurs différentes, toits en béton + acrotère,
    patine COLOR_0, export glTF sans Draco.
    blender -b --python tools/facade_kit/reconstruire.py -- <dossier kit> <sortie.glb> [arriere=lisse]"""
import bpy, sys, json, math
sys.path.insert(0, 'C:/dev/game/tools/facade_kit')
import kit as K
a = sys.argv[sys.argv.index('--') + 1:]; DK, OUT = a[0], a[1]
LAY = json.load(open(DK + '/layout.json')); Lt, P = LAY['L'], LAY['P']
lin = lambda c: tuple(max(0.0, min(1.0, v)) ** 2.2 for v in c)
k = K.Kit('immeubles')
k.image('atlas', DK + '/atlas.jpg', rough=0.7)
k.verre('verre', (0.03, 0.055, 0.065)); k.couleur('cadre', (0.75, 0.75, 0.74), rough=0.4, metal=0.3)
k.mur('toit', (0.75, 0.74, 0.72), texture='toit', taille=4.0, patine=False)
V = LAY['vues']['avant']; segs = V['immeubles']
for i, s in enumerate(segs):
    k.mur('mur_%d' % i, lin(s['couleur']), texture='enduit', taille=2.0)
k.couleur('alu', (0.55, 0.56, 0.58), rough=0.35, metal=0.8)
_cache = {}
def nom_c(c):
    """Matériau peint (volets, rideaux, portes) de la couleur relevée, regroupé par teinte proche."""
    key = tuple(round(v * 12) for v in c)
    if key not in _cache:
        _cache[key] = 'peint_%d' % len(_cache); k.couleur(_cache[key], lin(c), rough=0.55, patine=False)
    return _cache[key]
nb = 0
def nom_b(c):
    global nb; nb += 1; k.couleur('bande_%d' % nb, lin(c), rough=0.8, patine=True); return 'bande_%d' % nb
for i, s in enumerate(segs):
    x0, x1, h = s['u0'] - Lt / 2, s['u1'] - Lt / 2, s['haut']; m = 'mur_%d' % i; Lw = x1 - x0
    O = [o for o in V['ouvertures'] if s['u0'] - 0.05 <= (o['u0'] + o['u1']) / 2 <= s['u1'] + 0.05]
    trous = []
    for o in O:
        u0, u1 = max(o['u0'] - s['u0'], 0.0), min(o['u1'] - s['u0'], Lw); z0, z1 = max(o['z0'], 0.0), min(o['z1'], h)
        if u1 - u0 < 0.1 or z1 - z0 < 0.1: continue
        if o['type'] == 'plat':
            k.quad((x0, 0), (1, 0), u0, z0, u1, z1, 0.004, 'atlas', uvs=[(o['atlas'][0], o['atlas'][1]), (o['atlas'][2], o['atlas'][1]), (o['atlas'][2], o['atlas'][3]), (o['atlas'][0], o['atlas'][3])])
            continue
        trous.append((u0, z0, u1, z1)); t = o['type']; cv = nom_c(o.get('couleur') or (0.5, 0.5, 0.5))
        if t == 'volets': k.volets_fermes((x0, 0), (1, 0), u0, z0, u1, z1, m, cv); continue
        if t == 'fenetre_volets': k.fenetre_volets((x0, 0), (1, 0), u0, z0, u1, z1, m, cv); continue
        if t == 'rideau': k.rideau((x0, 0), (1, 0), u0, z0, u1, z1, m, cv); continue
        if t == 'porte': k.porte((x0, 0), (1, 0), u0, z0, u1, z1, m, cv); continue
        if o['type'] == 'verre':
            k.fenetre((x0, 0), (1, 0), u0, z0, u1, z1, m, prof=0.2, appui=True)
        else:
            pr = 0.18; c = lambda u, z, w: K.Kit.P((x0, 0), (1, 0), u, z, w)
            k.face([c(u0, z0, 0), c(u1, z0, 0), c(u1, z0, -pr), c(u0, z0, -pr)], m)
            k.face([c(u1, z1, 0), c(u0, z1, 0), c(u0, z1, -pr), c(u1, z1, -pr)], m)
            k.face([c(u0, z1, 0), c(u0, z0, 0), c(u0, z0, -pr), c(u0, z1, -pr)], m)
            k.face([c(u1, z0, 0), c(u1, z1, 0), c(u1, z1, -pr), c(u1, z0, -pr)], m)
            k.quad((x0, 0), (1, 0), u0, z0, u1, z1, -pr, 'atlas', uvs=[(o['atlas'][0], o['atlas'][1]), (o['atlas'][2], o['atlas'][1]), (o['atlas'][2], o['atlas'][3]), (o['atlas'][0], o['atlas'][3])])
            if z0 > 2.5: k.boite((x0, 0), (1, 0), u0 - 0.06, z0 - 0.07, u1 + 0.06, z0, -0.02, 0.07, m)       # appui
    k.mur_perce((x0, 0), (1, 0), Lw, 0.0, h, trous, m)
    for b in V['bandes']:
        if s['u0'] - 0.05 <= (b['u0'] + b['u1']) / 2 <= s['u1'] + 0.05:
            k.boite((x0, 0), (1, 0), max(b['u0'] - s['u0'], 0), b['z0'], min(b['u1'] - s['u0'], Lw), b['z1'], 0, 0.12, nom_b(b['couleur']))
    # arrière (mur lisse), flancs exposés, toit + acrotère
    k.quad((x1, P), (-1, 0), 0, 0, Lw, h, 0, m)
    hg = segs[i - 1]['haut'] if i > 0 else 0.0; hd = segs[i + 1]['haut'] if i + 1 < len(segs) else 0.0
    if h > hg + 0.05: k.quad((x0, P), (0, -1), 0, hg, P, h, 0, m)
    if h > hd + 0.05: k.quad((x1, 0), (0, 1), 0, hd, P, h, 0, m)
    k.face([(x0, 0, h - 0.3), (x1, 0, h - 0.3), (x1, P, h - 0.3), (x0, P, h - 0.3)], 'toit')
    for (pa, pb) in (((x0, 0), (x1, 0)), ((x1, 0), (x1, P)), ((x1, P), (x0, P)), ((x0, P), (x0, 0))):
        d = (pb[0] - pa[0], pb[1] - pa[1]); Ld = math.hypot(*d); d = (d[0] / Ld, d[1] / Ld)
        k.boite(pa, d, 0, h - 0.3, Ld, h + 0.15, -0.2, 0.0, m, ('haut', 'arriere'))     # acrotère (face intérieure + dessus)
k.patiner(sol=0.0)
k.exporter(OUT)
