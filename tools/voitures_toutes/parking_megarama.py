# (2026-11-30) Parking Megarama : les 30 voitures garées étaient figées dans un seul maillage (SM_parking_megarama_voitures,
# copies du pack low-poly, tools/corniche_elargie/build_parking.py) -> impossibles à prendre. On écrit leurs places
# (+ les 4 voitures bâchées) dans C:/dev/Casa/Donnees/parking_fixe.json ; ACasaCirculation masque le maillage figé, pose
# à ces places des voitures conduisibles (garées, comme les autres) et les 4 bâches (SM_bachee, voitures_trafic.py).
# Même calcul que build_parking.py place() ; jeu (x, y haut, z) -> Unreal (x, z, y) * 100.
#   blender -b -P tools/voitures_toutes/parking_megarama.py
import bpy, json, math, os
import numpy as np
from mathutils import Matrix, Vector
JEU = r'C:\dev\game'
P = json.load(open(os.path.join(JEU, 'tools', 'corniche_elargie', 'parking_plan.json'), encoding='utf8'))
V = lambda p, y: Vector((float(p[0]), -float(p[1]), float(y)))
# modèles conduisibles de taille voisine (berlines, citadines), tirés d'après le numéro de la place
MODELES = ['car_lite', 'honda_civic', 'ford_fusion', 'lada_jigouli', 'petit_taxi', 's600', 'mercedes_a45', 'tesla_model_s',
           'cs_vehCar_vehicle02', 'cs_vehCar_vehicle05', 'mercedes_cls55', 'bmw_m8', 'cs_vehCar_vehicle07', 'petit_taxi']

def ue_depuis_blender(M):
    """matrice Blender (place()) -> position Unreal (cm) de l'origine et lacet (deg) de l'axe X du modèle."""
    def jeu(b): return np.array([b[0], b[2], -b[1]])           # Blender -> jeu (x, y, z)
    def ue(j): return np.array([j[0], j[2], j[1]]) * 100        # jeu -> Unreal
    o = ue(jeu(M @ Vector((0, 0, 0)))); x = ue(jeu(M @ Vector((1, 0, 0)))) - o
    return [round(float(v), 1) for v in o], round(math.degrees(math.atan2(x[1], x[0])), 2)

def place(lo, hi, stall, flip):
    long_y = (hi[1] - lo[1]) >= (hi[0] - lo[0]); c = (lo + hi) / 2
    s = P['stalls'][stall]; q = np.array(s['q'])
    depth = q[3] - q[0]; depth /= np.linalg.norm(depth)
    if flip: depth = -depth
    yaw = math.atan2(-depth[1], depth[0])
    pre = Matrix.Rotation(-math.pi / 2, 4, 'Z') if long_y else Matrix.Identity(4)
    return Matrix.Translation(V(s['c'], -lo[2])) @ Matrix.Rotation(yaw, 4, 'Z') @ pre @ Matrix.Translation(Vector((-c[0], -c[1], 0)))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(JEU, 'assets', 'parking_megarama', 'covered_car.glb'))
co = np.array([(o.matrix_world @ v.co)[:] for o in bpy.context.scene.objects if o.type == 'MESH' for v in o.data.vertices])
lo, hi = co.min(0), co.max(0)
sortie = {'masquer': 'SM_parking_megarama_voitures', 'bachees': [], 'voitures': []}
for k, i in enumerate(P['covered']):
    pos, lacet = ue_depuis_blender(place(lo, hi, i, bool(k % 2)))
    sortie['bachees'].append({'pos': pos, 'lacet': lacet})
# voitures conduisibles : centrées sur la place, avant vers le fond de la place (lo/hi d'une boîte centrée, longueur en x)
b = np.array([-1.0, -0.5, 0.0]); h = np.array([1.0, 0.5, 1.0])
for k, c in enumerate(P['cars']):
    pos, lacet = ue_depuis_blender(place(b, h, c['stall'], c['flip']))
    sortie['voitures'].append({'pos': pos, 'lacet': lacet, 'modele': MODELES[c['stall'] % len(MODELES)], 'place': c['stall']})
json.dump(sortie, open(r'C:\dev\Casa\Donnees\parking_fixe.json', 'w', encoding='utf8'), indent=1)
print('parking_fixe.json :', len(sortie['bachees']), 'bâches,', len(sortie['voitures']), 'voitures', sortie['voitures'][0])
