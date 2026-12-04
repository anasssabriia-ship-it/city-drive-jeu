"""Morocco Mall d'après l'image satellite de l'utilisateur (2026-11-24, « le Morocco Mall, je veux qu'il ait la même forme que
sur l'image satellite ») : comparaisons/grand_chantier_20261124/lotE/satellite.png (1672 x 941).
Calage sur la carte du jeu (rond-point au nord du mall = (1005, 212) px <-> jeu (-6595,2, 2961,3) ; boulevard sud-est :
(1400, 555) px <-> (-6343, 3161) ; îlot de rues (1080, 500) <-> (-6548, 3142)) : 0,63 m par pixel, sans rotation.
Contours relevés à la main sur l'image (px) -> plan.json (mètres du jeu) : bâtiment, coupoles, sphère, lagune, chapiteau.
    python tools/morocco_mall/plan.py"""
import json
from pathlib import Path
K, SR, GR = 0.63, (1005, 212), (-6595.2, 2961.3)
def g(p): return [round(GR[0] + K * (p[0] - SR[0]), 2), round(GR[1] + K * (p[1] - SR[1]), 2)]
def gl(ps): return [g(p) for p in ps]
BAT = [(845, 227), (880, 232), (900, 255), (905, 290), (900, 330), (870, 390), (815, 460), (750, 510), (675, 570), (600, 620), (525, 675),
       (450, 735), (410, 790), (395, 785), (350, 725), (305, 665), (310, 650), (450, 525), (595, 415), (700, 345), (795, 280)]
LAGUNE = [(470, 440), (500, 390), (550, 345), (625, 305), (700, 267), (715, 270), (680, 320), (625, 365), (560, 405), (500, 435), (475, 445)]
plan = dict(_doc=__doc__.split('\n')[0], echelle=K, sat_ref=SR, jeu_ref=GR,
            batiment=gl(BAT), lagune=gl(LAGUNE),
            coupole_nord=dict(c=g((830, 300)), r=25.0), sphere=dict(c=g((910, 232)), r=23.5),
            ovale=dict(c=g((608, 500)), a=32.0, b=22.0, angle=-40.0),
            coupole_sud=dict(c=g((475, 625)), r=16.0), petite_coupole=dict(c=g((545, 557)), r=8.0),
            chapiteau=dict(c=g((252, 775)), r=25.0))
Path(__file__).with_name('plan.json').write_text(json.dumps(plan, indent=1))
print(json.dumps({k: v for k, v in plan.items() if k not in ('batiment', 'lagune', '_doc')}))
