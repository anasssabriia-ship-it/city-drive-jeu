"""Zerktouni / Bourgonne (2026-11-26, l'utilisateur : « quelques immeubles ont juste des fenêtres placées qui ne
correspondent pas aux vraies fenêtres ») : contrôle des fenêtres MODÉLISÉES sur la photo de chaque façade.
Lit assets/<dossier>/textures/<cle>/_fenetres_posees.json (écrit par batir.py) et dessine chaque fenêtre posée sur sa
texture (vert = vitrée, orange = volet roulant, trait = bas du volet ; rouge = fenêtre posée sur une zone sans fenêtre
probable, c'est-à-dire presque de la couleur du mur).
    python tools/zerktouni/controle_fenetres.py <cle>  -> assets/<dossier>/rendus/<cle>_fenetres_<texture>.jpg"""
import sys, json, glob, os
import numpy as np, cv2
R = 'C:/dev/game/'
cle = sys.argv[1]
D = R + 'assets/%s/' % glob.glob(R + 'assets/*/planches/%s.png' % cle)[0].replace(chr(92), '/').split('/')[-3]
T = D + 'textures/%s/' % cle; os.makedirs(D + 'rendus', exist_ok=True)
P = json.load(open(T + '_fenetres_posees.json'))
for tx, lst in P.items():
    f = T + tx + '.jpg'
    if not os.path.exists(f): continue
    im = cv2.imread(f); H, W = im.shape[:2]; lab = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2Lab)
    L = lab[..., 0]; mur = np.median(lab[(L > np.percentile(L, 45)) & (L < np.percentile(L, 97))], 0)
    n_rouge = 0
    for o in lst:
        x0, x1 = int(o['u0'] * W), int(o['u1'] * W); y0, y1 = int((1 - o['v1']) * H), int((1 - o['v0']) * H)
        x0, x1 = max(0, min(W - 1, x0)), max(0, min(W - 1, x1)); y0, y1 = max(0, min(H - 1, y0)), max(0, min(H - 1, y1))
        z = lab[y0:y1, x0:x1]
        ecart = float(np.median(np.sqrt(((z - mur) ** 2).sum(2)))) if z.size else 0
        c = (0, 0, 255) if ecart < 8 else ((60, 200, 60) if o['etat'] == 'vitre' else (0, 150, 255))
        n_rouge += ecart < 8
        cv2.rectangle(im, (x0, y0), (x1, y1), c, 2)
        if o['etat'] == 'roulant' and 0 < o['volet'] < 1:
            yv = int(y0 + o['volet'] * (y1 - y0)); cv2.line(im, (x0, yv), (x1, yv), c, 1)
    cv2.imwrite(D + 'rendus/%s_fenetres_%s.jpg' % (cle, tx), im)
    print('CONTROLE', cle, tx, len(lst), 'fenêtres,', n_rouge, 'sur du mur nu (rouge)')
