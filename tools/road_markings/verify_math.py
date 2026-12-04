"""Regression controls for dash lengths, square caps and smoothed bends."""
import math
import numpy as np
from shapely.geometry import LineString, Point
from build import dashed, smooth, paint_triangles

line=LineString([(0,0),(32,0)])
marks=dashed(line)
assert len(marks)==4
for i,p in enumerate(marks):
    np.testing.assert_allclose(p.bounds,[8*i,-.07,8*i+3,.07],atol=1e-8)
    assert abs(p.area-.42)<1e-8
# Negative or shifted phases do not reset at a chunk boundary.
for shift in [-11.4,2.5,10.1]:
    for p in dashed(LineString([(0,0),(20,0)]),phase=shift):
        assert p.area<=.42+1e-8
        assert (p.centroid.x+shift)%8<=3+1e-8
q=np.array([[x,.2*(-1)**i] for i,x in enumerate(np.arange(0,80,.5))])
sm=smooth(LineString(q))
assert sm.length<LineString(q).length
np.testing.assert_allclose(sm.coords[0],q[0]);np.testing.assert_allclose(sm.coords[-1],q[-1])
circle=LineString([(25*math.cos(t),25*math.sin(t)) for t in np.linspace(0,2*math.pi,130)])
rounded=smooth(circle)
assert rounded.is_ring and rounded.is_simple
assert rounded.hausdorff_distance(circle)<.5
tri=paint_triangles(marks[0]);cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
assert np.all(cross[:,1]>0) and np.isfinite(tri).all()
print('Geometry controls passed: 3 m dashes / 5 m gaps, phase continuity, smooth curves, upward faces.')
