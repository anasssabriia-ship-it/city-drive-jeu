"""Reference-space measurements for V2 builders. No Blender dependency.

Annotations use a fixed working-image resolution, a pixel origin at ground level
and an estimated metres-per-pixel. Measurements describe the visible elevation;
they are not a survey and do not establish the unseen building depth.
"""
import json
from pathlib import Path
class FacadeReference:
    def __init__(self, path):
        self.data=json.loads(Path(path).read_text())
        self.scale=float(self.data['metres_per_pixel'])
        self.ox,self.oy=self.data['origin_pixel']
        if self.scale<=0:raise ValueError('metres_per_pixel must be positive')
        ids=set()
        for item in self.data['openings']:
            if item['id'] in ids:raise ValueError('Duplicate opening id')
            ids.add(item['id'])
            a,b,c,d=item['rect']
            if not (0<=a<c<=2048 and 0<=b<d<=1143):raise ValueError(item)
            if not 0<=item.get('shutter',0)<=1:raise ValueError(item)
    def x(self,pixel):return (pixel-self.ox)*self.scale
    def z(self,pixel):return (self.oy-pixel)*self.scale
    def rect(self,rect):
        left,top,right,bottom=rect
        return self.x(left),self.x(right),self.z(bottom),self.z(top)
