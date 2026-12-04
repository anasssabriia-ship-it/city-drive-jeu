"""Façade principale, aile en retour et pignon relevés séparément."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fiche_planches import configure

configure(globals(), "bandeaux_calcaire", 25, 15, 26.2, {
    "avant": (1114,25,1411,347),
    "arriere": (1014,805,1377,1054),
    "droite": (1145,404,1312,726),
    "gauche": ((109,854),(310,811),(310,1056),(103,1056)),
    "mur": (1154,433,1181,466),
})


