"""Geometry shared by the Ain Diab builders and their regression checks."""
import math
import numpy as np


def dash_spans(start, end, painted=3.0, period=8.0):
    """Exact painted subintervals, even across mesh chunks and negative phases."""
    if end <= start:
        return []
    spans = []
    for cycle in range(math.floor(start / period), math.floor(end / period) + 1):
        a, b = max(start, cycle * period), min(end, cycle * period + painted)
        if b > a + 1e-9:
            spans.append(((a-start)/(end-start), (b-start)/(end-start)))
    return spans


def lane_curb(curb, gaps):
    """Through lanes follow the corridor, not the side-street asphalt flares."""
    curb = np.asarray(curb, float)
    valid = np.flatnonzero(~np.asarray(gaps, bool))
    if not len(valid):
        return curb.copy()
    line = np.interp(np.arange(len(curb)), valid, curb[valid])
    line = np.convolve(np.pad(line, (4, 4), mode='edge'), np.ones(9)/9, 'valid')
    # Keep all separators inside the actual pavement, including narrow ends.
    return np.minimum(line, curb)


def road_boundaries(plan):
    """Remove offset cusps at tight corners without moving the road axis.

    An offset wider than the bend radius can travel backwards and fold the
    road triangles. Replace only that short boundary run by a tangent curve.
    """
    p,n=np.asarray(plan['p']),np.asarray(plan['n'])
    land=p+n*(np.asarray(plan['curb'])+plan['widen'])[:,None]
    side=land+n*np.asarray(plan['sidewalk'])[:,None]
    sea=p-n*np.asarray(plan['sea_curb'])[:,None]
    direction=np.diff(p,axis=0)
    backwards=(np.sum(np.diff(land,axis=0)*direction,axis=1)<-1e-6)
    backwards|=np.sum(np.diff(side,axis=0)*direction,axis=1)<-1e-6
    backwards[:plan['start']]=False;backwards[plan['end']:]=False
    ids=np.flatnonzero(backwards);groups=[]
    for i in ids:
        if not groups or i>groups[-1][-1]+1:groups.append([])
        groups[-1].append(int(i))
    repairs=[]
    for group in groups:
        a=max(plan['start'],group[0]-8);b=min(plan['end'],group[-1]+9)
        da=p[min(a+2,b)]-p[a];db=p[b]-p[max(a,b-2)]
        delta=0.
        for edge in (land,side):
            old=edge[a:b+1].copy()
            matrix=np.c_[da,-db]
            if abs(np.linalg.det(matrix))>1e-8:
                ta,tb=np.linalg.solve(matrix,edge[b]-edge[a])
                control=edge[a]+ta*da if ta>=0 and tb<=0 else (edge[a]+edge[b])/2
            else:control=(edge[a]+edge[b])/2
            t=np.linspace(0,1,b-a+1)[:,None]
            edge[a:b+1]=(1-t)**2*edge[a]+2*t*(1-t)*control+t*t*edge[b]
            delta=max(delta,float(np.linalg.norm(edge[a:b+1]-old,axis=1).max()))
        repairs.append({'start':a,'end':b,'max_boundary_shift':delta})
    return sea,land,side,repairs


def entrance_samples(samples, plan):
    """Meet the main road's three exact endpoints, easing out over 8 metres."""
    out = [dict(s) for s in samples]
    i = plan['start']
    p, n = np.asarray(plan['p'][i]), np.asarray(plan['n'][i])
    targets = {
        'land': p+n*(plan['curb'][i]+plan['widen']),
        'sea': p-n*plan['sea_curb'][i],
        'side': p+n*(plan['curb'][i]+plan['widen']+plan['sidewalk'][i]),
    }
    for key, target in targets.items():
        delta = target-np.asarray(samples[0][key])
        for item in out:
            t = max(0.0, 1-item['u']/8.0)
            item[key] = (np.asarray(item[key])+delta*t*t*(3-2*t)).tolist()
    return out


def wall_miters(points):
    """Offset directions keeping wall thickness at corners (bounded miters)."""
    p = np.asarray(points, float)
    p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-5]]
    if len(p) < 2:
        return p, np.empty((len(p), 2))
    tangents = np.diff(p, axis=0)
    tangents /= np.linalg.norm(tangents, axis=1)[:, None]
    normals = np.c_[-tangents[:, 1], tangents[:, 0]]
    offsets = np.empty_like(p)
    offsets[0], offsets[-1] = normals[0], normals[-1]
    for i in range(1, len(p)-1):
        m = normals[i-1]+normals[i]
        denominator = np.dot(m, normals[i])
        m = m/denominator if denominator > 1e-6 else normals[i]
        offsets[i] = m*min(1, 3/max(np.linalg.norm(m), 1e-6))
    return p, offsets


def stitch_wall_seams(lines, original_lines):
    """Close sub-metre sampling seams only within the same original wall run.

    Original cuts at buildings/accesses are preserved, even if very short.
    """
    lines=[np.asarray(line,float) for line in lines]
    original=[np.asarray(line,float) for line in original_lines]
    def distance(point,line):
        a=line[:-1];d=np.diff(line,axis=0)
        t=np.clip(np.sum((point-a)*d,axis=1)/np.maximum(np.sum(d*d,axis=1),1e-12),0,1)
        return np.linalg.norm(point-(a+d*t[:,None]),axis=1).min()
    repairs=[]
    while True:
        found=None
        for i,a in enumerate(lines):
            for j in range(i+1,len(lines)):
                b=lines[j]
                for ai in (0,-1):
                    for bi in (0,-1):
                        bridge=b[bi]-a[ai];gap=np.linalg.norm(bridge)
                        if not .01<gap<.9:continue
                        ta=a[ai]-a[1 if ai==0 else -2];ta/=np.linalg.norm(ta)
                        tb=b[bi]-b[1 if bi==0 else -2];tb/=np.linalg.norm(tb)
                        if np.dot(ta,tb)>-.98 or np.dot(ta,bridge/gap)<.96:continue
                        if not any(distance(a[ai],o)<.04 and distance(b[bi],o)<.04 for o in original):continue
                        found=(i,j,ai,bi,gap);break
                    if found:break
                if found:break
            if found:break
        if not found:break
        i,j,ai,bi,gap=found;a,b=lines[i],lines[j]
        repairs.append({'from':a[ai].tolist(),'to':b[bi].tolist(),'gap':float(gap)})
        lines[i]=np.concatenate([a[::-1] if ai==0 else a,b if bi==0 else b[::-1]])
        lines.pop(j)
    return lines,repairs
