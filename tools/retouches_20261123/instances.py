"""Retouches du 23/11/2026 (tracés de l'utilisateur sur la carte interactive) sur instances.bin — appelé à la fin de
tools/villas_reference/murs_hauts.py (après arbres_zone) ; rejouable :
  1. clotures_ajouts_anfa : murets, haies, portails et couronne de palmiers des villas AjoutsAnfa de Codex ;
  2. rochers : rochers du tracé bleu 20 supprimés, les autres -> Concarneau, nappes de beach_rocks13 dans les zones vides ;
  3. plantes posées sur les trottoirs retirés au milieu de la route (chaussee.json, + 1 m) : retirées.
    python tools/retouches_20261123/instances.py"""
from pathlib import Path
import json, struct, sys, shutil
import numpy as np, shapely
from shapely.geometry import shape
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI))
sys.path.insert(0, 'C:/dev/game/tools/villas_reference'); from haies_taillees import lire
BIN = Path(r'C:\dev\Casa\Donnees\instances.bin')

def plantes_sur_chaussee(chemin):
    z = shape(json.loads((ICI / 'chaussee.json').read_text())['zone']).buffer(1.0); shapely.prepare(z)
    tete, groupes = lire(chemin.read_bytes()); n = 0; out = []
    for (a, b), m in groupes:
        if (b.startswith('tree') or b.startswith('median')) and len(m):
            k = shapely.contains_xy(z, m[:, 9] / 100, m[:, 10] / 100); n += int(k.sum()); m = m[~k]
        out.append(([a, b], m))
    o = bytearray(tete); struct.pack_into('<I', o, 8, len(out))
    for noms, m in out:
        for t_ in noms: bb = t_.encode(); o += struct.pack('<H', len(bb)) + bb
        o += struct.pack('<I', len(m)) + m.astype('<f4').tobytes()
    chemin.write_bytes(o); print('plantes retirées de la chaussée :', n)

def appliquer(chemin=BIN):
    import clotures_ajouts_anfa, rochers
    clotures_ajouts_anfa.appliquer(chemin); rochers.appliquer(chemin); plantes_sur_chaussee(chemin)
    # (2026-11-24) grand chantier : palmiers longs, plantes sur la chaussée rendue, rochers... (tools/grand_chantier/instances_gc.py)
    sys.path.insert(0, 'C:/dev/game/tools/grand_chantier'); import instances_gc; instances_gc.appliquer(chemin)

if __name__ == '__main__':
    sv = BIN.with_name(BIN.name + '.bak-20261123-retouches')
    if not sv.exists(): shutil.copy2(BIN, sv)
    appliquer()
