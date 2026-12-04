"""Empties detailed models (buildings placed by zone, landmarks): removes the
triangles that cannot be seen from outside, rooms, floors, stairs, the inner
parts of a fuel pump, the back of a sign against a wall. Edits the GLBs in place
(keep a copy); rerunning removes nothing more.

Each model (each level of detail lod0..lod3 on its own) is drawn with one color
per triangle from 160 directions, from straight above down to 17 degrees below
the horizon (balcony undersides seen from the street), in orthographic views
fine enough for `--resolution` meters per pixel. A cap closes the model's base;
see-through materials (glass, cut-out leaves and railings) hide nothing, so
what is behind a window stays. Triangles never seen are removed, except small
ones (under 4 x 4 pixels: thin railings, cups).

Needs playwright (pip) and Google Chrome:
    python3 tools/hollow_models.py assets/buildings/stylized_house.glb ... [--resolution 0.02] [--dry-run]
"""
import os, sys, json, threading, functools, argparse
import numpy as np
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_edit import Glb

GAME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_PIXELS = 16   # triangles smaller than this many pixels are always kept


def serve():
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=GAME))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def lod_prefixes(g):
    names = {n.get('name', '') for n in g.json.get('nodes', [])}
    lods = sorted({n[:4] for n in names if n[:3] == 'lod' and n[3:4].isdigit()})
    return lods or ['']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--resolution', type=float, default=0.02)
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()
    from playwright.sync_api import sync_playwright
    os.environ.setdefault('__EGL_VENDOR_LIBRARY_FILENAMES', '/usr/share/glvnd/egl_vendor.d/10_nvidia.json')
    server = serve()
    base = f'http://127.0.0.1:{server.server_address[1]}/'
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                                    args=['--use-angle=gl-egl', '--ignore-gpu-blocklist'])
        page = browser.new_page()
        page.on('pageerror', lambda e: print('page error:', e))
        page.goto(base + 'tools/hollow_models.html')
        page.wait_for_function('window.ready')
        for path in args.files:
            rel = os.path.relpath(os.path.abspath(path), GAME)
            g = Glb(path)
            seen, res = {}, 1.0
            for prefix in lod_prefixes(g):
                r = page.evaluate('([url, o]) => visibility(url, o)',
                                  [base + rel, {'prefix': prefix, 'resolution': args.resolution}])
                res = min(res, r['resolution'])
                for prim in r['primitives']:
                    k = (prim['mi'], prim['pi'])
                    s = np.array(prim['seen'], np.int64)
                    seen[k] = seen[k] + s if k in seen else s
            masks, total, removed = {}, 0, 0
            for mi, pi, tris in g.triangles():
                if (mi, pi) not in seen: continue
                area = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1) / 2
                keep = (seen[(mi, pi)] > 0) | (area < MIN_PIXELS * res * res)
                total += len(keep); removed += int((~keep).sum())
                if not keep.all(): masks[(mi, pi)] = keep
            print(f'{rel}: {removed} / {total} triangles removed ({100 * removed / max(total, 1):.1f} %), '
                  f'{res * 100:.1f} cm per pixel', flush=True)
            if masks and not args.dry_run:
                g.keep_triangles(masks)
                g.save(path)
        browser.close()
    server.shutdown()


if __name__ == '__main__':
    main()
