"""Extract the photographed paving, register it in game metres, bake periodic UVs.

Inputs and manual registration live in the dated backup directory. No AI image
generation: the stars and the large friezes are pixels from the two screenshots.
"""
import json
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
BACK = ROOT / 'render-backups/esplanade_hassan2_20261030'
OUT = ROOT / 'assets/textures/esplanade_hassan2'
OUT.mkdir(parents=True, exist_ok=True)
reg = json.loads((BACK / 'registration.json').read_text())
wide = cv2.imread(str(BACK / 'reference_1.png'))
detail = cv2.imread(str(BACK / 'reference_2.png'))
A = np.vstack([reg['overview_to_world'], [0, 0, 1]])
D = A @ np.array(reg['detail_to_overview'])

# Only paving: exclude the virtual mosque's white base, lawns, roads,
# mediatheque roofs and screenshot attribution/footer. Feather inward only.
floor = np.array([[157,318],[177,267],[348,385],[673,281],
 [653,335],[602,405],[591,439],[568,465],[628,670],
 [575,695],[532,719],[485,746],[457,727],[411,532],
 [330,540],[320,496],[280,490],[258,442],[238,402]], np.int32)
mask = np.zeros(wide.shape[:2], np.uint8)
cv2.fillPoly(mask, [floor], 255)
for centre in [(283,466),(625,369),(667,422)]:
    cv2.circle(mask,centre,14,0,-1) # fountains and their shadows are geometry, not paving
# Suppress any green fringe at the photographed boundary.
b,g,red = cv2.split(wide.astype(np.float32))
mask[(g-red > 4) & (g-b > 9)] = 0
mask = np.clip(cv2.distanceTransform(mask, cv2.DIST_L2, 5) / 9, 0, 1)

N, PERIOD = 2048, 512
# Three's TextureLoader.flipY=true: first JPEG row is high V, U increases right.
# Wrap the coastal tip into the same 512 m period without overlapping the
# southern tip. Only plain repeated paving occupies the two wrapped end tips;
# the unique decorated T is well inside one period and cannot repeat on site.
c, r = np.meshgrid(np.arange(N, dtype=np.float32)+.5, np.arange(N, dtype=np.float32)+.5)
x = c / N * PERIOD
x[x > 300] -= PERIOD
z = (1-r/N) * PERIOD - PERIOD
z[z > -28] -= PERIOD

def remap_world(img, matrix, wx=x, wz=z):
    inv = np.linalg.inv(matrix)
    den = inv[2,0]*wx + inv[2,1]*wz + inv[2,2]
    u = ((inv[0,0]*wx + inv[0,1]*wz + inv[0,2])/den).astype(np.float32)
    v = ((inv[1,0]*wx + inv[1,1]*wz + inv[1,2])/den).astype(np.float32)
    return cv2.remap(img, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

# Clean 16 m square, away from the broad decorated bands and building shadows.
p = D @ [715, 450, 1]; p /= p[2]
tc,tr = np.meshgrid(np.arange(64,dtype=np.float32)+.5, np.arange(64,dtype=np.float32)+.5)
tile = remap_world(detail, D, p[0]+(tc-32)/4, p[1]+(tr-32)/4)
# Mirror the photographed patch once each way; exact periodic edges, no curb.
tile = np.vstack([np.hstack([tile, tile[:, ::-1]]),
                  np.hstack([tile[::-1], tile[::-1, ::-1]])])
cv2.imwrite(str(OUT/'paving_sample.jpg'), tile, [cv2.IMWRITE_JPEG_QUALITY,96])
base = np.tile(tile, (N//128, N//128, 1)).astype(np.float32)
low = remap_world(wide, A).astype(np.float32)
high = remap_world(detail, D).astype(np.float32)
# Smooth substitution at the edge of the close-up, never across photo objects.
detail_valid = np.zeros(detail.shape[:2],np.uint8)
detail_valid[12:-35,12:-12] = 255
detail_valid = np.clip(cv2.distanceTransform(detail_valid,cv2.DIST_L2,5)/30,0,1)
h = remap_world(detail_valid,D)[...,None]
photo = low*(1-h) + high*h
alpha = remap_world(mask,A)[...,None]
atlas = np.clip(base*(1-alpha) + photo*alpha,0,255).astype(np.uint8)
cv2.imwrite(str(OUT/'paving.jpg'),atlas,[cv2.IMWRITE_JPEG_QUALITY,94])

# Low, subtle relief only. Avoid translating broad photo shadows into bumps.
g = cv2.cvtColor(cv2.resize(atlas,(1024,1024)),cv2.COLOR_BGR2GRAY).astype(np.float32)/255
g -= cv2.GaussianBlur(g,(0,0),2)
dx,dy = cv2.Sobel(g,cv2.CV_32F,1,0),cv2.Sobel(g,cv2.CV_32F,0,1)
normal = np.dstack([-dx,dy,np.ones_like(g)])
normal /= np.linalg.norm(normal,axis=2,keepdims=True)
normal = np.uint8(np.clip((normal*.5+.5)*255,0,255))
cv2.imwrite(str(OUT/'paving_n.jpg'),normal[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,94])
orm = np.zeros((256,256,3),np.uint8); orm[:] = [0,224,255] # BGR: metal=0, rough=.88, AO=1
cv2.imwrite(str(OUT/'paving_orm.jpg'),orm,[cv2.IMWRITE_JPEG_QUALITY,94])

polygon = json.loads((BACK/'plaza_polygon.json').read_text())
points = np.array(polygon)
layout = {'texture':'assets/textures/esplanade_hassan2/paving.jpg',
 'size':[PERIOD,PERIOD], 'worldSpace':True, 'layer':1,
 'roughness':.88, 'pbr':{'normal':.22},
 'bounds':[float(points[:,0].min()),float(points[:,0].max()),
           float(points[:,1].min()),float(points[:,1].max())],
 'polygon':polygon}
(OUT/'layout.json').write_text(json.dumps(layout,ensure_ascii=False,indent=2)+'\n')
from detail import build as build_detail
build_detail()
cv2.imwrite(str(BACK/'paving_photo_mask.png'),np.uint8(mask*255))
print(json.dumps({'resolution':N,'period_m':PERIOD,
 'bounds':layout['bounds'],'texture_bytes':sum(p.stat().st_size for p in OUT.glob('*.jpg')),
 'note':'Attribution des captures source : Image © 2026 Airbus. Recalage manuel approximatif.'},ensure_ascii=False,indent=2))
