"""Blocs d'immeubles entièrement vidés par decouper.py (aucun triangle non dégénéré) : un glb vide ne s'importe pas dans
Unreal ; la chaîne (run.ps1) supprime leurs acteurs au lieu de les réimporter.    python -c "import vides; print(vides.vides())" """
import json, sys
import numpy as np
sys.path.insert(0, 'C:/dev/game/tools/zone24'); from batiments_entiers import GLB
def vides():
    m = json.load(open('C:/dev/game/assets/independants/batiments.json', encoding='utf8')); out = []
    for s in m['sources']:
        if s.startswith('tuiles/'): continue
        n = 0
        for _, _, P, I in GLB('C:/dev/game/' + s).geometry((0, 0, 0)):
            T = P[I]; n += int((np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-9).sum())
        if n == 0: out.append(s)
    return out

def changes():
    """Tuiles / blocs dont des triangles ont été retirés (un masque existe), vides compris."""
    from pathlib import Path
    m = json.load(open('C:/dev/game/assets/independants/batiments.json', encoding='utf8'))
    return [s for s in m['sources'] if (Path('C:/dev/game/assets/independants/masques') / (s.replace('/', '__') + '.npz')).exists()]
