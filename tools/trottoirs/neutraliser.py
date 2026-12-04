"""Neutralise les restes de trottoir trouvés par restes.py (2026-11-23) : dans les tuiles export_unreal/tuiles/<tuile>.glb,
leurs triangles deviennent dégénérés (trois indices identiques : même taille de fichier, ignorés à l'import, comme
tools/mur_vegetalise/vider_ilot.py). Sauvegarde <tuile>.glb.bak-20261123 une fois ; repart toujours de la sauvegarde.
Ensuite : réimport dans Unreal (tools/trottoirs/unreal_tuiles.py, CASA_TUILES=SM_tile__1_0,...).
    python tools/trottoirs/neutraliser.py"""
from pathlib import Path
import json, struct, shutil
import numpy as np
ICI = Path(__file__).parent; T = Path(r'C:\dev\game\export_unreal\tuiles')
R = json.loads((ICI / 'restes.json').read_text())
for tuile, restes in R.items():
    f = T / (tuile + '.glb'); sv = f.with_name(f.name + '.bak-20261123')
    if not sv.exists(): shutil.copy2(f, sv)
    d = bytearray(sv.read_bytes()); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B0 = 20 + n + 8
    nt = 0
    for r in restes:
        a = J['accessors'][r['indices']]; v = J['bufferViews'][a['bufferView']]; o = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        dt = {5121: '<u1', 5123: '<u2', 5125: '<u4'}[a['componentType']]; sz = np.dtype(dt).itemsize
        I = np.frombuffer(bytes(d[o:o + a['count'] * sz]), dt).reshape(-1, 3).copy()
        k = np.array(r['triangles']); I[k, 1] = I[k, 0]; I[k, 2] = I[k, 0]; nt += len(k)
        d[o:o + a['count'] * sz] = I.astype(dt).tobytes()
    f.write_bytes(d); print(tuile, nt, 'triangles neutralisés')
