# Statistiques par îlot (composante connexe) dans la zone de la terrasse.
import numpy as np, json
d = np.load(r'C:\dev\game\tools\terrasse_aria\cafe_m.npz')
v, t, comp = d['v'], d['t'], d['comp']
tc = comp[t[:, 0]]
n = comp.max()+1
mn = np.full((n, 3), 1e9); mx = np.full((n, 3), -1e9)
np.minimum.at(mn, comp, v); np.maximum.at(mx, comp, v)
cnt = np.bincount(tc, minlength=n)
# aire horizontale vers le haut par îlot à chaque hauteur
tv = v[t]; nrm = np.cross(tv[:, 1]-tv[:, 0], tv[:, 2]-tv[:, 0]); ar = np.linalg.norm(nrm, axis=1)/2
nz = nrm[:, 2]/np.maximum(2*ar, 1e-12)
ctr = tv.mean(1)
res = []
for c in range(n):
    if cnt[c] < 8: continue
    if mx[c, 2] > 2.6 or mn[c, 2] < -0.1 or mn[c, 1] > 2 or mx[c, 1] < -16: continue
    if abs(mn[c, 0]) > 16: continue
    res.append(dict(id=c, nf=int(cnt[c]), mn=[round(x, 2) for x in mn[c]], mx=[round(x, 2) for x in mx[c]]))
json.dump(res, open(r'C:\dev\game\tools\terrasse_aria\iles_stats.json', 'w'))
print(len(res))
import collections
for r in res:
    ext = [r['mx'][k]-r['mn'][k] for k in range(3)]
    if r['nf'] >= 30: print(r['id'], r['nf'], 'c=(%.2f,%.2f)' % ((r['mn'][0]+r['mx'][0])/2, (r['mn'][1]+r['mx'][1])/2), 'ext=%.2f,%.2f' % (ext[0], ext[1]), 'h=%.2f..%.2f' % (r['mn'][2], r['mx'][2]))
