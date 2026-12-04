"""Closed architectural profiles and reference-plane placement for V2.

Like the Megarama/mosquee builders, all solid profiles have consistent outward
normals. Photo coordinates locate actual openings, not a facade billboard.
"""
import json
import math
import bmesh
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon


class ReferenceProfiles:
    def __init__(self, building, camera_path):
        self.b = building
        self.camera = json.loads(camera_path.read_text())
        self.loc = Vector(self.camera['loc'])
        self.rot = Matrix(self.camera['rot'])

    def point(self, pixel, value=0, axis=1):
        c = self.camera
        ray = self.rot @ Vector(((pixel[0]-c['width']/2)/c['f'],
                                 (c.get('principal_y',c['height']/2)-pixel[1])/c['f'], -1))
        t = (value-self.loc[axis])/ray[axis]
        if t <= 0:
            raise ValueError(('Reference point behind camera', pixel, axis, value))
        return self.loc + ray*t

    @staticmethod
    def bilinear(quad, uv):
        u,v=uv
        return tuple((1-v)*((1-u)*quad[0][i]+u*quad[1][i]) +
                     v*((1-u)*quad[3][i]+u*quad[2][i]) for i in range(2))

    def solid(self, name, points, depth, mat, group, axis=1):
        pts=[Vector(p) for p in points]
        offset=Vector((0,0,0));offset[axis]=depth
        n=len(pts)
        verts=pts+[p+offset for p in pts]
        # Explicit tessellation avoids ambiguous concave n-gons in GLB readers.
        tris=tessellate_polygon([pts])
        index=lambda v:v if isinstance(v,int) else min(range(n),key=lambda j:(pts[j]-v).length_squared)
        faces=[]
        for tri in tris:
            ids=tuple(index(v) for v in tri)
            faces.extend((ids,tuple(i+n for i in reversed(ids))))
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        return self.mesh(name,verts,faces,mat,group)

    def mesh(self,name,verts,faces,mat,group):
        ob=self.b.mesh(name,verts,faces,mat,group)
        bm=bmesh.new();bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(ob.data);bm.free();ob.data.update()
        uv=ob.data.uv_layers.new(name='UVMap')
        for face in ob.data.polygons:
            for li in face.loop_indices:
                co=ob.data.vertices[ob.data.loops[li].vertex_index].co
                uv.data[li].uv=(co.x/3,co.z/3) if abs(face.normal.y)>.5 else (co.y/3,co.z/3)
        return ob

    def panel(self,name,pixels,y,depth,mat,group='Murs'):
        return self.solid(name,[self.point(p,y) for p in pixels],depth,mat,group)

    def surface(self,name,pixels,y,mat,group):
        return self.b.mesh(name,[self.point(p,y) for p in pixels],[(0,3,2,1)],mat,group,
                           uv=[(0,1),(1,1),(1,0),(0,0)])

    @staticmethod
    def rounded(x0,y0,x1,y1,rx=.06,ry=.1,corners=(1,1,1,1),steps=6):
        points=[]
        for (cx,cy,start),rounded in zip([(x0+rx,y0+ry,math.pi),(x1-rx,y0+ry,1.5*math.pi),
                                          (x1-rx,y1-ry,0),(x0+rx,y1-ry,math.pi/2)],corners):
            if rounded:
                points += [(cx+rx*math.cos(start+math.pi/2*j/steps),
                            cy+ry*math.sin(start+math.pi/2*j/steps)) for j in range(steps+1)]
            else:
                points += [(x0 if cx<(x0+x1)/2 else x1,y0 if cy<(y0+y1)/2 else y1)]
        return points

    def ring(self,name,quad,hole,y,depth,mat,group='Murs'):
        # Match inner samples to the outer rectangle along rays from the hole's
        # centre, giving a watertight ring with a real, empty tunnel.
        cx=sum(p[0] for p in hole)/len(hole);cy=sum(p[1] for p in hole)/len(hole)
        original=list(hole);hole=list(hole)
        cross=lambda a,b:a[0]*b[1]-a[1]*b[0]
        for corner in [(0,0),(1,0),(1,1),(0,1)]:
            d=(corner[0]-cx,corner[1]-cy)
            for a,b in zip(original,original[1:]+original[:1]):
                e=(b[0]-a[0],b[1]-a[1]);q=(a[0]-cx,a[1]-cy);den=cross(d,e)
                if abs(den)<1e-12:continue
                t=cross(q,e)/den;s=cross(q,d)/den
                if t>0 and -.000001<=s<=1.000001:
                    hole.append((cx+t*d[0],cy+t*d[1]));break
        hole=sorted(set((round(u,10),round(v,10)) for u,v in hole),key=lambda p:math.atan2(p[1]-cy,p[0]-cx))
        outer=[]
        for u,v in hole:
            dx,dy=u-cx,v-cy
            tx=((1-cx) if dx>0 else -cx)/dx if abs(dx)>1e-9 else 1e20
            ty=((1-cy) if dy>0 else -cy)/dy if abs(dy)>1e-9 else 1e20
            t=min(tx,ty)
            outer.append((cx+t*dx,cy+t*dy))
        front=[self.point(self.bilinear(quad,uv),y) for uv in outer+hole]
        n=len(hole);verts=front+[p+Vector((0,depth,0)) for p in front]
        faces=[]
        for i in range(n):
            j=(i+1)%n
            faces += [(i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),
                      (i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)]
        return self.mesh(name,verts,faces,mat,group)
