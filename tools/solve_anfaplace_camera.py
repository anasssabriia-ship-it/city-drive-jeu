import numpy as np, json
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
W, H = 2752, 1536
P = np.array([[4.4, 8.4, 9.8], [21.0, 0.9, 9.8], [21.0, 0.9, 2.74], [7.6, -0.5, 2.74], [0, 0, 0], [0, 8.1, 3.2], [16.2, 0.9, 5.8]])
UV = np.array([[1514, 523], [2683, 344], [2683, 1018], [1582, 1087], [1046, 1183], [1046, 853], [2270, 619]], float)
def proj(x):
    C, eul, f = x[:3], x[3:6], x[6]
    R = Rot.from_euler('xyz', eul).as_matrix()
    pc = (P - C) @ R            # (R^T (P - C))
    u = W / 2 + f * pc[:, 0] / -pc[:, 2]; v = H / 2 - f * pc[:, 1] / -pc[:, 2]
    return np.stack([u, v], 1)
def res(x): return np.concatenate([(proj(x) - UV).ravel(), [(x[2] - 2.0) * 60, (x[6] - 1500) * 2.0]])   # (eye height ~2 m, a wide lens)
best = None
for cx in (-6, 0, 6):
    for cy in (-20, -14, -9):
        x0 = np.array([cx, cy, 2.0, np.radians(85), 0, np.radians(-15), 1400])
        r = least_squares(res, x0, x_scale=[5, 5, 1, 0.3, 0.3, 0.3, 500])
        if best is None or r.cost < best.cost: best = r
x = best.x
print('rms px', np.sqrt(np.mean(best.fun[:-2] ** 2)).round(1), 'C', x[:3].round(2), 'eul deg', np.degrees(x[3:6]).round(1), 'f', x[6].round(0))
print(np.round(proj(x)))
json.dump({'loc': x[:3].tolist(), 'euler': x[3:6].tolist(), 'lens': float(x[6] * 36 / W)}, open('anfaplace_cam.json', 'w'))
