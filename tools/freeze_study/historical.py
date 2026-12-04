"""Summarize existing full-route runs and CPU samples with original dates."""
from pathlib import Path
from collections import Counter
import json,math
ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'render-backups/trajet_valanfa_20261102';OUT=ROOT/'render-backups/freeze_study_20261109'
runs=[]
for path in sorted(BASE.glob('*/report.json')):
    j=json.loads(path.read_text());s=j.get('summary')
    if not s:continue
    runs.append({'name':path.parent.name,'started':j.get('started'),'gpu':j.get('settings',{}).get('gpu'),'style':j.get('style'),'settings':j.get('settings'),
      'stats':{k:s.get(k)for k in ['frames','seconds','fps','medianMs','p95Ms','p99Ms','worstMs','over50ms','over100ms','over500ms']},
      'start_position':s.get('initial',{}).get('position'),'end_position':s.get('final',{}).get('position'),
      'runtime_errors':len(j.get('runtimeErrors',[])),'collision_initial':s.get('initial',{}).get('collision')})
profiles=[]
for name in ['profil','prewarmB','texrafB','gta4_ktx2_profil_20261106']:
    path=BASE/name/'cpu.cpuprofile';j=json.loads(path.read_text());nodes={n['id']:n for n in j['nodes']};parents={c:n['id']for n in j['nodes']for c in n.get('children',[])}
    self_ms=Counter();inclusive=Counter();categories=Counter();total=0
    for sid,delta in zip(j.get('samples',[]),j.get('timeDeltas',[])):
        if delta<0:continue
        ms=delta/1000;total+=ms;n=nodes.get(sid,{})
        f=n.get('callFrame',{});key=(f.get('functionName')or'(anonymous)',f.get('url',''),f.get('lineNumber',-1));self_ms[key]+=ms
        stack=[];visited=set()
        while sid in nodes and sid not in visited:
            visited.add(sid);fr=nodes[sid].get('callFrame',{});stack.append(fr.get('functionName',''));sid=parents.get(sid)
        for marker in ['getUniforms','getUniformLocation','WebGLUniforms','uploadTexture','texImage2D','bufferData','buildPackedTree','(garbage collector)','renderBufferDirect']:
            if any(marker in name for name in stack):categories[marker]+=ms
    top=[{'function':key[0],'url':key[1],'line':key[2]+1,'self_ms':round(ms,2),'percent':round(100*ms/total,3)}for key,ms in self_ms.most_common(22)]
    profiles.append({'run':name,'scope':'Historical sampled CPU self time; inclusive categories overlap. Native driver work may be charged to JS callers. Not a current replay.','sampled_ms':total,'inclusive_marker_ms':dict(categories),'top_self':top})
    print(name,'seconds',round(total/1000,1),'top',[(x['function'],round(x['self_ms']/1000,2))for x in top[:8]])
(OUT/'historical-analysis.json').write_text(json.dumps({'runs':runs,'profiles':profiles},indent=2)+'\n')
for r in runs:
    if r['name'].startswith('ab_'):print(r['name'],r['stats'])
