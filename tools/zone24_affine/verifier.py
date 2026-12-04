"""Contrôle avant / après de l'affinage : noms de nœuds et de matériaux d'origine présents, boîte englobante des
nœuds d'origine identique, hauteur totale (ajouts du toit compris), triangles.
    python tools/zone24_affine/verifier.py <dossier avant> <dossier après>"""
import sys, os, glob, json, struct
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'zone24'))
from glb_monde import triangles
def entete(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n])
A, B = sys.argv[1:3]; mauvais = 0
for f in sorted(glob.glob(os.path.join(B, '*.glb'))):
    o = os.path.join(A, os.path.basename(f)); ga, gb = entete(o), entete(f)
    na = {n.get('name') for n in ga['nodes']}; nb = {n.get('name') for n in gb['nodes']}
    ma = {m['name'] for m in ga['materials']}; mb = {m['name'] for m in gb['materials']}
    Ta = triangles(o, True); Tb = triangles(f, True)
    va = np.concatenate([t.reshape(-1, 3) for _, t in Ta]); vb_or = np.concatenate([t.reshape(-1, 3) for k, t in Tb if not k.endswith('_aff') and not k.startswith(('parabole_', 'mat_'))])
    va_or = np.concatenate([t.reshape(-1, 3) for k, t in Ta if not k.startswith(('parabole_', 'mat_'))])
    vb = np.concatenate([t.reshape(-1, 3) for _, t in Tb])
    d = np.abs(np.r_[va_or.min(0) - vb_or.min(0), va_or.max(0) - vb_or.max(0)]).max()
    ok = na <= nb and ma <= mb and d < 0.01
    mauvais += not ok
    print('%-24s %s noeuds-%d mats-%d  ecart %.3f  haut %.2f->%.2f  tris %d->%d' % (os.path.basename(f)[:-4], 'OK ' if ok else 'ECHEC', len(na - nb), len(ma - mb), d, va[:, 1].max(), vb[:, 1].max(),
          sum(len(t) for _, t in Ta), sum(len(t) for _, t in Tb)))
    if not ok: print('    noeuds manquants', sorted(na - nb)[:8], 'mats manquants', sorted(ma - mb)[:8])
print('ECHECS', mauvais)
