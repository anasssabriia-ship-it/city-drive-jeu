"""Analyse partie par partie d'un ou plusieurs trajets de drive_route.mjs (frames.json).
    python3 tools/diagnostics/analyse_trajet.py render-backups/trajet_valanfa_20261102/rtB [autre_dossier ...]
Pour chaque image : intervalle = écart entre deux images ; « jeu » = somme des sections mesurées (game.profile) ;
« hors jeu » = intervalle - jeu (attente carte graphique / compositeur, ramasse-miettes, chargements hors boucle).
Une image lente est attribuée à la plus grosse part : une section du jeu, ou « hors jeu »."""
import json, sys, statistics as st, collections, pathlib

SECTIONS = ['tiles', 'player+car', 'crowd', 'trams', 'traffic', 'daynight', 'gameplay', 'minimap', 'render']

def analyse(d):
    d = pathlib.Path(d)
    F = json.loads((d / 'frames.json').read_text())
    comp = json.loads((d / 'compiles.json').read_text()) if (d / 'compiles.json').exists() else []
    rep = json.loads((d / 'report.json').read_text())
    s = rep.get('summary', {})
    print(f"\n=== {d.name} : {s.get('frames')} images, {s.get('seconds', 0):.0f} s, médiane {s.get('medianMs')} ms, p95 {s.get('p95Ms')}, "
          f"p99 {s.get('p99Ms')}, pire {s.get('worstMs')} ; >50 ms {s.get('over50ms')}, >100 ms {s.get('over100ms')}, >500 ms {s.get('over500ms')}")
    rows = []
    for a, b in zip(F, F[1:]):
        iv = b['t'] - a['t']
        game = b.get('total', 0)
        rows.append((iv, game, b))
    # moyenne par section (toutes les images)
    mean = {k: st.mean(r[2].get(k, 0) for r in rows) for k in SECTIONS}
    mean['hors_jeu'] = st.mean(max(0, r[0] - r[1]) for r in rows)
    print('moyenne par image (ms) :', ', '.join(f'{k} {v:.2f}' for k, v in sorted(mean.items(), key=lambda x: -x[1])))
    # images lentes
    for seuil in (50, 100):
        slow = [r for r in rows if r[0] > seuil]
        cause = collections.Counter(); tot = collections.Counter()
        for iv, game, f in slow:
            parts = {k: f.get(k, 0) for k in SECTIONS}; parts['hors_jeu'] = max(0, iv - game)
            top = max(parts, key=parts.get); cause[top] += 1; tot[top] += iv
        print(f'images > {seuil} ms : {len(slow)} ; cause principale :', ', '.join(f'{k} {n} ({tot[k] / 1000:.1f} s)' for k, n in cause.most_common()))
    # contexte des images > 100 ms : nouveaux programmes / textures / géométries entre l'image précédente et celle-ci
    slow = [(i, r) for i, r in enumerate(rows) if r[0] > 100]
    ctx = collections.Counter()
    for i, (iv, game, f) in slow:
        prev = rows[i - 1][2] if i > 0 else f
        if f.get('prog', 0) > prev.get('prog', 0): ctx['nouveau shader'] += 1
        if f.get('tex', 0) > prev.get('tex', 0): ctx['nouvelles textures'] += 1
        if f.get('geo', 0) > prev.get('geo', 0): ctx['nouvelles géométries'] += 1
        if f.get('tex', 0) < prev.get('tex', 0) or f.get('geo', 0) < prev.get('geo', 0): ctx['libération'] += 1
    print('images > 100 ms, ce qui a changé :', dict(ctx))
    # lieux des images > 100 ms (cases de 200 m)
    loc = collections.Counter((round(r[2]['x'] / 200) * 200, round(r[2]['z'] / 200) * 200) for _, r in slow)
    print('lieux (x, z) des images > 100 ms :', loc.most_common(10))
    # pires images
    worst = sorted(rows, key=lambda r: -r[0])[:12]
    print('12 pires images :')
    for iv, game, f in worst:
        parts = {k: f.get(k, 0) for k in SECTIONS if f.get(k, 0) > 2}
        print(f"  {iv:6.0f} ms  jeu {game:5.0f}  hors_jeu {iv - game:5.0f}  à ({f['x']:.0f},{f['z']:.0f}) v {f.get('v', 0):.0f}  appels {f.get('calls')}  "
              f"prog {f.get('prog')} tex {f.get('tex')} geo {f.get('geo')}  {parts}")
    # charge de dessin
    print('appels de dessin : médiane', st.median(r[2].get('calls', 0) for r in rows), 'max', max(r[2].get('calls', 0) for r in rows),
          '; triangles médiane %.1f M' % (st.median(r[2].get('tris', 0) for r in rows) / 1e6))
    if comp: print('compilations de shaders pendant le trajet :', len(comp))
    return rows

for d in sys.argv[1:]: analyse(d)
