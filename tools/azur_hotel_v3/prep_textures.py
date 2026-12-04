"""Rectify the visible signs and upper glass band from the supplied image."""
from pathlib import Path
import cv2,numpy as np
root=Path(__file__).resolve().parents[2];out=root/'assets/image_models_20261026/azur_hotel_v3/refined_textures';out.mkdir(parents=True,exist_ok=True)
im=cv2.imread(str(root/'assets/image_models_20261026/azur_hotel_v3/reference.png'));k=im.shape[1]/1600
items={
 'hotel':([(510,626),(1384,738),(1384,807),(510,719)],(1400,210)),
 'smoke':([(405,859),(791,874),(791,991),(405,995)],(950,300)),
 'exchange':([(1063,938),(1288,949),(1288,1009),(1063,995)],(800,200)),
 'mobile':([(1294,942),(1468,946),(1468,1004),(1294,1004)],(700,220)),
 'upper_glass':([(385,379),(1482,600),(1482,739),(385,587)],(1500,300)),
}
for name,(q,size) in items.items():
 corners=np.float32(q)*k;dst=np.float32([(0,0),(size[0]-1,0),(size[0]-1,size[1]-1),(0,size[1]-1)])
 img=cv2.warpPerspective(im,cv2.getPerspectiveTransform(corners,dst),size,flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
 cv2.imwrite(str(out/(name+'.jpg')),img,[cv2.IMWRITE_JPEG_QUALITY,93])
