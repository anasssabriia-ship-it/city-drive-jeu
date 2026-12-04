"""Dimensions estimées en mètres, relevés de façade en pixels de la planche."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fiche_planches import configure

configure(globals(), "balcons_saumon", 48, 16, 21.3, {
    "avant": (182, 614, 660, 827),
    "arriere": (931, 881, 1359, 1055),
    "droite": (620, 888, 766, 1055),
    "gauche": ((232,254),(479,45),(479,551),(232,539)),
    "mur": (685,908,709,927),
})

