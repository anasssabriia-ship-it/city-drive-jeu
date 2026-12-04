"""Mise à jour de la carte HD sur les seuls quartiers modifiés (2026-11-27 soir, l'utilisateur : « juste les quartiers
modifiés ces derniers jours ») : tuiles HD (tools/carte_hd/tuiles_20261127.json, calculées sur les zones de
tools/zone24/zones.json : zone24, zone29, bourgogne, bourgogne2, bourgogne3, emprises + repères, marge 60 m) effacées puis
recapturées par ville.py (qui ne prend que les tuiles manquantes), puis publication.
    python tools/carte_hd/maj_quartiers.py"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ville
d = ville.dossier(); T = json.load(open(Path(__file__).resolve().parent / 'tuiles_20261127.json'))
for i, j in T:
    for n in ('%d_%d.jpg' % (i, j), 'm_%d_%d.jpg' % (i, j)):
        (d / n).unlink(missing_ok=True)
print(len(T), 'tuiles effacées', flush=True)
ville.capturer(); ville.publier()
