"""Corniche road from the Megarama roundabout past the Opera, along the Ain Diab
corniche, around the corner to the Val d'Anfa roundabout (hotel), from
assets/roads.json (dm coordinates; major edges preferred), through waypoints.
Writes tools/corniche_elargie/route.json: the edges' middle line + their widths.
    python3 tools/corniche_elargie/route.py
"""
import json, heapq, math, sys
WAYPOINTS = [(-3300, 950), (-3470, 865), (-3760, 880), (-4064, 945), (-4180, 975), (-4205, 1030), (-4089, 1415)]
R = json.load(open('assets/roads.json'))
nodes = [(x / 10, z / 10) for x, z in R['nodes']]
E = []
for i, e in enumerate(R['edges']):
    a, b, w, major, ow, *flat = e
    pts = [(flat[k] / 10, flat[k + 1] / 10) for k in range(0, len(flat), 2)]
    E.append(dict(a=a, b=b, w=w / 10, major=major, oneway=ow, pts=pts, L=sum(math.dist(pts[k], pts[k + 1]) for k in range(len(pts) - 1)), id=i))
adj = {}
for e in E:
    adj.setdefault(e['a'], []).append(e); adj.setdefault(e['b'], []).append(e)
def near(p):
    return min((i for i in adj if any(e['major'] and e['w'] >= 7 for e in adj[i])), key=lambda i: math.dist(nodes[i], p))
def path(s, t):
    dist = {s: 0}; prev = {}; q = [(0, s)]
    while q:
        d, u = heapq.heappop(q)
        if u == t: break
        if d > dist.get(u, 1e18): continue
        for e in adj[u]:
            v = e['b'] if e['a'] == u else e['a']
            nd = d + e['L'] * (1 if e['major'] and e['w'] >= 7 else 4)
            if nd < dist.get(v, 1e18): dist[v] = nd; prev[v] = (u, e); heapq.heappush(q, (nd, v))
    out = []; v = t
    while v != s:
        u, e = prev[v]; pts = e['pts'] if e['a'] == u else e['pts'][::-1]
        out.append((e, pts)); v = u
    return out[::-1]
legs = []
ids = [near(p) for p in WAYPOINTS]
for s, t in zip(ids, ids[1:]): legs += path(s, t)
line, widths = [], []
for e, pts in legs:
    for p in pts:
        if not line or math.dist(line[-1], p) > 0.3: line.append(p); widths.append(e['w'])
    print(e['id'], 'w', e['w'], 'major', e['major'], 'oneway', e['oneway'], 'len', round(e['L']), [round(c) for c in pts[0]], '->', [round(c) for c in pts[-1]])
json.dump({'_doc': __doc__, 'edges': [e['id'] for e, _ in legs], 'line': [[round(x, 2), round(z, 2)] for x, z in line], 'width': widths}, open('tools/corniche_elargie/route.json', 'w'))
print('points', len(line), 'length', round(sum(math.dist(line[k], line[k + 1]) for k in range(len(line) - 1))))
