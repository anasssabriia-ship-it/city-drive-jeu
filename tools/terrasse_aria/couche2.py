import numpy as np, cv2
exec(open('couches.py').read().split("COUCHES =")[0])
for nom, a, b in (('plateau2', 1.30, 1.42), ('plateau3', 0.85, 1.08)):
    cv2.imwrite(r'C:\dev\game\comparaisons\terrasse_aria_20261201\releve\couche_%s.png' % nom, couche(a, b, 0.7))
