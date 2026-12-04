"""Repair the inside-offset fold of the north promenade, without moving its street edge."""
import numpy as np

def north_frame(plan):
 b=np.asarray(plan['sea_back'],float);c=np.asarray(plan['curb'],float)
 s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(b,axis=0),axis=1))]
 t=np.gradient(b,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];n=np.c_[-t[:,1],t[:,0]];n*=np.sign(np.einsum('ij,ij->i',b-c,n))[:,None]
 def base(u):return np.array([np.interp(u,s,b[:,0]),np.interp(u,s,b[:,1])])
 def normal(u):
  v=np.array([np.interp(u,s,n[:,0]),np.interp(u,s,n[:,1])]);return v/np.linalg.norm(v)
 def old(u,v):return base(u)+normal(u)*v
 us=np.r_[np.arange(0,s[-1],1.),s[-1]];orig=np.array([old(u,15.5)for u in us]);bb=np.array([base(u)for u in us]);bad=np.flatnonzero(np.einsum('ij,ij->i',np.diff(orig,axis=0),np.diff(bb,axis=0))<0)
 assert len(bad)and bad.max()-bad.min()<20,'Review changed promenade plan before applying this local repair'
 a=max(0,int(bad[0])-8);z=min(len(us)-1,int(bad[-1])+9);da=bb[a+2]-bb[a];db=bb[z]-bb[z-2];ta,tb=np.linalg.solve(np.c_[da,-db],orig[z]-orig[a]);assert ta>=0 and tb<=0
 control=orig[a]+ta*da
 def fixed(u,v):
  q=old(u,v)
  if us[a]<=u<=us[z]:
   k=(u-us[a])/(us[z]-us[a]);edge=(1-k)**2*orig[a]+2*k*(1-k)*control+k*k*orig[z]
   q=q+(edge-old(u,15.5))*(v/15.5)
  return q
 q=np.array([fixed(u,15.5)for u in us]);assert np.all(np.einsum('ij,ij->i',np.diff(q,axis=0),np.diff(bb,axis=0))>=-1e-7)
 return old,fixed,float(s[-1]),{'u_start':float(us[a]),'u_end':float(us[z]),'folded_segments_before':len(bad),'folded_segments_after':0,'max_edge_shift_m':float(np.linalg.norm(q-orig,axis=1).max())}
