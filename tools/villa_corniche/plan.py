"""Deux maisons posées sur les repères de l'utilisateur dans Godot (2026-11-08) :
- au palmier (palm_tree_tall3, l'angle corniche / rue latérale vers (-3678, 887)) : la villa de sa planche
  ~/Téléchargements/Villa moderne sans véhicules.png, son mur d'enceinte blanc (« au corner le mur doit être blanc ») ;
- à la borne (borne_ain_diab2, le coin nord-ouest de l'Opéra) : la même maison que celle à côté de Bab Atlas (clôture et
  maison derrière, tools/azur_quartier/build.py), collée à l'Opéra.
Repères (u le long du mur de la corniche, vers l'ouest ; v vers l'intérieur) ; les tronçons du mur de la corniche que
leurs clôtures remplacent (coupes, lues par tools/corniche_elargie/mur_rouge.py) ; zones (arbres, objets).
    python3 tools/villa_corniche/plan.py"""
import json, os, re
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
TSCN = open(os.path.expanduser('~/mygame/main.tscn')).read()
def node(name):
    m = re.search(r'\[node name="%s"[^\]]*\]\ntransform = Transform3D\(([^)]*)\)' % re.escape(name), TSCN)
    v = [float(x) for x in m.group(1).split(',')]; return np.array([v[9], v[11]])
def frame(K, toward, inland_hint):
    d = np.array(toward, float) - K; d /= np.linalg.norm(d)
    n = np.array([-d[1], d[0]]); n = n if n @ (np.array(inland_hint) - K) > 0 else -n
    return d, n
uvf = lambda K, d, n: (lambda P: np.array([(np.asarray(P) - K) @ d, (np.asarray(P) - K) @ n]))
out = {}
# --- la villa, à l'angle du palmier
palm = np.array([-3684.88, 889.36])                              # (palm_tree_tall3 du 08/11, retiré depuis)
K = np.array([-3677.9, 886.8])                                   # (le coin du mur de l'utilisateur, ligne 18)
d, n = frame(K, [-3704.0, 893.2], palm)
S = np.array([-3655.7, 918.1]); uv = uvf(K, d, n); su, sv = uv(S)
out['villa'] = {'K': K.tolist(), 'd': d.round(5).tolist(), 'n': n.round(5).tolist(), 'side_slope': round(float(su / sv), 4),
                'U': 27.0, 'V': 23.0, 'palmier': palm.round(2).tolist()}
# --- la maison collée à l'Opéra, à la borne
borne = np.array([-3463.07, 853.5])                              # (borne_ain_diab2, à la racine de la scène)
K2 = np.array([-3465.1, 855.3])
d2, n2 = frame(K2, [-3472.6, 852.2], [-3470.0, 866.9])
uv2 = uvf(K2, d2, n2); a = uv2([-3463.2, 856.1]); b = uv2([-3470.0, 866.9])
out['opera'] = {'K': K2.tolist(), 'd': d2.round(5).tolist(), 'n': n2.round(5).tolist(), 'side_u0': round(float(a[0] - a[1] * (b[0] - a[0]) / (b[1] - a[1])), 3),
                'side_slope': round(float((b[0] - a[0]) / (b[1] - a[1])), 4), 'borne': borne.round(2).tolist()}
P = lambda f, u, v: (np.array(f['K']) + np.array(f['d']) * u + np.array(f['n']) * v).round(2).tolist()
V, O = out['villa'], out['opera']
sv_ = lambda v: V['side_slope'] * v
out['coupes'] = [[P(V, sv_(-1.5) - 1.5, -1.5), P(V, V['U'] + .6, -1.5), P(V, V['U'] + .6, V['V'] + .6), P(V, sv_(V['V'] + .6) - 1.5, V['V'] + .6)],
                 [P(O, O['side_u0'] - 1.5, -1.5), P(O, 10.7, -1.5), P(O, 10.7, 1.5), P(O, O['side_u0'] - 1.5, 1.5)]]
zv = [P(V, sv_(-.2), -.2), P(V, V['U'] + .3, -.2), P(V, V['U'] + .3, V['V'] + .3), P(V, sv_(V['V'] + .3), V['V'] + .3)]
zo = [P(O, O['side_u0'], -.3), P(O, 10.6, -.3), P(O, 10.6, 14.0), P(O, O['side_u0'] + O['side_slope'] * 14.0, 14.0)]
out['zones'] = [zv, zo]
# --- la villa collée à KōSakura (2026-11-09, l'utilisateur : « une villa comme celle à côté de Bab Atlas, collée à
# KōSakura (premier palmier) jusqu'au deuxième palmier, au coin de la rue ») : façade sur le fond du trottoir de la
# corniche (x ~ -4186), le nord contre la face sud de KōSakura, le sud sur le mur de la rue latérale (ligne 20)
K3 = np.array([-4184.8, 1127.6])
d3, n3 = frame(K3, [-4184.4, 1180.2], [-4170.0, 1150.0])
uv3 = uvf(K3, d3, n3); a = uv3([-4191.4, 1125.9]); b = uv3([-4178.1, 1128.5])          # (la face sud de KōSakura)
c, e = uv3([-4182.5, 1184.9]), uv3([-4122.5, 1159.0])                                  # (le mur de la rue latérale)
out['kosakura'] = {'K': K3.tolist(), 'd': d3.round(5).tolist(), 'n': n3.round(5).tolist(),
                   'side_u0': round(float(a[0] - a[1] * (b[0] - a[0]) / (b[1] - a[1])), 3), 'side_slope': round(float((b[0] - a[0]) / (b[1] - a[1])), 4),
                   'end_u0': round(float(c[0] - c[1] * (e[0] - c[0]) / (e[1] - c[1])), 3), 'end_slope': round(float((e[0] - c[0]) / (e[1] - c[1])), 4), 'V': 22.0}
Kk = out['kosakura']; endu = lambda v: Kk['end_u0'] + Kk['end_slope'] * v - 0.4
sk = lambda v: Kk['side_u0'] + Kk['side_slope'] * v
out['zones'].append([P(Kk, sk(-.3), -.3), P(Kk, endu(-.3), -.3), P(Kk, endu(22.4), 22.4), P(Kk, sk(22.4), 22.4)])
json.dump(out, open('tools/villa_corniche/plan.json', 'w'), indent=1)
print('kosakura', out['kosakura'])
print(json.dumps({k: out[k] for k in ('villa', 'opera')}))
