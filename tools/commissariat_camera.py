"""The camera of the user's picture tools/reality/sources/models6/commissariat.png
(1672 x 941), solved from its two vanishing points (the two facades' roof and
base lines): focal 3654 px, principal point the picture's middle. The model's
frame: x along the long facade (its left end at 0, the corner at LONG), y back
into the building, z up; the corner's foot at (LONG, 0, 0), H tall there.
project(p) -> picture (u, v); back(u, v, plane) -> 3D point on a plane."""
import numpy as np

W, Hpx = 1672, 941
C = np.array([836.0, 470.0])
F = 3654.0
LONG, SIDE, H = 27.5, 8.3, 4.6

_vp1, _vp2 = np.array([-2076.0, 622.0]), np.array([5429.0, 603.0])
d1 = np.array([*(_vp1 - C), F]); d1 /= np.linalg.norm(d1)       # (camera coords: x right, y down, z ahead)
d2 = np.array([*(_vp2 - C), F]); d2 /= np.linalg.norm(d2)
up = np.cross(d2, d1); up /= np.linalg.norm(up)
if up[1] > 0: up = -up
d2 = np.cross(up, d1) * -1 if np.cross(up, d1) @ d2 < 0 else np.cross(up, d1)   # (exactly square)
d2 /= np.linalg.norm(d2)
ray = lambda u, v: np.array([u - C[0], v - C[1], F])
# the corner: its foot on (1075, 655), its top H above on (1075, 298)
_rg, _rt = ray(1075, 655), ray(1075, 298)
_t, _s = np.linalg.lstsq(np.stack([_rg, -_rt], 1), -H * up, rcond=None)[0]
P = _t * _rg
# local axes in camera coords: x = -d1 (toward the corner), y = d2 (into the building beyond the
# corner: the short facade runs along it), z = up
R = np.stack([-d1, d2, up], 1)          # columns: local axes in camera coords
CORNER = np.array([LONG, 0.0, 0.0])
CAM = CORNER - R.T @ P                   # camera position in the local frame
LENS_MM = 36.0 * F / W                   # (36 mm sensor, horizontal fit)


def project(p):
    q = R @ (np.asarray(p, float) - CAM)
    return C + q[:2] / q[2] * F


def back(u, v, normal, d):
    """The local point seen at (u, v) on the plane normal . p = d."""
    r = R.T @ ray(u, v)
    n = np.asarray(normal, float)
    k = (d - n @ CAM) / (n @ r)
    return CAM + k * r


def blender_camera_axes():
    """Blender camera X, Y, Z axes (local frame): its -Z looks ahead, +Y up."""
    return R.T @ np.array([1, 0, 0.0]), R.T @ np.array([0, -1, 0.0]), R.T @ np.array([0, 0, -1.0])
