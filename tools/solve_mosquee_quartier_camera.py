"""Solves the camera of the user's picture of the neighbourhood mosque (2752 x 1536,
tools/reality/sources/models8/mosquee_quartier.jpeg) from the model's reference points
(tools/build_mosquee_quartier.py --refs) and their pixels in the picture, least squares
on the camera's place, its turn and its focal (principal point at the centre).

    python3 tools/solve_mosquee_quartier_camera.py <refs.json> <camera.json>

camera.json: loc, rot (the Blender camera's rotation matrix), f (px), and the residuals.
"""
import sys, json
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

refs = json.load(open(sys.argv[1]))
PIX = {
    'porch_wall_top_l': (245, 555), 'porch_wall_top_r': (1290, 555),
    'col_foot_l': (275, 1240), 'col_foot_r': (1235, 1240),
    'big_arch1_top': (527, 645), 'big_arch2_top': (937, 648),
    'eave_l': (180, 485), 'eave_r': (1355, 500),
    'minaret_top': (1000, 12), 'minaret_shaft_tl': (917, 212),
    'bay1_top_l': (1310, 440), 'bay2_top_l': (1580, 500), 'bay3_top_r': (1995, 540),
    'win1_bot_l': (1395, 1145), 'side_porch_top_l': (2050, 760), 'side_porch_foot_r': (2390, 1145),
    'dome_top': (2380, 530), 'mast_top': (2243, 260), 'wing_top_r': (2548, 610),
    'rail_top_bay1': (1450, 1185),
}
W, H = 2752, 1536
names = [n for n in PIX if n in refs]
X = np.array([refs[n] for n in names]); U = np.array([PIX[n] for n in names], float)


def project(p, X):
    loc, rv, f = p[:3], p[3:6], p[6]
    R = Rotation.from_rotvec(rv).as_matrix()          # camera -> world
    c = (X - loc) @ R                                   # world -> camera (x right, y up, -z forward)
    return np.stack([W / 2 + f * c[:, 0] / -c[:, 2], H / 2 - f * c[:, 1] / -c[:, 2]], 1)


def res(p):
    return (project(p, X) - U).ravel()


# start: in front of the porch's right half, looking at the frontage's middle
loc0 = np.array([14.0, -40.0, 6.0]); tgt = np.array([16.0, 5.0, 7.0])
fwd = (tgt - loc0) / np.linalg.norm(tgt - loc0)
right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
R0 = np.stack([right, up, -fwd], 1)
p0 = np.concatenate([loc0, Rotation.from_matrix(R0).as_rotvec(), [2400.0]])
sol = least_squares(res, p0, loss='soft_l1', f_scale=20.0)
r = res(sol.x).reshape(-1, 2)
err = np.linalg.norm(r, axis=1)
for n, e, d in zip(names, err, r): print(f'{n:20s} {e:7.1f} px  {d.round(0)}')
print('rms', round(float(np.sqrt((err ** 2).mean())), 1), 'loc', sol.x[:3].round(2), 'f', round(sol.x[6]))
R = Rotation.from_rotvec(sol.x[3:6]).as_matrix()
json.dump({'loc': sol.x[:3].tolist(), 'rot': R.tolist(), 'f': float(sol.x[6]),
           'residuals': {n: float(e) for n, e in zip(names, err)}}, open(sys.argv[2], 'w'), indent=1)
