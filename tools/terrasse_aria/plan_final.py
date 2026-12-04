# Plan de la terrasse du café Aria (2026-12-01) -> plan.json.
# Repère « modèle » : mètres, x/y du glb (Blender, x33,687), h au-dessus du sol de la terrasse (z Blender -0,3144).
# Les objets du modèle sont ~1,6x trop grands (assise 0,72 m, plateau 1,2 m) : les nouveaux sont à l'échelle réelle,
# posés aux mêmes centres (tables, parasols, chaises seules) ; les chaises autour d'une table gardent leur angle et sont
# rapprochées du bord de la table réelle (sinon 40 cm de vide entre la chaise et la table).
import numpy as np, cv2, json, math, random
from collections import Counter
D = r'C:\dev\game\tools\terrasse_aria'
OUT = r'C:\dev\game\comparaisons\terrasse_aria_20261201\releve'
S = 33.687; Z0 = -0.3144
r = json.load(open(D + r'\releve_brut.json'))
ras = np.load(D + r'\raster.npz'); col = ras['col']
X0, Y1, P = -16, 3, 0.02
def pix(x, y): return int(round((x-X0)/P)), int(round((Y1-y)/P))
def couleur(x, y, rr=0.12):
    px, py = pix(x, y); k = int(rr/P)
    z = col[max(py-k, 0):py+k+1, max(px-k, 0):px+k+1].reshape(-1, 3).astype(float)
    return z.mean(0)/255
random.seed(20261201)
# ---------- tables
tables = []
for t in r['tables']:
    if t['l'] < 0.7: continue
    L, l = t['L'], t['l']
    typ = 'rect' if (L >= 1.6 and L/l > 1.35) else ('grande' if L >= 1.6 else ('ronde' if L >= 1.15 else 'petite'))
    yaw = math.degrees(math.atan2(t['axe'][1], t['axe'][0]))
    tables.append(dict(type=typ, c=t['c'], yaw=yaw, modele=dict(L=round(L, 2), l=round(l, 2), h=round(t['h'], 2))))
# ajouts à la main (relevé visuel : plateaux bas ou petits, îlots 5425 et 14045 du modèle)
for x, y in ((-2.25, -9.70), (1.15, -9.30)):
    tables.append(dict(type='ronde', c=[x, y], yaw=0.0, modele=dict(L=0.8, l=0.75, h=1.2), manuel=True))
def rayon_reel(tb, d):
    if tb['type'] == 'ronde': return 0.36
    if tb['type'] == 'grande': return 0.46
    if tb['type'] == 'petite': return 0.31
    a = math.radians(tb['yaw']); u = np.array([math.cos(a), math.sin(a)])
    cl = abs(float(np.dot(d, u)))                       # 1 = bout de la table, 0 = côté long
    return 0.36 + (0.62-0.36)*cl**2
# ---------- chaises (dossiers) : centre de l'assise du modèle = dossier + 0,42 m vers l'avant
tetes = [dict(c=np.array(h['c']), pris=False) for h in r['tetes']]
chaises = []
for dsr in r['dossiers']:
    b = np.array(dsr['c']); a = np.array(dsr['axe']); nrm = np.array([-a[1], a[0]])
    th = min(tetes, key=lambda h: np.linalg.norm(h['c']-b)); tb = min(tables, key=lambda tt: np.linalg.norm(np.array(tt['c'])-b))
    ref = th['c'] if np.linalg.norm(th['c']-b) < 0.8 else np.array(tb['c'])
    if np.dot(ref-b, nrm) < 0: nrm = -nrm
    chaises.append(dict(c=b+0.42*nrm, dos=b, avant=nrm, couleur=couleur(*b)))
for h in tetes:
    ch = min(chaises, key=lambda c: np.linalg.norm(c['c']-h['c']))
    if np.linalg.norm(ch['c']-h['c']) < 0.6 and not ch.get('client'): ch['client'] = h; h['pris'] = True
for h in tetes:                                          # tête sans chaise : chaise sous la tête (dossier caché par le corps)
    if h['pris']: continue
    tb = min(tables, key=lambda tt: np.linalg.norm(np.array(tt['c'])-h['c']))
    d = np.array(tb['c'])-h['c']; d /= np.linalg.norm(d)
    chaises.append(dict(c=h['c'].copy(), dos=h['c']-0.42*d, avant=d, couleur=np.array([0.1, 0.1, 0.1]), client=h, ajoutee=True)); h['pris'] = True
for ch in chaises:
    tb = min(range(len(tables)), key=lambda i: np.linalg.norm(np.array(tables[i]['c'])-ch['c']))
    T = tables[tb]; dv = ch['c']-np.array(T['c']); dist = np.linalg.norm(dv)
    ch['table'] = tb if dist < 1.9 else None
    if ch['table'] is not None:
        u = dv/dist
        ch['reel'] = np.array(T['c']) + u*(rayon_reel(T, u)+0.30); ch['face'] = -u
    else:
        ch['reel'] = ch['c']; ch['face'] = ch['avant']
# doublons : deux chaises posées à moins de 0,5 m -> on garde celle qui a un client (sinon la première)
garde = []
for ch in sorted(chaises, key=lambda c: (not c.get('client'), c.get('ajoutee', False))):
    if any(np.linalg.norm(ch['reel']-g['reel']) < 0.5 for g in garde):
        autre = min(garde, key=lambda g: np.linalg.norm(ch['reel']-g['reel']))
        if ch.get('client') and not autre.get('client'): autre['client'] = ch['client']
        continue
    garde.append(ch)
chaises = garde
PAL = {'noir': (0.08, 0.08, 0.08), 'rouge': (0.55, 0.08, 0.06), 'jaune': (0.75, 0.6, 0.1), 'blanc': (0.8, 0.8, 0.78), 'bleu': (0.12, 0.2, 0.5), 'rotin': (0.6, 0.4, 0.2)}
import colorsys
dmask = np.load(D + r'\couches.npz')['dossier'] > 0
def couleur_dossier(x, y, k=8):
    """Albédo médian du dossier (texture du modèle, pixels de la couche « dossier » autour du point)."""
    px, py = pix(x, y); sl = (slice(max(py-k, 0), py+k+1), slice(max(px-k, 0), px+k+1))
    m_ = dmask[sl]; z = col[sl][m_] if m_.any() else col[sl].reshape(-1, 3)
    return np.median(z.astype(float), 0)/255
for ch in chaises:
    if not ch.get('ajoutee'): ch['couleur'] = couleur_dossier(*ch['dos'])
def nom_couleur(c):
    h, s_, v_ = colorsys.rgb_to_hsv(*[float(x) for x in c]); h *= 360
    if v_ > 0.32 and s_ < 0.15: return 'blanc'
    if v_ > 0.3 and s_ > 0.7 and (h < 15 or h > 340): return 'rouge'
    if v_ > 0.4 and 35 <= h <= 60: return 'jaune'
    if 200 <= h <= 250 and s_ > 0.3: return 'bleu'
    if 0.11 < v_ < 0.3 and 12 <= h <= 40: return 'rotin'
    return 'noir'
parasols = [dict(type='ouvert', c=[-9.30, -10.67], toile='blanc'), dict(type='ouvert', c=[-6.35, -6.82], toile='blanc'),
            dict(type='ouvert', c=[6.38, -6.80], toile='brun'), dict(type='ouvert', c=[9.93, -10.66], toile='blanc'),
            dict(type='ferme', c=[-13.13, 0.80], toile='blanc'), dict(type='ferme', c=[13.09, 0.78], toile='brun')]
def yaw_de(v): return math.degrees(math.atan2(v[1], v[0]))
plan = dict(_doc='tools/terrasse_aria/plan_final.py : relevé de la terrasse du café Aria. Repère modèle (m) : x,y du glb Blender x33,687 ; '
            'yaw en degrés dans ce plan (0 = +x) ; chaise : yaw = sens où l on regarde assis (vers la table). modele = position relevée, reel = position posée.',
            echelle=S, z0_blender=Z0,
            tables=[dict(id='T%d' % i, type=t['type'], modele=[round(t['c'][0], 3), round(t['c'][1], 3)], yaw=round(t['yaw'], 1), taille_modele=t['modele']) for i, t in enumerate(tables)],
            chaises=[], clients=[], parasols=[dict(id='U%d' % i, type=p['type'], modele=p['c'], toile=p['toile']) for i, p in enumerate(parasols)])
for i, ch in enumerate(chaises):
    plan['chaises'].append(dict(id='C%d' % i, modele=[round(float(ch['c'][0]), 3), round(float(ch['c'][1]), 3)], reel=[round(float(ch['reel'][0]), 3), round(float(ch['reel'][1]), 3)],
                                yaw=round(yaw_de(ch['face']), 1), table=('T%d' % ch['table']) if ch['table'] is not None else None,
                                couleur=nom_couleur(ch['couleur']), ajoutee=bool(ch.get('ajoutee', False))))
    if ch.get('client'):
        plan['clients'].append(dict(id='P%d' % len(plan['clients']), chaise='C%d' % i, tete_modele=[round(float(ch['client']['c'][0]), 3), round(float(ch['client']['c'][1]), 3)],
                                    couleur_haut=[round(float(x), 3) for x in couleur(*ch['client']['c'], 0.2)]))
json.dump(plan, open(D + r'\plan.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(plan['tables']), 'tables', Counter(t['type'] for t in plan['tables']), len(plan['chaises']), 'chaises', Counter(c['couleur'] for c in plan['chaises']),
      len(plan['clients']), 'clients', sum(c['ajoutee'] for c in plan['chaises']), 'chaises ajoutées sous une tête')
img = cv2.imread(OUT + r'\raster_couleur.png'); img = cv2.convertScaleAbs(img, alpha=1.6, beta=25)
TT = {'rect': (1.2, 0.7), 'grande': (0.9, 0.9), 'ronde': (0.7, 0.7), 'petite': (0.6, 0.6)}
for t in plan['tables']:
    w, h = TT[t['type']]; c = pix(*t['modele'])
    if t['type'] == 'rect': cv2.drawContours(img, [cv2.boxPoints((c, (w/P, h/P), -t['yaw'])).astype(np.int32)], 0, (0, 255, 0), 2)
    else: cv2.circle(img, c, int(w/2/P), (0, 255, 0), 2)
    cv2.putText(img, t['id'], c, cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
for ch in plan['chaises']:
    c = pix(*ch['reel']); cv2.drawContours(img, [cv2.boxPoints((c, (0.46/P, 0.46/P), -ch['yaw'])).astype(np.int32)], 0, (0, 200, 255) if not ch['ajoutee'] else (0, 80, 255), 2)
    a = math.radians(ch['yaw']); cv2.arrowedLine(img, c, (int(c[0]+14*math.cos(a)), int(c[1]-14*math.sin(a))), (0, 200, 255), 1)
    cv2.line(img, pix(*ch['modele']), c, (160, 160, 160), 1)
    cv2.putText(img, ch['id'], (c[0]-10, c[1]+22), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 200, 255), 1)
for p in plan['clients']:
    cv2.circle(img, pix(*p['tete_modele']), 6, (255, 0, 255), -1)
for p in plan['parasols']:
    cv2.circle(img, pix(*p['modele']), int((1.35 if p['type'] == 'ouvert' else 0.25)/P), (255, 255, 0), 2)
cv2.imwrite(OUT + r'\plan_controle.png', img)
