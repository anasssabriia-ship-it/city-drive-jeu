"""Empties the buildings of the city tiles: removes the faces of the building
meshes nobody can see, those lying inside another building (walls back to back
between neighbors, a lower block's wall inside a taller one, parts of
overlapping footprints). Edits the tiles' GLBs in place; rerunning it on
hollowed tiles removes nothing more.

A face is hidden when, a little in front of it, at points every 50 cm over
its surface, one is still under a roof (a height map of the up-facing building faces, 20 cm
cells) and no face looking down (an overhang) is above: then that point is
inside a building. Only the building meshes (name with 'buildings') are
changed; collisions and roof equipment follow at load time. The vertices are
kept (their numbers pick each building's look, see src/retexture.js).

    python3 tools/hollow_tiles.py assets/casablanca_tiles [tile_i_j.glb ...]
"""
import os, sys, glob
import numpy as np
import cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_edit import Glb

RES = 0.2       # m per height map cell
OUT = 0.35      # m in front of the face for the inside test
MARGIN = 0.05   # m: the roof must be this much above the point
STEP = 0.5      # m between the points tested on a face
MAX_STEPS = 120 # (a 60 m face edge)


def hidden_faces(T):
    """T: (n, 3, 3) triangles, glTF axes (y up). Bool per triangle."""
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    length = np.linalg.norm(n, axis=1)
    nn = n / (length[:, None] + 1e-12)
    x0, z0 = T[:, :, 0].min() - 2, T[:, :, 2].min() - 2
    W = int((T[:, :, 0].max() - x0 + 2) / RES) + 1
    H = int((T[:, :, 2].max() - z0 + 2) / RES) + 1
    roof = np.full((H, W), -1e9, np.float32)
    over = np.zeros((H, W), np.uint8)
    cell = lambda t: np.round((t[:, [0, 2]] - [x0, z0]) / RES).astype(np.int32)
    up = np.where(nn[:, 1] > 0.3)[0]
    for i in up[np.argsort(T[up, :, 1].min(1))]:          # highest roof last
        cv2.fillConvexPoly(roof, cell(T[i]), float(T[i, :, 1].min()))
    for i in np.where(nn[:, 1] < -0.3)[0]:
        cv2.fillConvexPoly(over, cell(T[i]), 1)
    # roofs shrunk by a cell (a wall's own roof edge is not "above" it),
    # overhangs grown by one (kept if one is near)
    roof = cv2.erode(roof, np.ones((3, 3), np.uint8))
    over = cv2.dilate(over, np.ones((3, 3), np.uint8))
    hidden = length > 0
    # Points all over each face, corners and edges included (a wall rising
    # a little above its neighbor's roof shows only along its top edge)
    edge = np.linalg.norm(T - np.roll(T, 1, axis=1), axis=2).max(1)
    steps = np.clip(np.ceil(edge / STEP), 1, MAX_STEPS).astype(int)
    for k in np.unique(steps):
        sel = np.where((steps == k) & hidden)[0]
        a, b = np.mgrid[0:k + 1, 0:k + 1]
        keep = a + b <= k
        w = np.stack([a[keep], b[keep], k - a[keep] - b[keep]], 1) / k
        w = w * 0.98 + 0.02 / 3        # just inside the face
        for c in range(0, len(sel), 4096):
            s = sel[c:c + 4096]
            p = np.einsum('pk,nkd->npd', w, T[s]) + nn[s, None, :] * OUT
            ix = np.clip(((p[..., 0] - x0) / RES).astype(int), 0, W - 1)
            iz = np.clip(((p[..., 2] - z0) / RES).astype(int), 0, H - 1)
            inside = (roof[iz, ix] > p[..., 1] + MARGIN) & (over[iz, ix] == 0)
            hidden[s] = inside.all(1)
    return hidden


def hollow(path):
    g = Glb(path)
    parts = list(g.triangles(lambda name: 'buildings' in name))
    if not parts: return 0, 0
    T = np.concatenate([t for _, _, t in parts])
    hidden = hidden_faces(T)
    masks, k = {}, 0
    for mi, pi, t in parts:
        h = hidden[k:k + len(t)]; k += len(t)
        if h.any(): masks[(mi, pi)] = ~h
    if masks:
        g.keep_triangles(masks, compact=False)   # buildings keep their looks
        g.save(path)
    return len(T), int(hidden.sum())


if __name__ == '__main__':
    d = sys.argv[1]
    files = [os.path.join(d, f) for f in sys.argv[2:]] or sorted(glob.glob(os.path.join(d, 'tile_*.glb')))
    total = removed = 0
    for f in files:
        t, r = hollow(f)
        total += t; removed += r
        if r: print(f'{os.path.basename(f)}: {r} / {t} building faces removed')
    print(f'{removed} / {total} building faces removed ({100 * removed / max(total, 1):.1f} %)')
