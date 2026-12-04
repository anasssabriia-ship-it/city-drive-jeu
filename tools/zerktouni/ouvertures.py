"""Zerktouni / Bourgonne (2026-11-26, l'utilisateur : « je veux que les fenêtres soient de vraies fenêtres ») : détection des
fenêtres sur une texture de façade redressée (assets/<dossier>/textures/<cle>/<tex>.jpg), pour les remplacer par des
MENUISERIES MODÉLISÉES (batir.py, OUVERTURES ; comme les immeubles v8).
  - couleur du mur = médiane des pixels clairs ; écart de couleur (Lab) + rayures horizontales (volets roulants)
    -> masque, fermeture / ouverture morphologiques, composantes -> rectangles ;
  - filtres en mètres (largeur 0,45..3,6 m, hauteur 0,5..2,8 m, remplissage >= 0,5, pas collé au bord de l'image) ;
  - rangées : rectangles d'une même rangée alignés (bas / haut médians) ;
  - état : part du haut couverte par un volet roulant (lignes claires peu saturées en haut de la baie), le reste vitré ;
    couleurs du volet et de la vitre relevées.
Sortie : <tex>.ouv.json (u0, v0, u1, v1 en 0..1, v vers le HAUT, etat 'vitre' | 'roulant', volet = part du haut fermée,
c_volet, c_vitre) + <tex>_ouv.jpg (contrôle : vert = vitré, orange = volet).
    python tools/zerktouni/ouvertures.py <cle> [tex ...]   (défaut : toutes les textures de façade de la fiche)"""
import sys, os, json, importlib.util, glob
import numpy as np, cv2
R = 'C:/dev/game/'
DOS = lambda c: 'assets/%s/' % glob.glob(R + 'assets/*/planches/%s.png' % c)[0].replace(chr(92), '/').split('/')[-3]

def fiche(cle):
    sp = importlib.util.spec_from_file_location('fiche_' + cle, R + 'tools/zerktouni/fiches/%s.py' % cle)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m

def detecter(img, l, h, prm=None):
    p = dict(seuil=1.0, wmin=0.45, wmax=3.6, hmin=0.5, hmax=2.8, remp=0.5)
    p.update(prm or {})
    H, W = img.shape[:2]; pxx, pxy = W / l, H / h
    f = img.astype(np.float32) / 255.0
    lab = cv2.cvtColor(f, cv2.COLOR_RGB2Lab)
    L = lab[..., 0]; sel = (L > np.percentile(L, 45)) & (L < np.percentile(L, 97))
    mur = np.median(lab[sel], 0)
    dE = np.sqrt(((lab - mur) ** 2 * np.array([1.0, 1.4, 1.4])).sum(2))
    gy = np.abs(cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3)); gx = np.abs(cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3))
    k = max(3, int(0.18 * pxy) | 1)
    raies = cv2.blur(np.maximum(gy - gx, 0), (k, k))                         # rayures horizontales (lames de volet)
    score = np.maximum(dE / 22.0, raies / 18.0) * (1.0 / p['seuil'])
    m = (score > 1.0).astype(np.uint8)
    kc = cv2.getStructuringElement(cv2.MORPH_RECT, (max(3, int(0.12 * pxx)), max(3, int(0.12 * pxy))))
    ko = cv2.getStructuringElement(cv2.MORPH_RECT, (max(3, int(0.25 * pxx)), max(3, int(0.25 * pxy))))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, kc); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, ko)
    n, lab_, st, _ = cv2.connectedComponentsWithStats(m, 8)
    rects = []
    for i in range(1, n):
        x, y, w, hh, a = st[i]
        wm, hm = w / pxx, hh / pxy
        if not (p['wmin'] <= wm <= p['wmax'] and p['hmin'] <= hm <= p['hmax']): continue
        if a / float(w * hh) < p['remp']: continue
        if x <= 1 or y <= 1 or x + w >= W - 1 or y + hh >= H - 1: continue
        rects.append([x, y, x + w, y + hh])
    # rangées : bas / haut alignés sur la médiane de la rangée
    rects.sort(key=lambda r: (r[1] + r[3]) / 2); rangs = []
    for r in rects:
        c = (r[1] + r[3]) / 2
        if rangs and abs(c - rangs[-1][-1][4]) < 0.35 * pxy: rangs[-1].append(r + [c])
        else: rangs.append([r + [c]])
    out = []
    for rg in rangs:
        y0 = int(np.median([r[1] for r in rg])); y1 = int(np.median([r[3] for r in rg]))
        for r in rg:
            x0, x1 = r[0], r[2]
            if abs(r[1] - y0) > 0.3 * pxy or abs(r[3] - y1) > 0.3 * pxy: y0r, y1r = r[1], r[3]
            else: y0r, y1r = y0, y1
            zone = f[y0r:y1r, x0:x1]
            # volet roulant : découpe en deux parties (haut = volet, bas = vitre) qui sépare le mieux les couleurs des lignes ;
            # le haut est un volet s'il n'a pas l'air d'une vitre (bleuté / très sombre) et diffère nettement du bas
            rows = zone.reshape(zone.shape[0], -1, 3).mean(1); nr = len(rows); best = (0.0, 0)
            for kk in range(max(1, nr // 8), nr - max(1, nr // 8)):
                d_ = np.linalg.norm(rows[:kk].mean(0) - rows[kk:].mean(0)) * np.sqrt(kk * (nr - kk)) / nr
                if d_ > best[0]: best = (d_, kk)
            haut = rows[:best[1]].mean(0) if best[1] else rows.mean(0); bas = rows[best[1]:].mean(0)
            vitre_like = lambda c: (c[2] > c[0] + 0.02) or c.mean() < 0.18
            tout = rows.mean(0)
            if best[0] > 0.06 and not vitre_like(haut): frac = best[1] / nr
            elif not vitre_like(tout) and rows.std(0).mean() < 0.05: frac = 1.0
            else: frac = 0.0
            if frac > 0.88: etat, frac = 'roulant', 1.0
            elif frac < 0.12: etat, frac = 'vitre', 0.0
            else: etat = 'roulant'
            hv = max(1, int(frac * (y1r - y0r)))
            cv_ = np.median(zone[:hv].reshape(-1, 3), 0) if frac > 0 else np.array([0.6, 0.58, 0.55])
            cg = np.median(zone[hv:].reshape(-1, 3), 0) if frac < 1 else np.array([0.2, 0.22, 0.25])
            out.append(dict(u0=x0 / W, u1=x1 / W, v0=1 - y1r / H, v1=1 - y0r / H, etat=etat, volet=round(float(frac), 2),
                            c_volet=[round(float(v), 3) for v in cv_], c_vitre=[round(float(v), 3) for v in cg]))
    return out

def controle(img, ouv, f):
    im = img.copy(); H, W = im.shape[:2]
    for o in ouv:
        x0, x1 = int(o['u0'] * W), int(o['u1'] * W); y0, y1 = int((1 - o['v1']) * H), int((1 - o['v0']) * H)
        c = (60, 200, 60) if o['etat'] == 'vitre' else (255, 150, 0)
        cv2.rectangle(im, (x0, y0), (x1, y1), c, 2)
        if o['etat'] == 'roulant' and o['volet'] < 1: yv = int(y0 + o['volet'] * (y1 - y0)); cv2.line(im, (x0, yv), (x1, yv), (255, 150, 0), 1)
    cv2.imwrite(f, cv2.cvtColor(im, cv2.COLOR_RGB2BGR))

def traiter(cle, noms=None):
    F = fiche(cle); T = R + DOS(cle) + 'textures/%s/' % cle; PRM = getattr(F, 'DETECTION', {})
    noms = noms or [n for n in F.TEXTURES if n not in ('mur', 'toit')]
    for nom in noms:
        t = F.TEXTURES[nom]; fi = T + nom + '.jpg'
        if not os.path.exists(fi): continue
        img = cv2.cvtColor(cv2.imread(fi), cv2.COLOR_BGR2RGB)
        ouv = detecter(img, t['l'], t['h'], PRM.get(nom, PRM.get('*')))
        json.dump(ouv, open(T + nom + '.ouv.json', 'w'), indent=0); controle(img, ouv, T + nom + '_ouv.jpg')
        print('OUVERTURES', cle, nom, len(ouv), 'dont', sum(o['etat'] == 'roulant' for o in ouv), 'à volet')

if __name__ == '__main__':
    traiter(sys.argv[1], sys.argv[2:] or None)
