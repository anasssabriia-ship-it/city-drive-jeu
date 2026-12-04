"""Phase 1 (suite) : relevé automatique d'une façade sur sa vue orthographique albedo (orthos.py) :
  - immeubles : découpe le long de la façade aux sauts de silhouette (toit) et de couleur de mur ;
  - couleur de mur de chaque immeuble (médiane des étages) ;
  - ouvertures : tout ce qui n'est pas du mur (écart de couleur), en rectangles (composantes connexes, remplissage > 45 %),
    fusion des rectangles voisins (fenêtre + volets + linge) ; type 'verre' (vitrage sombre / bleuté, au-dessus du RDC) ou
    'image' (volets, rideaux, portes, enseignes : l'image nette du modèle est gardée au fond du creux) ;
  - bandeaux / corniches : composantes longues et minces -> boîtes en saillie de leur couleur ;
  - atlas : chaque ouverture 'image' recadrée dans la vue (100 px/m) et rangée en étagères dans un atlas JPEG.
    python tools/facade_kit/analyser.py <dossier kit> <vue> [<vue> ...]   (vues : avant, arriere, gauche, droite)
-> <dossier kit>/layout.json, atlas.jpg, controle_<vue>.jpg"""
import sys, json, os, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
DK = sys.argv[1]; VUES = [v for v in sys.argv[2:] if not v.startswith('--')]
INFO = json.load(open(DK + '/orthos/orthos.json')); PXM = INFO['px_m']

def lab(rgb):
    c = rgb / 255.0; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]); xyz = c @ M.T / np.array([0.9505, 1, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

def mode_couleur(reg, k=4, it=12):
    """Couleur dominante (le mur) : k-moyennes en Lab sur un échantillon, plus grosse grappe."""
    rng = np.random.default_rng(0); sm = reg[rng.choice(len(reg), min(len(reg), 20000), replace=False)].astype(float); Lr = lab(sm)
    c = Lr[rng.choice(len(Lr), k, replace=False)]
    for _ in range(it):
        a = np.argmin(((Lr[:, None] - c[None]) ** 2).sum(2), 1)
        c = np.array([Lr[a == j].mean(0) if (a == j).any() else c[j] for j in range(k)])
    j = np.bincount(a, minlength=k).argmax(); return np.median(sm[a == j], 0)

def affiner(x, med, zt, r):
    """Coupe recalée sur le bord le plus net (couleur + silhouette) à ±r px."""
    best, bx = -1, x
    for t in range(max(6, x - r), min(len(med) - 6, x + r)):
        sc_ = np.linalg.norm(np.median(med[t - 6:t - 1], 0) - np.median(med[t + 1:t + 6], 0)) + 20 * abs(np.median(zt[t - 6:t - 1]) - np.median(zt[t + 1:t + 6]))
        if sc_ > best: best, bx = sc_, t
    return bx

def segments(A, alpha):
    H, W = alpha.shape; top = np.array([np.argmax(alpha[:, x]) if alpha[:, x].any() else H for x in range(W)])
    zt = (H - top) / PXM
    L = lab(A[..., :3].astype(float)); z_rdc = H - int(4.8 * PXM)
    med = np.zeros((W, 3))
    for x in range(W):
        rows = np.arange(max(top[x] + int(0.5 * PXM), 0), z_rdc); rows = rows[alpha[rows, x]] if len(rows) else rows
        med[x] = np.median(L[rows, x], 0) if len(rows) > 10 else np.nan
    med = np.where(np.isnan(med), np.nanmedian(med, 0), med)
    k = int(2.0 * PXM); bords = []
    for x in range(k, W - k):
        dc = np.linalg.norm(np.median(med[x - k:x - 5], 0) - np.median(med[x + 5:x + k], 0))
        dz = abs(np.median(zt[x - k:x - 5]) - np.median(zt[x + 5:x + k]))
        if dc > 13 or dz > 0.8: bords.append((x, dc + 20 * dz))
    coupes = []                                                    # maxima locaux espacés d'au moins 2 m
    for x, s in sorted(bords, key=lambda t: -t[1]):
        if all(abs(x - c) > 4.0 * PXM for c in coupes): coupes.append(x)
    xs = [x for x in range(W) if alpha[:, x].any()]; x0, x1 = xs[0], xs[-1]
    coupes = [x0] + sorted(affiner(c, med, zt, int(1.5 * PXM)) for c in coupes if x0 + 1.5 * PXM < c < x1 - 1.5 * PXM) + [x1 + 1]
    out = []
    for a, b in zip(coupes, coupes[1:]):
        rows_top = int(np.median(top[a:b])); reg = A[rows_top + int(0.5 * PXM):z_rdc, a:b, :3].reshape(-1, 3)
        al = alpha[rows_top + int(0.5 * PXM):z_rdc, a:b].reshape(-1); reg = reg[al]
        coul = mode_couleur(reg)
        out.append(dict(px0=int(a), px1=int(b), u0=a / PXM, u1=b / PXM, haut=float(np.percentile(zt[a:b], 70)), couleur=[float(v) / 255 for v in coul]))
    return out, top

def classer(crop, lum, z0, grand):
    """Type d'élément 3D à reconstruire d'après le contenu de l'ouverture (v2, plus d'image de scan sauf enseignes / divers) :
    verre (vitrage sombre / bleuté), fenetre_volets (vitrage + volets ouverts sur les côtés), volets (persiennes fermées),
    rideau (rideau métallique : lames horizontales), porte (sombre et pleine), image (enseignes, auvents, divers)."""
    if grand: return 'plat', None
    r, g, b = crop[..., 0], crop[..., 1], crop[..., 2]
    sat0 = (crop.max(2) - crop.min(2)) / 255
    vitre = ((lum < 85) & (sat0 < 0.2) & (b >= r - 3)) | ((b > r + 12) & (lum < 175)) | ((g > r + 12) & (b > r + 5) & (lum < 190))
    fv = vitre.mean(); dy = np.abs(np.diff(lum, axis=0)).mean(); dx = np.abs(np.diff(lum, axis=1)).mean(); lam = dy / (dx + 1e-6)
    sat = (crop.max(2) - crop.min(2)) / 255
    autre = crop[~vitre] if (~vitre).sum() > 20 else crop.reshape(-1, 3)
    coul = [float(v) / 255 for v in np.median(autre.reshape(-1, 3), 0)]
    W = crop.shape[1]; cotes = np.concatenate([vitre[:, :W // 4].ravel(), vitre[:, -W // 4:].ravel()]).mean()
    if z0 < 4.6:
        if lam > 1.5 and fv < 0.5: return 'rideau', coul
        if fv > 0.45: return 'verre', coul
        if lum.mean() < 85: return 'porte', [float(v) / 255 for v in np.median(crop.reshape(-1, 3), 0)]
        if sat.mean() > 0.35: return 'image', coul            # enseignes de couleur
        return 'porte', coul
    if fv > 0.3:
        return ('fenetre_volets' if cotes < 0.25 and fv < 0.7 else 'verre'), coul
    if fv > 0.08: return 'fenetre_volets', coul
    if sat.mean() > 0.4: return 'image', coul
    return 'volets', coul

def ouvertures(A, alpha, segs):
    H, W = alpha.shape; L = lab(A[..., :3].astype(float)); res = []; bandes = []
    for s in segs:
        a, b = s['px0'], s['px1']; m = lab(np.array(s['couleur']) * 255)
        d = np.linalg.norm(L[:, a:b] - m, axis=2); non_mur = (d > 16) & alpha[:, a:b]
        non_mur = ndi.binary_opening(ndi.binary_closing(non_mur, iterations=3), iterations=6)   # (coupe les appuis minces qui relient deux fenêtres)
        lab_, n = ndi.label(non_mur)
        boxes = []
        for sl in ndi.find_objects(lab_):
            y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop; w, h = (x1 - x0) / PXM, (y1 - y0) / PXM
            fill = non_mur[y0:y1, x0:x1].mean()
            if w < 0.3 or h < 0.2: continue
            if h < 0.45 and w > 1.6 and fill > 0.4: bandes.append(dict(u0=(a + x0) / PXM, u1=(a + x1) / PXM, z0=(H - y1) / PXM, z1=(H - y0) / PXM, couleur=[float(v) / 255 for v in np.median(A[y0:y1, a + x0:a + x1, :3].reshape(-1, 3), 0)])); continue
            if fill < 0.45 or h < 0.35: continue
            grand = (w > 6.5 or h > 6.0)                                         # masque raté (loggias, devantures) : image à plat
            boxes.append([x0, y0, x1, y1, grand])
        changé = True                                             # fusion des rectangles qui se touchent (8 cm)
        g = 0
        while changé:
            changé = False
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    p, q = boxes[i], boxes[j]
                    if p[0] - g < q[2] and q[0] - g < p[2] and p[1] - g < q[3] and q[1] - g < p[3]:
                        boxes[i] = [min(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), max(p[3], q[3]), p[4] or q[4]]; del boxes[j]; changé = True; break
                if changé: break
        def couper(bx, mask):
            """Coupe un rectangle là où une bande de mur (>= 22 cm, 85 % de mur) le traverse (deux fenêtres reliées par un appui)."""
            x0, y0, x1, y1, gd = bx; sub = mask[y0:y1, x0:x1]
            for axe in (0, 1):
                prof = sub.mean(axis=axe); mur_ = prof < 0.15; n = len(prof); r = int(0.22 * PXM); i = 0
                while i < n:
                    if mur_[i]:
                        j = i
                        while j < n and mur_[j]: j += 1
                        if j - i >= r and i > 0 and j < n:
                            if axe == 0: return couper([x0, y0, x0 + i, y1, gd], mask) + couper([x0 + j, y0, x1, y1, gd], mask)
                            return couper([x0, y0, x1, y0 + i, gd], mask) + couper([x0, y0 + j, x1, y1, gd], mask)
                        i = j
                    else: i += 1
            # resserrer sur le non-mur
            ys, xs = np.nonzero(sub)
            if len(xs) == 0: return []
            return [[int(x0 + xs.min()), int(y0 + ys.min()), int(x0 + xs.max() + 1), int(y0 + ys.max() + 1), gd]]
        boxes = [c for b in boxes for c in (couper(b, non_mur) if not b[4] else [b]) if (c[2] - c[0]) / PXM >= 0.3 and (c[3] - c[1]) / PXM >= 0.3]
        for (x0, y0, x1, y1, grand) in boxes:
            crop = A[y0:y1, a + x0:a + x1, :3].astype(float); lum = crop.mean(2)
            z0, z1 = (H - y1) / PXM, (H - y0) / PXM
            typ, coul = classer(crop, lum, z0, grand)
            res.append(dict(u0=(a + x0) / PXM, u1=(a + x1) / PXM, z0=z0, z1=z1, type=typ, couleur=coul, px=[a + x0, y0, a + x1, y1]))
    return res, bandes

def grappes(vals, tol):
    """Regroupe des valeurs 1D proches (< tol) : valeur médiane de chaque grappe."""
    v = sorted(vals); g = [[v[0]]] if v else []
    for x in v[1:]:
        if x - g[-1][-1] < tol: g[-1].append(x)
        else: g.append([x])
    return [float(np.median(q)) for q in g]
def accroche(x, ref): return min(ref, key=lambda r: abs(r - x)) if ref else x
def regulariser(ouv, segs, Hpx):
    """Immeubles « blocs » : (1) rez-de-chaussée = une bande commerciale nette par immeuble de la vue (type 'rdc') ;
    (2) bords des fenêtres accrochés à une grille régulière (niveaux et colonnes) ; (3) grandes zones vitrées / sombres
    au-dessus du RDC découpées par niveau en loggias."""
    hautes = [o for o in ouv if o['z0'] > 3.0 and o['type'] != 'plat' and (o['z1'] - o['z0']) < 3.2]
    if len(hautes) < 4: return ouv
    z_rdc = max(3.2, min(o['z0'] for o in hautes) - 0.9)
    Z0 = grappes([o['z0'] for o in hautes], 0.35); Z1 = grappes([o['z1'] for o in hautes], 0.35)
    U = grappes([o[k] for o in hautes for k in ('u0', 'u1')], 0.18)
    niv = sorted(Z0); pas = float(np.median(np.diff(niv))) if len(niv) > 2 else 3.0
    out = []
    for o in ouv:
        if o['z1'] <= z_rdc + 0.4: continue                                  # remplacé par la bande du RDC
        o = dict(o); o['z0'] = max(o['z0'], z_rdc)
        grande = (o['z1'] - o['z0']) > 3.2 or o['type'] == 'plat'
        if grande and o['z0'] >= z_rdc - 0.01:
            z = o['z0']; ns = max(1, round((o['z1'] - o['z0']) / pas))
            for j in range(ns):
                za, zb = o['z0'] + (o['z1'] - o['z0']) * j / ns, o['z0'] + (o['z1'] - o['z0']) * (j + 1) / ns
                out.append(dict(o, z0=za + 0.05, z1=zb - 0.35, type='loggia', u0=accroche(o['u0'], U), u1=accroche(o['u1'], U)))
            continue
        o['u0'], o['u1'] = accroche(o['u0'], U), accroche(o['u1'], U); o['z0'], o['z1'] = accroche(o['z0'], Z0), accroche(o['z1'], Z1)
        if o['u1'] - o['u0'] > 0.2 and o['z1'] - o['z0'] > 0.2: out.append(o)
    for s_ in segs:
        out.append(dict(u0=s_['u0'], u1=s_['u1'], z0=0.0, z1=z_rdc, type='rdc', px=[s_['px0'], int(Hpx - z_rdc * PXM), s_['px1'], Hpx]))
    return out

def atlas(crops, cote=4096):
    """Rangement en étagères ; réduit l'échelle si ça ne tient pas."""
    for ech in (1.0, 0.85, 0.7, 0.6, 0.5, 0.42, 0.35):
        x = y = hl = 0; pos = []
        for im in crops:
            w, h = max(1, int(im.width * ech)), max(1, int(im.height * ech))
            if x + w + 2 > cote: x = 0; y += hl + 2; hl = 0
            pos.append((x, y, w, h)); x += w + 2; hl = max(hl, h)
        if y + hl <= cote: break
    A = Image.new('RGB', (cote, cote), (90, 90, 90))
    for im, (x, y, w, h) in zip(crops, pos): A.paste(im.resize((w, h), Image.LANCZOS), (x, y))
    return A, pos, ech

if __name__ == '__main__':
    lay = dict(L=INFO['L'], P=INFO['P'], H=INFO['H'], vues={}); crops = []; refs = []
    for v in VUES:
        im = Image.open(DK + '/orthos/%s.png' % v).convert('RGBA'); A = np.asarray(im); alpha = A[..., 3] > 128
        segs, top = segments(A, alpha); ouv, bandes = ouvertures(A, alpha, segs)
        if '--bloc' in sys.argv: ouv = regulariser(ouv, segs, A.shape[0])
        for o in ouv:
            if o['type'] in ('image', 'plat', 'rdc'):
                x0, y0, x1, y1 = o['px']; crops.append(im.crop((x0, y0, x1, y1)).convert('RGB')); refs.append(o)
        lay['vues'][v] = dict(largeur=A.shape[1] / PXM, immeubles=segs, ouvertures=ouv, bandes=bandes)
        c = im.convert('RGB'); d = ImageDraw.Draw(c)
        for s in segs: d.line([(s['px0'], 0), (s['px0'], c.height)], fill=(255, 0, 255), width=6)
        for o in ouv: d.rectangle(o['px'], outline=(0, 120, 255) if o['type'] == 'verre' else ((255, 200, 0) if o['type'] == 'plat' else (255, 60, 0)), width=5)
        for bd in bandes: d.rectangle([bd['u0'] * PXM, A.shape[0] - bd['z1'] * PXM, bd['u1'] * PXM, A.shape[0] - bd['z0'] * PXM], outline=(0, 200, 0), width=4)
        c.resize((c.width // 3, c.height // 3)).save(DK + '/controle_%s.jpg' % v, quality=85)
        print(v, len(segs), 'immeubles', len(ouv), 'ouvertures', sum(o['type'] == 'verre' for o in ouv), 'vitrées', len(bandes), 'bandeaux')
    if os.path.exists(DK + '/orthos/dessus.png'):          # emprise au sol (vue de dessus) : polygone simplifié, sens trigo
        import cv2
        im = np.asarray(Image.open(DK + '/orthos/dessus.png').convert('RGBA'))[..., 3] > 128
        im = ndi.binary_closing(im, iterations=int(0.5 * PXM)); im = ndi.binary_fill_holes(im)
        cs, _ = cv2.findContours(im.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=cv2.contourArea)
        ap = cv2.approxPolyDP(c, 0.35 * PXM, True)[:, 0, :]
        pts = [(float(x) / PXM - INFO['L'] / 2, INFO['P'] - float(y) / PXM) for (x, y) in ap]
        aire = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
        if aire < 0: pts = pts[::-1]
        lay['emprise'] = pts; print('EMPRISE', len(pts), 'sommets')
    AT, pos, ech = atlas(crops)
    AT.save(DK + '/atlas.jpg', quality=88)
    for o, (x, y, w, h) in zip(refs, pos): o['atlas'] = [x / 4096, 1 - (y + h) / 4096, (x + w) / 4096, 1 - y / 4096]
    json.dump(lay, open(DK + '/layout.json', 'w'), indent=1); print('ATLAS échelle', ech, os.path.getsize(DK + '/atlas.jpg') // 1024, 'Kio')
