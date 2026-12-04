"""Remove placements only inside the retired Hassan II boulevard median."""
from pathlib import Path
import json,numpy as np
from shapely.geometry import shape
from shapely import contains_xy
ZONE=Path(__file__).resolve().parents[1]/'promenade_retrait_median.json'
def modifier(modeles):
    if not ZONE.exists():return modeles
    zone=shape(json.loads(ZONE.read_text())['geometry']);out=[];removed=0
    for nom,mats in modeles:
        a=np.asarray(mats)
        if not len(a):out.append((nom,mats));continue
        mask=contains_xy(zone,a[:,12],a[:,14])
        removed+=int(mask.sum());out.append((nom,a[~mask] if mask.any() else mats))
    print('promenade: retired median placements removed:',removed)
    return out
