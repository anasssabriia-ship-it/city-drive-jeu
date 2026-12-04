"""Ouvertures 3D (menuiseries) d'un module, regroupées, et leur rectangle dans la texture de façade (affinage 2026-12-02).
    python tools/zone24_affine/ouvertures.py <analyse.json> <dossier images> <sortie dossier>
Fonctions réutilisées par facades.py : grouper(composantes), vers_px(fit, x, z, taille)."""
import json, sys, os, glob
import numpy as np

MENUIS = ('menuiseries', 'baies')


def grouper(comps, tol=0.03, ymax=0.6):
    """Composantes des objets de menuiseries proches de la façade (y < ymax) réunies quand leurs boîtes (x, z) se touchent."""
    cs = [c for c in comps if c['obj'].startswith(MENUIS) and c['mn'][1] < ymax]
    n = len(cs); par = list(range(n))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    mn = np.array([c['mn'] for c in cs]); mx = np.array([c['mx'] for c in cs])
    for i in range(n):
        ok = np.where((mn[:, 0] <= mx[i, 0] + tol) & (mx[:, 0] >= mn[i, 0] - tol) & (mn[:, 2] <= mx[i, 2] + tol) & (mx[:, 2] >= mn[i, 2] - tol))[0]
        for j in ok: par[f(i)] = f(j)
    gs = {}
    for i in range(n): gs.setdefault(f(i), []).append(i)
    out = []
    for ids in gs.values():
        a = mn[ids].min(0); b = mx[ids].max(0); mats = {}
        for i in ids:
            for m in cs[i]['mats']:
                s = (cs[i]['mx'][0] - cs[i]['mn'][0] + 0.01) * (cs[i]['mx'][2] - cs[i]['mn'][2] + 0.01); mats[m] = mats.get(m, 0) + s
        out.append(dict(mn=a.tolist(), mx=b.tolist(), mats=mats, n=len(ids)))
    return sorted(out, key=lambda g: (g['mn'][2], g['mn'][0]))


def vers_px(fit, x, z, W, H):
    u = fit['cu'][0] * x + fit['cu'][1] * z + fit['cu'][2]; v = fit['cv'][0] * x + fit['cv'][1] * z + fit['cv'][2]
    return u * W, (1 - v) * H


if __name__ == '__main__':
    from PIL import Image, ImageDraw
    A = json.load(open(sys.argv[1])); IMG = sys.argv[2]; OUT = sys.argv[3]; os.makedirs(OUT, exist_ok=True)
    for k, R in A.items():
        gs = grouper(R['composantes'])
        for im, sides in R['images'].items():
            if 'av' not in sides or sides['av']['n'] < 20: continue
            fs = glob.glob(os.path.join(IMG, '%s__*_%s.jpg' % (k, im)))
            if not fs: continue
            I = Image.open(fs[0]).convert('RGB'); W, H = I.size; d = ImageDraw.Draw(I); fit = sides['av']
            for g in gs:
                x0, y0 = vers_px(fit, g['mn'][0], g['mx'][2], W, H); x1, y1 = vers_px(fit, g['mx'][0], g['mn'][2], W, H)
                if x1 < 0 or x0 > W: continue
                d.rectangle([x0, y0, x1, y1], outline=(0, 255, 0), width=2)
            for x in range(0, W, 100): d.text((x + 2, 2), str(x), fill=(255, 255, 0))
            for y in range(0, H, 100): d.text((2, y + 2), str(y), fill=(255, 255, 0)); d.line([(0, y), (8, y)], fill=(255, 255, 0))
            I.save(os.path.join(OUT, '%s_%s.png' % (k, im))); print(k, im, len(gs))
