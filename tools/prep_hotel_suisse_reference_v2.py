"""Calibrate the Suisse reference and extract small material/detail patches.

Coordinates are recorded on the reference resized to 2048 pixels wide. The
camera is fitted to architectural landmarks, following solve_mosquee_quartier_camera.
No complete facade photograph is used as a substitute for geometry.
"""
import json
import os
from pathlib import Path
import shutil
import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get('BUILDING_V2_OUTPUT_ROOT', ROOT / 'assets/image_models_20261026/hotel_suisse_v2_3')) / 'hotel_suisse'
SOURCE = ROOT / 'tools/reality/sources/models8/hotel_suisse.jpeg'
W, H = 2048, 1143


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    tex = OUT / 'textures'
    tex.mkdir(exist_ok=True)
    if SOURCE.resolve() != (OUT / 'reference_hotel_suisse.jpeg').resolve():
        shutil.copy2(SOURCE, OUT / 'reference_hotel_suisse.jpeg')
    im = cv2.resize(cv2.imread(str(SOURCE)), (W, H), interpolation=cv2.INTER_AREA)
    # The generated reference is not perfectly projectively consistent. Report
    # residuals instead of asserting an exact camera solution.
    marks = [
        ('roof_left', (0, 0, 24.8), (175, 96)),
        ('roof_right', (46, 0, 24.8), (1592, 259)),
        ('level_left', (0, 0, 8), (161, 700)),
        ('level_right', (46, 0, 8), (1593, 738)),
        ('foot_left', (0, 0, 0), (151, 988)),
        ('side_roof', (0, 8, 24.8), (85, 169)),
        ('side_foot', (0, 8, 0), (60, 981)),
    ]
    xyz = np.array([m[1] for m in marks], float)
    pix = np.array([m[2] for m in marks], float)
    loc = np.array([-21., -102., 2.])
    forward = np.array([25., 0., 2.]) - loc
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0., 0., 1.]); right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    rot = np.stack([right, up, -forward], axis=1)
    def project(p, points):
        r = Rotation.from_rotvec(p[3:6]).as_matrix()
        points = points.copy()
        points[5:, 1] = p[8]
        c = (points - p[:3]) @ r
        return np.stack([W/2 + p[6]*c[:, 0]/-c[:, 2], p[7] - p[6]*c[:, 1]/-c[:, 2]], axis=1)
    p0 = np.r_[loc, Rotation.from_matrix(rot).as_rotvec(), 3700., 920., 12.]
    fit = least_squares(lambda p: (project(p, xyz)-pix).ravel(), p0,
                        bounds=([-250,-350,.5,-np.inf,-np.inf,-np.inf,650,700,2],
                                [50,-8,8,np.inf,np.inf,np.inf,9000,1100,25]),
                        loss='soft_l1', f_scale=12, max_nfev=3000)
    residuals = np.linalg.norm(project(fit.x, xyz)-pix, axis=1)
    camera = dict(width=W, height=H, loc=fit.x[:3].tolist(),
                  rot=Rotation.from_rotvec(fit.x[3:6]).as_matrix().tolist(), f=float(fit.x[6]),
                  principal_y=float(fit.x[7]), side_depth=float(fit.x[8]),
                  rms_pixels=float(np.sqrt(np.mean(residuals**2))),
                  landmarks=[dict(name=n, world=list(x), pixel=list(p), error_pixels=float(e))
                             for (n,x,p), e in zip(marks,residuals)])
    (OUT/'camera_reference.json').write_text(json.dumps(camera,indent=2)+'\n')
    print('CAMERA', camera['loc'], 'f',camera['f'],'rms',camera['rms_pixels'])
    def crop(name, corners, size):
        dst=np.float32([(0,0),(size[0]-1,0),(size[0]-1,size[1]-1),(0,size[1]-1)])
        warp=cv2.getPerspectiveTransform(np.float32(corners),dst)
        img=cv2.warpPerspective(im,warp,size,flags=cv2.INTER_CUBIC)
        cv2.imwrite(str(tex/name),img,[cv2.IMWRITE_JPEG_QUALITY,92])
    crop('enseigne_hotel.jpg',[(1472,642),(1788,653),(1788,734),(1472,720)],(1024,256))
    crop('billboard_hotel.jpg',[(227,811),(364,820),(364,918),(227,912)],(512,384))
    crop('glass_curtain.jpg',[(470,285),(532,291),(531,316),(470,309)],(256,128))
    crop('glass_dark.jpg',[(292,177),(359,183),(359,202),(292,196)],(256,128))
    # Fine plaster grain only; no large pre-baked shadow is painted on walls.
    patch=im[835:890,1080:1130].astype(np.float32)/255
    grain=patch-cv2.GaussianBlur(patch,(0,0),2.5)
    patch=np.clip(np.clip(grain,-.015,.015)*.35 + np.array([.82,.85,.87]),0,1)
    patch=cv2.resize(np.uint8(patch*255),(256,256))
    cv2.imwrite(str(tex/'plaster.jpg'),patch,[cv2.IMWRITE_JPEG_QUALITY,90])


if __name__ == '__main__':
    prepare()
