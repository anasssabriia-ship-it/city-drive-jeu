"""The camera of the user's picture tools/reality/sources/models6/villa_haris.jpeg
(2400 x 1792), solved from points seen on it, and the angle of its left face
(the picture's corner is not square): writes tools/villa_haris_cam.json, read
by tools/build_villa_haris.py.

Model: x along the main front (from its left corner, to the right), y back
from it, z up; the left face goes from the corner along A = (-cos a, sin a, 0)
... (a: its angle from the front's line, solved).

    python3 tools/solve_villa_haris_camera.py
"""
import json
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot

W, H = 2400, 1792
HT, LB = 8.6, 15.2


def model(a):
    A = np.array([-np.cos(a), np.sin(a), 0.0])     # (the left face, from the corner)
    P = [[0, 0, HT], [LB, 0, HT], [LB, 0, 0], [5.4, 0, 6.1], [10.0, 0, 6.1],
         list(A * 4.8 + [0, 0, HT]), list(A * 2.4 + [0, 0, 7.3])]
    return np.array(P, float)


UV = np.array([[1000, 590], [2030, 855], [2030, 1500], [1465, 895], [1760, 960], [450, 575], [720, 750]], float)


def proj(x, P):
    C, eul, f = x[:3], x[3:6], x[6]
    R = Rot.from_euler('xyz', eul).as_matrix()
    pc = (P - C) @ R
    return np.stack([W / 2 + f * pc[:, 0] / -pc[:, 2], H / 2 - f * pc[:, 1] / -pc[:, 2]], 1)


def res(x):
    return np.concatenate([(proj(x, model(x[7])) - UV).ravel(), [(x[2] - 1.6) * 30]])


best = None
for cx in (-14, -8, -3):
    for cy in (-22, -14, -8):
        for a in (0.3, 0.8, 1.3):
            x0 = np.array([cx, cy, 1.6, np.radians(88), 0, np.radians(-40), 2000, a])
            r = least_squares(res, x0, x_scale=[5, 5, 1, 0.3, 0.3, 0.3, 500, 0.3],
                              bounds=([-60, -60, 0.3, -4, -4, -4, 500, 0.0], [20, 5, 6, 4, 4, 4, 8000, 1.57]))
            if best is None or r.cost < best.cost: best = r
x = best.x
P = model(x[7])
print('rms px', np.sqrt(np.mean(best.fun[:-1] ** 2)).round(1), 'C', x[:3].round(2), 'f px', x[6].round(0), 'left face angle deg', np.degrees(x[7]).round(1))
print(np.round(proj(x, P)))
R = Rot.from_euler('xyz', x[3:6]).as_matrix()
json.dump({'C': x[:3].tolist(), 'R': R.tolist(), 'f_mm': float(x[6] * 36 / W), 'a': float(x[7]), 'HT': HT, 'LB': LB},
          open('tools/villa_haris_cam.json', 'w'))
