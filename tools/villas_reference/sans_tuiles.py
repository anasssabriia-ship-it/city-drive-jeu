"""Les villas à toit de tuiles du catalogue (31-35, famille « Toiture tuilée ») ne ressemblent pas à la planche de
référence (toits plats à corniche) : remplacées par un modèle à toit plat de même emprise et même parité (style de clôture).
Réécrit C:/dev/Casa/Donnees/villas_cotieres_implantation.json (appelé aussi en fin de tools/villas_zones_vides/installer.py).
    python tools/villas_reference/sans_tuiles.py"""
from pathlib import Path
import json, collections
REMPLACE = {31: 5, 32: 14, 33: 13, 34: 18, 35: 43}
def appliquer(chemin=Path(r'C:\dev\Casa\Donnees\villas_cotieres_implantation.json')):
    d = json.loads(chemin.read_text()); n = collections.Counter()
    for c in d['cells']:
        for h in c['houses']:
            if int(h[0]) in REMPLACE: n[int(h[0])] += 1; h[0] = REMPLACE[int(h[0])]
    chemin.write_text(json.dumps(d, separators=(',', ':'))); print('toits de tuiles remplacés', dict(n)); return n
if __name__ == '__main__': appliquer()
