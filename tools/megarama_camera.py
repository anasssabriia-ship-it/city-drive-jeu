"""The camera of the user's picture tools/reality/sources/models8/megarama.jpeg
(2752 x 1536 px), solved from the outer ring's columns (8 columns, 45 deg apart,
on a circle of radius R round the model's origin, their tops HC m up): their
feet, tops and shafts in the picture (least squares on the camera's position,
heading, pitch, roll, focal length, R and the columns' angle). Then
back(): a picture pixel to the model's ground (or any plane).
Model frame (Blender): x along the street, y away from it, z up.

    python3 tools/megarama_camera.py          (prints the solution and the residuals)
"""
import math
import numpy as np
from scipy.optimize import least_squares

W, H = 2752, 1536
HC = 21.0                                   # the outer columns' height (their tops)
# picture columns, left to right: index k (k-th column counter-clockwise from the leftmost seen), points
#   (u, v, z) with z the point's height (None: only u is known, the shaft)
OBS = [
    (0, [(592, 1218, 0.0), (594, 760, None)]),
    (1, [(1155, 1250, 0.0), (1155, 122, HC)]),
    (2, [(1830, 158, HC), (1832, 900, None)]),
    (3, [(2215, 282, HC), (2217, 900, None)]),
]
STEP = math.radians(45)


def rot(yaw, pitch, roll):
    """World -> camera (camera: x right, y down, z forward)."""
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    f = np.array([sy * cp, cy * cp, sp])          # forward (yaw 0: +y)
    r = np.array([cy, -sy, 0.0])
    u = np.cross(r, f)
    r, u = r * cr + u * sr, -r * sr + u * cr
    return np.stack([r, -u, f])


def project(p, prm):
    cx, cy_, cz, yaw, pitch, roll, fpx = prm[:7]
    R = rot(yaw, pitch, roll)
    q = R @ (np.asarray(p, float) - np.array([cx, cy_, cz]))
    return np.array([W / 2 + fpx * q[0] / q[2], H / 2 + fpx * q[1] / q[2]])


def col_xy(k, prm):
    R_, a0 = prm[7], prm[8]
    a = a0 - k * STEP                       # (left to right seen from the street: clockwise)
    return R_ * math.cos(a), R_ * math.sin(a)


def resid(prm):
    out = []
    for k, pts in OBS:
        x, y = col_xy(k, prm)
        for u, v, z in pts:
            if z is None:
                # the shaft: the column's line at the point's row
                a, b = project((x, y, 0), prm), project((x, y, HC), prm)
                t = (v - a[1]) / (b[1] - a[1])
                out.append(a[0] + t * (b[0] - a[0]) - u)
            else:
                pu, pv = project((x, y, z), prm)
                out += [pu - u, pv - v]
    out.append((prm[2] - 1.6) * 20)          # (a person's eye height)
    out.append(prm[5] * 300)                 # (no roll)
    return np.array(out)


x0 = [5.0, -45.0, 1.6, 0.0, 0.25, 0.0, 1500.0, 17.0, math.radians(200)]
sol = least_squares(resid, x0, x_scale=[10, 10, 1, 0.3, 0.1, 0.05, 500, 3, 0.3])
P = sol.x
CAM = P[:3]; YAW, PITCH, ROLL, FPX, R_OUT, A0 = P[3:]


def back(u, v, plane_z=0.0):
    """The picture pixel (u, v) on the horizontal plane z = plane_z."""
    Rm = rot(YAW, PITCH, ROLL)
    d = Rm.T @ np.array([(u - W / 2) / FPX, (v - H / 2) / FPX, 1.0])
    t = (plane_z - CAM[2]) / d[2]
    return CAM + d * t


def blender_camera(cam):
    """Sets a Blender camera object to this camera (render W x H)."""
    from mathutils import Matrix, Vector
    Rm = rot(YAW, PITCH, ROLL)
    r, d, f = Rm[0], Rm[1], Rm[2]
    M = Matrix((Vector(r), Vector(-d), Vector(-f))).transposed().to_4x4()
    M.translation = Vector(CAM.tolist())
    cam.matrix_world = M
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0
    cam.data.lens = FPX * 36.0 / W


if __name__ == '__main__':
    print('camera', np.round(CAM, 2), 'yaw %.1f pitch %.1f roll %.2f deg  f %.0f px (%.1f mm)' % (
        math.degrees(YAW), math.degrees(PITCH), math.degrees(ROLL), FPX, FPX * 36 / W),
        'R %.2f  a0 %.1f' % (R_OUT, math.degrees(A0)))
    print('residuals px', np.round(sol.fun[:-2], 1))
    for k in range(-2, 8):
        x, y = col_xy(k, P)
        print('column', k, 'at %.1f %.1f' % (x, y), 'foot', np.round(project((x, y, 0), P)), 'top', np.round(project((x, y, HC), P)))
    for name, (u, v) in (('door foot L', (500, 1215)), ('door foot R', (1270, 1205)), ('curb L', (0, 1180)), ('curb M', (700, 1310)),
                         ('curb R', (1400, 1395)), ('park L', (2115, 1293)), ('park R', (2360, 1296)), ('bollard', (880, 1330)),
                         ('left col foot', (592, 1218)), ('lamp foot (terrace)', (2510, 1075))):
        print(name, np.round(back(u, v), 1))
