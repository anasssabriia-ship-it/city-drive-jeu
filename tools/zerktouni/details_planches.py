"""Rectification projective des vues rapprochées pour les retours et le socle commercial."""
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2] / "assets/immeubles_planches"
# Coins de la même face sur la perspective principale, sens horaire depuis le haut gauche.
VUES = {
    "balcons_saumon": {
        "gauche": ([(232,246),(449,28),(449,550),(232,539)], (544,724)),
        "socle": ([(479,448),(1201,470),(1201,546),(479,553)], (1536,158)),
    },
    "bandeaux_calcaire": {
        "gauche": ([(151,146),(323,59),(315,704),(63,694)], (615,1074)),
        "socle": ([(323,522),(968,510),(989,707),(321,702)], (1152,232)),
    },
}

from releve_clim_planches import CLIM

def prepare(key):
    source=cv2.imread(str(ROOT/"planches"/(key+".png")))
    for name,(points,(width,height)) in VUES[key].items():
        dest=[(0,0),(width-1,0),(width-1,height-1),(0,height-1)]
        matrix=cv2.getPerspectiveTransform(np.float32(points),np.float32(dest))
        img=cv2.warpPerspective(source,matrix,(width,height),flags=cv2.INTER_CUBIC)
        path=ROOT/"textures"/key/(name+".jpg")
        if not cv2.imwrite(str(path),img,[cv2.IMWRITE_JPEG_QUALITY,95]):
            raise OSError(path)

    # La géométrie remplace l'appareil photographié. Restaurer le fond autour du boîtier
    # évite que son image reste visible à côté de lui dans les vues obliques.
    directory=ROOT/"textures"/key
    facade=cv2.imread(str(directory/"avant.jpg"))
    (sw,sh),points=CLIM[key]
    height,width=facade.shape[:2]
    mask=np.zeros((height,width),np.uint8)
    rx,ry=(3,3) if key=="balcons_saumon" else (12,11)
    for x,y in points:
        cv2.rectangle(mask,(round((x-rx)*width/sw),round((y-ry)*height/sh)),
                      (round((x+rx)*width/sw),round((y+ry)*height/sh)),255,-1)
    facade=cv2.inpaint(facade,mask,4,cv2.INPAINT_TELEA)
    if not cv2.imwrite(str(directory/"parement.jpg"),facade,[cv2.IMWRITE_JPEG_QUALITY,96]):
        raise OSError(directory/"parement.jpg")

if __name__=="__main__":
    for key in VUES: prepare(key)


