"""Analyse immutable real hitch logs; never infer FPS from thresholded samples."""
from pathlib import Path
from collections import Counter
import json,math,statistics
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/freeze_study_20261109'

def quantile(values,p):
    s=sorted(v for v in values if isinstance(v,(int,float))and math.isfinite(v))
    return s[max(0,math.ceil(len(s)*p)-1)]if s else None

def describe(rows):
    durations=[r['ms']for r in rows];attributed=[];causes=Counter();zones=Counter();busy=Counter()
    for r in rows:
        f=r.get('longFrame',{});total=f.get('total',0)
        if total>=r['ms']*.6:
            attributed.append(r);parts={k:v for k,v in f.items()if k!='total'}
            causes[max(parts,key=parts.get)if parts else'unclassified']+=1
        else:causes['outside_callback_or_missing_profile']+=1
        zones[(round(r.get('x',0)/200)*200,round(r.get('z',0)/200)*200)]+=1
        l=r.get('loading',{})
        if 'tile'in l and'landmark'in l:busy['loading'if l['tile']or l['landmark']or l.get('pendingTiles',0)else'not_loading']+=1
        else:busy['unknown']+=1
    return {'records':len(rows),'first':min((r['at']for r in rows),default=None),'last':max((r['at']for r in rows),default=None),
        'hitch_ms':{'median':quantile(durations,.5),'p95':quantile(durations,.95),'max':max(durations,default=None)},
        'over500ms':sum(t>500 for t in durations),'over1s':sum(t>1000 for t in durations),'over5s':sum(t>5000 for t in durations),
        'profiled_records':len(attributed),'dominant_section_counts':dict(causes),'loading_flags':dict(busy),
        'no_new_programs':sum(r.get('newPrograms')==0 for r in rows),
        'render_dominates_60percent_of_interval':sum(r.get('longFrame',{}).get('render',0)>=r['ms']*.6 for r in rows),
        'minimap_over50ms':sum(r.get('longFrame',{}).get('minimap',0)>50 for r in rows),
        'memory':{k:{'min':min((r[k]for r in rows if isinstance(r.get(k),(int,float))),default=None),'median':quantile([r.get(k)for r in rows],.5),'max':max((r[k]for r in rows if isinstance(r.get(k),(int,float))),default=None)}for k in ['heapMB','appMB','pcFreeMB','swapUsedMB','textures','geometries']},
        'hotspots_200m':[{'x':x,'z':z,'records':n}for(x,z),n in zones.most_common(12)],
        'worst_records':sorted(rows,key=lambda r:-r['ms'])[:12],
        'worst_profiled_records':sorted(attributed,key=lambda r:-r['ms'])[:12]}

all_rows=[];daily={};errors=[]
for p in sorted((OUT/'logs/accrocs').glob('*.jsonl')):
    rows=[]
    for n,line in enumerate(p.read_text().splitlines(),1):
        try:
            r=json.loads(line)
            if isinstance(r.get('ms'),(int,float))and r['ms']>0:rows.append(r)
        except Exception as e:errors.append({'file':p.name,'line':n,'error':str(e)})
    daily[p.stem]=describe(rows);all_rows.extend(rows)
today=[r for r in all_rows if r.get('at','').startswith('2026-11-09')]
recent=[r for r in today if r['at']>='2026-11-09T20:00:00']
report={'scope':'Only hitch records >150 ms. No total frame count, session duration, FPS or stall frequency can be inferred. Raw longFrame/current interval correlation is imperfect; profile>=60% is a diagnostic heuristic, not proof of causation. Speed is the car speed even in foot mode; foot-mode zero speed is not evidence of standing still.',
    'all':describe(all_rows),'daily':daily,'today':describe(today),'recent_after20UTC':describe(recent),'parse_errors':errors}
(OUT/'hitch-analysis.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
for label,rows in [('ALL',all_rows),('TODAY',today),('RECENT',recent)]:
    d=describe(rows);print(label,json.dumps({k:d[k]for k in ['records','hitch_ms','over1s','over5s','dominant_section_counts','loading_flags','render_dominates_60percent_of_interval','memory']},ensure_ascii=False))
