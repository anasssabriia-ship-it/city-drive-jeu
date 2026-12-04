"""Catalogue des immeubles Zerktouni + Bourgonne (page https://claude.ai/artifact/Qgxcf78PxJ7jZYn6VMk9u1) : données + vignettes.
Pour chaque glb de assets/zerktouni et assets/bourgonne : numéro (Z.. / B..), rendu trois-quarts du côté héros, planche,
dimensions (largeur x profondeur x hauteur), triangles, quartiers où il est posé (tous les assets/*/reperes.json, variantes
de couleur <cle>_cN comprises), nombre de variantes de couleur, date du glb.
    python tools/zerktouni/catalogue.py <dossier de sortie>   -> data.json + img/"""
import json, glob, os, sys, re, datetime
import numpy as np
from PIL import Image
sys.path.insert(0, 'C:/dev/game/tools/zone24'); from glb_monde import triangles
R = 'C:/dev/game/'
OUT = sys.argv[1].rstrip('/') + '/'; os.makedirs(OUT + 'img', exist_ok=True)
# placements : url -> quartiers ; variantes <cle>_cN et miroirs ramenés à la clé
plac, variantes = {}, {}
for f in glob.glob(R + 'assets/*/reperes.json'):
    q = os.path.basename(os.path.dirname(f))
    try: J = json.load(open(f, encoding='utf8'))
    except Exception: continue
    for r in (J if isinstance(J, list) else J.get('reperes', [])):
        b = os.path.basename(r.get('url', ''))[:-4]
        m = re.match(r'(.+?)_c\d+$', b)
        if m: variantes.setdefault(m.group(1), set()).add(b); b = m.group(1)
        if b.endswith('_miroir'): b = b[:-7]
        plac.setdefault(b, {}).setdefault(q, 0); plac[b][q] += 1
EXTRA = {'angle_loggias_rouges': {'bourgogne3 (découpé)': 4}, 'rangee_chantier': {'bourgogne3 (codex_rangee)': 1},
         'abtal': {'bourgogne3 (flancs rouges)': 1}}
out = []
for dos, pre in (('zerktouni', 'Z'), ('bourgonne', 'B')):
    for n, g in enumerate(sorted(glob.glob(R + 'assets/%s/*.glb' % dos)), 1):
        k = os.path.basename(g)[:-4]; rd = R + 'assets/%s/rendus/' % dos
        fp = R + 'tools/zerktouni/fiches/%s.py' % k
        heros = 'g' if os.path.exists(fp) and re.search(r"HEROS\s*=\s*['\"]g", open(fp, encoding='utf8').read()) else 'd'
        rend = next((c for c in (rd + k + ('_trois_quarts_g.png' if heros == 'g' else '_trois_quarts.png'), rd + k + '_trois_quarts.png',
                                 rd + k + '_face.png') if os.path.exists(c)), None)
        pl = R + 'assets/%s/planches/%s.png' % (dos, k)
        if not os.path.exists(pl) and k == 'rangee_sans_chantier': pl = R + 'assets/zerktouni/planches/rangee_chantier.png'
        P = np.asarray(triangles(g)).reshape(-1, 3); ext = P.max(0) - P.min(0)
        p = dict(plac.get(k, {})); p.update(EXTRA.get(k, {}))
        e = dict(num='%s%02d' % (pre, n), cle=k, dossier=dos, tri=len(P) // 3, larg=round(float(ext[0]), 1), prof=round(float(ext[2]), 1),
                 haut=round(float(ext[1]), 1), place=['%s ×%d' % (q, c) if c > 1 else q for q, c in sorted(p.items())],
                 variantes=len(variantes.get(k, ())), maj=datetime.datetime.fromtimestamp(os.path.getmtime(g)).strftime('%d/%m'))
        for nom, src, sz in (('r', rend, (560, 560)), ('p', pl if os.path.exists(pl) else None, (560, 420))):
            if src:
                im = Image.open(src).convert('RGB'); im.thumbnail(sz); im.save(OUT + 'img/%s_%s.jpg' % (k, nom), quality=80)
            e['img_' + nom] = bool(src)
        if k == 'rangee_sans_chantier': e['note'] = 'variante de rangee_chantier sans l’immeuble en construction'
        out.append(e)
json.dump(out, open(OUT + 'data.json', 'w', encoding='utf8'), ensure_ascii=False)
print(len(out), 'immeubles ;', sum(1 for e in out if e['place']), 'posés')
