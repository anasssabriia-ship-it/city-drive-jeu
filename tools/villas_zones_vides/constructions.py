"""Emprises des 12 constructions personnalisées (murs végétaux, hôtel + clôture, villas Haris/Louvers...) que Codex
avait retirées du niveau pour poser ses villas. Elles sont remises ; aucune villa ne doit les recouvrir."""
from pathlib import Path
import json, shapely
from shapely.geometry import box
R = Path(r'C:\dev\game\resultats_codex\villas_zones_rouges_20261119')
ACTEURS = json.loads((R / 'acteurs_a_retirer.json').read_text())

def emprise(marge=2.0):
    return shapely.union_all([box(a['min_game'][0], a['min_game'][1], a['max_game'][0], a['max_game'][1]).buffer(marge, join_style='mitre') for a in ACTEURS])
