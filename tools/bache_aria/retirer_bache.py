# Retire l'auvent (bâche) fondu dans le scan du café Aria : toile en pente, lambrequins, stores baissés, joues latérales,
# poteaux, manivelle. Comme pour la terrasse, seuls les indices du maillage « rebuilt » changent (sauvegarde
# assets/godot/angle_cafe_light.glb.avant_bache). Façade, enseigne « Aria », caissons, plafond sous l'étage gardés.
#   python tools/bache_aria/retirer_bache.py [--essai sortie.glb]
# Repère du relevé (m) : x, y du glb Blender x33,687, h au-dessus du sol de la terrasse (comme tools/terrasse_aria).
import json, struct, sys, os, shutil
import numpy as np, cv2
SRC = r'C:\dev\game\assets\godot\angle_cafe_light.glb'
SAUVE = SRC + '.avant_bache'
S = 33.687; Z0 = -0.3144
R = json.load(open(r'C:\dev\game\tools\bache_aria\bache.json', encoding='utf-8'))
essai = sys.argv[sys.argv.index('--essai')+1] if '--essai' in sys.argv else None
if not os.path.exists(SAUVE): shutil.copy2(SRC, SAUVE)
b = open(SAUVE, 'rb').read()
L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+L])
BL = struct.unpack('<I', b[20+L:24+L])[0]; binb = bytearray(b[28+L:28+L+BL])
def acc(i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
    dt = {5126: np.float32, 5125: np.uint32}[a['componentType']]; n = {'VEC3': 3, 'VEC2': 2, 'SCALAR': 1}[a['type']]
    o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(bytes(binb[o:o+a['count']*n*4]), dtype=dt).reshape(-1, n) if n > 1 else np.frombuffer(bytes(binb[o:o+a['count']*4]), dtype=dt)
prim = j['meshes'][1]['primitives'][0]
pos = acc(prim['attributes']['POSITION']); idx = acc(prim['indices']).reshape(-1, 3)
comp = np.load(r'C:\dev\game\tools\terrasse_aria\comp_glb.npy')        # composantes du glb d'origine (mêmes sommets)
m = np.c_[pos[:, 0]*S, -pos[:, 2]*S, (pos[:, 1]-Z0)*S]
nc = comp.max()+1; mn = np.full((nc, 3), 1e9); mx = np.full((nc, 3), -1e9); np.minimum.at(mn, comp, m); np.maximum.at(mx, comp, m)
ctr = m[idx].mean(1); tc = comp[idx[:, 0]]
# bande de l'auvent : entre la ligne de façade B (haut de la toile) et le bord avant F poussé de 0,6 m vers la rue
F = np.array(R['bord_avant']); B = np.array(R['ligne_facade'])
def decale(poly, dist):
    out = []
    for k in range(len(poly)):
        a = poly[max(k-1, 0)]; c_ = poly[min(k+1, len(poly)-1)]; t = c_-a; t /= np.linalg.norm(t)
        out.append(poly[k] + dist*np.array([t[1], -t[0]]))       # normale vers la rue (droite du sens de parcours)
    return np.array(out)
bande = np.r_[decale(F, 0.6), B[::-1]].astype(np.float32)
dans = np.array([cv2.pointPolygonTest(bande, (float(x), float(y)), False) >= 0 for x, y in ctr[:, :2]])
dans_t = dans & (ctr[:, 2] > 2.6)
# poteaux + manivelle : cylindres autour des pieds relevés
poteau = np.zeros(len(idx), bool)
for px, py in R['poteaux']: poteau |= (np.hypot(ctr[:, 0]-px, ctr[:, 1]-py) < 0.35) & (ctr[:, 2] < 5.7)
# îlots : retirés s'ils sont bas (< 6,15 m : pas l'enseigne, pas la façade) et surtout dans la bande ou un poteau
nb = np.bincount(tc, minlength=nc); nin = np.bincount(tc, weights=(dans_t | poteau).astype(float), minlength=nc)
ret_ile = (mx[:, 2] <= 6.15) & (nb > 0) & (nin >= 0.5*np.maximum(nb, 1))
for i in R.get('iles_en_plus', []): ret_ile[i] = True
for i in R.get('iles_gardees', []): ret_ile[i] = False
ret = ret_ile[tc]
# plafond sous l'étage (îlot 67, 5,6 m) : seulement sa partie sous la toile (dans la bande)
for i in R.get('plafonds', []): ret |= (tc == i) & dans
garde = idx[~ret]
print('triangles', len(idx), '->', len(garde), '(-%d)' % int(ret.sum()), '; îlots retirés', int(ret_ile.sum()))
np.save(r'C:\dev\game\tools\bache_aria\iles_retirees.npy', np.nonzero(ret_ile)[0])
a = j['accessors'][prim['indices']]; v = j['bufferViews'][a['bufferView']]
o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
data = garde.astype(np.uint32).tobytes(); binb[o:o+len(data)] = data; a['count'] = int(garde.size)
js = json.dumps(j, separators=(',', ':')).encode(); js += b' '*((4-len(js) % 4) % 4)
out = struct.pack('<III', 0x46546C67, 2, 12+8+len(js)+8+len(binb)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(binb), 0x004E4942) + bytes(binb)
open(essai or SRC, 'wb').write(out); print('écrit', essai or SRC)
