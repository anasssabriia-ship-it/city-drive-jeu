import cv2
import numpy as np
import os

SRC = r'C:\Users\anass\AppData\Local\Temp\opencode\yt\9bLERxNZ6CU.f401.mp4'
REF = r'C:\dev\game\resultats_opencode\preuves\jeu_gta6.png'

def stats(img, nom):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    b, g, r = img[:, :, 0].mean(), img[:, :, 1].mean(), img[:, :, 2].mean()
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    print('%-18s RGB(%5.1f %5.1f %5.1f) lum(%5.1f sd%5.1f) sat(%5.1f) L*(%5.1f sd%4.1f) T(b-r=%+5.1f) p05=%d p50=%d p95=%d' % (
        nom, r, g, b, lum, lum.std(), hsv[:, :, 1].mean(), lab[:, :, 0].mean(), lab[:, :, 0].std(), b - r,
        np.percentile(lum, 5), np.percentile(lum, 50), np.percentile(lum, 95)))
    return lum, hsv[:, :, 1].mean()

cap = cv2.VideoCapture(SRC)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
lums, sats = [], []
for i, t in enumerate(np.linspace(0.03, 0.97, 20)):
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * t))
    ok, f = cap.read()
    if not ok:
        continue
    # petit recadrage central (enlève HUD/mini-carte)
    h, w = f.shape[:2]
    f2 = f[int(h * .1):int(h * .9), int(w * .05):int(w * .95)]
    lum, sat = stats(f2, 'frame_%02d' % i)
    lums.append(lum.mean()); sats.append(sat)
    if i % 5 == 0:
        os.makedirs(r'C:\dev\game\comparaisons\gta6_ref', exist_ok=True)
        cv2.imwrite(r'C:\dev\game\comparaisons\gta6_ref\sample_%02d.jpg' % i, f2)
cap.release()
print('moyenne video lum %.1f sd %.1f sat %.1f' % (np.mean(lums), np.std(lums), np.mean(sats)))

img = cv2.imread(REF)
if img is not None:
    lum, sat = stats(img, 'notre_jeu')
else:
    print('notre capture introuvable')
