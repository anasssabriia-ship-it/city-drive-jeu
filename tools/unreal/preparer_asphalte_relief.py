"""Masque linéaire du bitume : hauteur issue de la normale, fissure et sédiments."""
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/textures/pbr/asphalt_relief_usure.png"
n = 1024
rng = np.random.default_rng(2711)
normal = cv2.imread(str(ROOT / "assets/textures/pbr/asphalt026c_n.jpg"))
normal = cv2.resize(normal, (n,n), interpolation=cv2.INTER_AREA).astype(float)/127.5-1
# Intégration périodique des pentes. La texture source est une normale OpenGL.
kx, ky = np.meshgrid(2*np.pi*np.fft.fftfreq(n),2*np.pi*np.fft.fftfreq(n))
den = kx*kx+ky*ky
den[0,0]=1
dx=-normal[:,:,2]/np.maximum(.35,normal[:,:,0])
dy=normal[:,:,1]/np.maximum(.35,normal[:,:,0])
height=np.fft.ifft2(-1j*(kx*np.fft.fft2(dx)+ky*np.fft.fft2(dy))/den).real
height-=cv2.GaussianBlur(np.tile(height,(3,3)),(0,0),9)[n:2*n,n:2*n]
lo,hi=np.percentile(height,[1,99])
height=np.uint8(255*np.clip((height-lo)/(hi-lo),0,1))
cracks=np.zeros((n,n),np.uint8)
def trace(x,y,angle,count,thickness,branch=False):
    for i in range(count):
        angle+=rng.normal(0,.24)
        length=rng.uniform(5,15)
        nx,ny=x+np.cos(angle)*length,y+np.sin(angle)*length
        if not (45<nx<n-45 and 45<ny<n-45): break
        cv2.line(cracks,(round(x),round(y)),(round(nx),round(ny)),220,thickness,cv2.LINE_AA)
        if branch and i in (9,22):
            trace(nx,ny,angle+rng.choice([-1,1])*.9,12,1)
        x,y=nx,ny
trace(225,380,.2,48,2,True)
trace(670,720,-.78,24,1,True)
dust=cv2.GaussianBlur(cv2.dilate(cracks,np.ones((7,7),np.uint8)),(0,0),8)
cv2.imwrite(str(OUT),cv2.merge([dust,cracks,height]))
