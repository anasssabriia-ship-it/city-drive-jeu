# plan.json (relevé, repère du modèle) -> C:\dev\Casa\Donnees\terrasse_aria.json (positions Unreal en cm, lu par
# ACasaTerrasse, CasaTerrasse.cpp). Hauteurs : sol du café modifié (assets/godot/angle_cafe_light.glb, triangles de sol
# et bouchons), échantillonné sous chaque objet.
#   python tools/terrasse_aria/donnees_unreal.py [glb]
import json, math, struct, sys, random
import numpy as np, cv2
sys.path.insert(0, r'C:\dev\game\tools\terrasse_aria')
from repere import ue, lacet_ue, S, Z0
GLB = sys.argv[1] if len(sys.argv) > 1 else r'C:\dev\game\assets\godot\angle_cafe_light.glb'
plan = json.load(open(r'C:\dev\game\tools\terrasse_aria\plan.json', encoding='utf-8'))
random.seed(20261201)
# ---- sol : carte des hauteurs (m au-dessus du sol de la terrasse) des triangles horizontaux de toutes les primitives
b = open(GLB, 'rb').read(); L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+L]); binb = b[28+L:]
def acc(i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    n = {'VEC3': 3, 'VEC2': 2, 'SCALAR': 1}[a['type']]; dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a['componentType']]
    return np.frombuffer(binb[o:o+a['count']*n*np.dtype(dt).itemsize], dtype=dt).reshape(-1, n)
X0, Y1, P = -16, 3, 0.02; W, H = 1600, 950
sol = np.full((H, W), np.nan, np.float32)
for pr in j['meshes'][1]['primitives']:
    pos = acc(pr['attributes']['POSITION']); idx = acc(pr['indices']).reshape(-1, 3)
    m = np.c_[pos[:, 0]*S, -pos[:, 2]*S, (pos[:, 1]-Z0)*S]
    tv = m[idx]; n_ = np.cross(tv[:, 1]-tv[:, 0], tv[:, 2]-tv[:, 0]); n_ /= np.maximum(np.linalg.norm(n_, axis=1, keepdims=True), 1e-12)
    ok = (np.abs(n_[:, 2]) > 0.9) & (tv[:, :, 2].min(1) > -0.3) & (tv[:, :, 2].max(1) < 0.3)
    for t in tv[ok]:
        pts = np.c_[(t[:, 0]-X0)/P, (Y1-t[:, 1])/P].astype(np.int32)
        msk = np.zeros((H, W), np.uint8); x0, y0 = pts.min(0); x1, y1 = pts.max(0)
        if x1 < 0 or y1 < 0 or x0 >= W or y0 >= H: continue
        cv2.fillConvexPoly(msk, pts, 1)
        hz = float(t[:, 2].mean())
        sel = msk.astype(bool)
        sol[sel] = np.fmax(sol[sel], hz) if np.isfinite(sol[sel]).any() else hz
def h_sol(x, y, r=0.15):
    px, py = int((x-X0)/P), int((Y1-y)/P); k = int(r/P)
    z = sol[max(py-k, 0):py+k+1, max(px-k, 0):px+k+1]
    z = z[np.isfinite(z)]
    return float(np.median(z)) if z.size else 0.0
def ue_sol(x, y, dz=0.0):
    return ue(x, y, h_sol(x, y) + dz)
R = '/Game/Casa/TerrasseAria/SM_%s.SM_%s'
groupes = {}
def poser(nom, x, y, lacet, e=(1, 1, 1), collision=True, cull=0, dz=0.0):
    g = groupes.setdefault(nom, dict(maillage=R % (nom, nom), collision=collision, cull=cull, instances=[]))
    p = ue_sol(x, y, dz)
    g['instances'].append([round(float(p[0]), 1), round(float(p[1]), 1), round(float(p[2]), 1), round(lacet, 2), *e])
ECH = {'ronde': (1, 1, 1), 'grande': (1.3, 1.3, 1), 'petite': (0.86, 0.86, 1)}
SETS = ['deco_the', 'deco_cafe', 'deco_mixte', 'deco_plateau']
for t in plan['tables']:
    x, y = t['modele']; lac = lacet_ue(t['yaw'])
    if t['type'] == 'rect':
        poser('table_rect', x, y, lac)
        a = math.radians(t['yaw'])
        for s in (-1, 1):
            poser(random.choice(SETS), x + s*0.30*math.cos(a), y + s*0.30*math.sin(a), lac + random.uniform(-30, 30), collision=False, cull=4500)
    else:
        poser('table_ronde', x, y, random.uniform(0, 90), ECH[t['type']])
        poser(random.choice(SETS), x, y, random.uniform(0, 360), collision=False, cull=4500)
chaises = {c['id']: c for c in plan['chaises']}
for c in plan['chaises']:
    x, y = c['reel']; poser('chaise_' + c['couleur'], x, y, lacet_ue(c['yaw']))
for p in plan['parasols']:
    x, y = p['modele']; poser('parasol_%s_%s' % ('ouvert' if p['type'] == 'ouvert' else 'ferme', p['toile']), x, y, random.uniform(0, 45))
# ---- (2026-12-02) bâche du café (tools/bache_aria/modele_bache.py) : modélisée dans le repère du relevé -> une instance à
# l'origine du relevé (sol de la terrasse), lacet du café ; Blender (x, y, z) -> Unreal local (x, -y, z) = relevé (x, y) ✓
import os
if os.path.exists(r'C:\dev\game\assets\bache_aria\bache_aria.glb'):
    o_ = ue(0, 0, 0)
    groupes['bache_aria'] = dict(maillage=R % ('bache_aria', 'bache_aria'), collision=True, cull=0,
                                 instances=[[round(float(o_[0]), 2), round(float(o_[1]), 2), round(float(o_[2]), 2), round(lacet_ue(0), 4), 1, 1, 1]])
# ---- clients : racine de Bench_Loop au bord avant de l'assise (avance), hanches sur l'assise (hauteur)
AVANCE, HAUTEUR = 0.21, 0.10
clients = []
for i, cl in enumerate(plan['clients']):
    c = chaises[cl['chaise']]; x, y = c['reel']; a = math.radians(c['yaw'])
    rx, ry = x + AVANCE*math.cos(a), y + AVANCE*math.sin(a)
    p = ue(rx, ry, h_sol(x, y) + HAUTEUR)
    clients.append([round(float(p[0]), 1), round(float(p[1]), 1), round(float(p[2]), 1), round(lacet_ue(c['yaw']), 2), (i*7) % 16, round(random.random(), 3)])
centre = ue(0, -8, 0)
out = dict(_doc='tools/terrasse_aria/donnees_unreal.py : terrasse du café Aria (ACasaTerrasse). Instances [x, y, z, lacet, sx, sy, sz] (cm, degrés) ; '
           'clients [x, y, z racine de Bench_Loop, lacet, variante FCasaFoule, phase].',
           centre=[round(float(v), 1) for v in centre], distance_clients=15000,
           client=dict(anim='/Game/Crowd/Character/Anims/Interacts/Bench_Loop.Bench_Loop', variantes=16, avance_m=AVANCE, hauteur_m=HAUTEUR),
           groupes=list(groupes.values()), clients=clients)
json.dump(out, open(r'C:\dev\Casa\Donnees\terrasse_aria.json', 'w', encoding='utf-8'), indent=0, ensure_ascii=False)
print('groupes', {g['maillage'].split('.')[-1]: len(g['instances']) for g in groupes.values()}, 'clients', len(clients))
hs = [h_sol(*c['reel']) for c in plan['chaises']]
print('sol sous les chaises : %.3f .. %.3f m' % (min(hs), max(hs)))
