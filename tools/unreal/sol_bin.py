# Plancher de sécurité (2026-11-12) : des boîtes de collision invisibles juste sous le sol de toute la terre
# ferme (assets/map/shore.png du jeu : 0 = terre), sauf les trémies, passages souterrains et creux (repères
# tremie / underpass / enterre / fosse, + 15 m) : plus de chute dans une fente du sol (bout d'un terre-plein…).
# Cases de 40 m, fusionnées en bandes par rangée. Écrit C:\dev\Casa\Donnees\sol.bin :
#   'CASS' u32 n, puis n x 4 float (x0, z0, x1, z1 en m, repère du jeu).
import json, struct, sys, os
import numpy as np
from PIL import Image
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep
JEU = r'C:\dev\game'
carte = json.load(open(JEU + r'\assets\map\map.json'))
rive = np.array(Image.open(JEU + r'\assets\map\shore.png'))
if rive.ndim == 3: rive = rive[..., 0]
px = carte['size'] / rive.shape[0]   # m par pixel
man = json.load(open(JEU + r'\export_unreal\manifeste.json', encoding='utf8'))
CREUX = []
DECOUPES = []
for r in man['reperes'] + man['reperesTraites']:
    nom = (r.get('url') or r.get('source') or r.get('fichier') or '').lower()
    if r.get('bornes') and any(k in nom for k in ('tremie', 'underpass', 'enterre', 'fosse', 'tunnel')):
        # Les grandes bornes des trémies englobaient des rues voisines intactes : utiliser leurs vraies ouvertures.
        donnees = os.path.join(JEU, os.path.splitext(r.get('url') or '')[0] + '.json')
        if r.get('url') and os.path.isfile(donnees):
            description = json.load(open(donnees, encoding='utf8'))
            coupes = description.get('cut', [])
            if coupes:
                for contour in coupes:
                    polygone = Polygon(contour)
                    if polygone.is_valid and not polygone.is_empty: DECOUPES.append(polygone.buffer(2.0))
                continue
        (x0, _, z0), (x1, _, z1) = r['bornes']; CREUX.append((x0 - 15, z0 - 15, x1 + 15, z1 + 15))
ouvertures = prep(unary_union(DECOUPES)) if DECOUPES else None
print('creux exclus :', len(CREUX))
C = 40.0
nx = int(carte['size'] // C)
boites = []
for j in range(nx):
    z0 = carte['minZ'] + j * C
    debut = None
    for i in range(nx + 1):
        ok = False
        if i < nx:
            x0 = carte['minX'] + i * C
            # terre si toute la case est à 0 sur la carte du rivage
            a, b = int((x0 - carte['minX']) / px), int((z0 - carte['minZ']) / px)
            bloc = rive[b:b + int(C / px) + 1, a:a + int(C / px) + 1]   # (lignes de l'image le long de +z)
            ok = bloc.size > 0 and bloc.max() == 0 and not any(cx0 < x0 + C and cx1 > x0 and cz0 < z0 + C and cz1 > z0 for cx0, cz0, cx1, cz1 in CREUX)
            if ok and ouvertures and ouvertures.intersects(box(x0, z0, x0 + C, z0 + C)): ok = False
        if ok and debut is None: debut = carte['minX'] + i * C
        if not ok and debut is not None:
            boites.append((debut, z0, carte['minX'] + i * C, z0 + C)); debut = None
out = bytearray(b'CASS' + struct.pack('<I', len(boites)))
for b in boites: out += struct.pack('<4f', *b)
sortie = sys.argv[1] if len(sys.argv) > 1 else r'C:\dev\Casa\Donnees\sol.bin'
open(sortie, 'wb').write(out)
print(len(boites), 'bandes de plancher ->', sortie)
