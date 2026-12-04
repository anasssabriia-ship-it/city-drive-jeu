import csv
import json
import pathlib
import statistics
import sys

root = pathlib.Path(sys.argv[1] if len(sys.argv)>1 else 'render-backups/diagnostic_zones_20261101')
datasets = [arg for arg in sys.argv[2:] if not arg.startswith('--')] or ['survey', 'west']
samples = []
for dataset in datasets:
    path = root/dataset/'report.json'
    if not path.exists():
        continue
    report = json.loads(path.read_text())
    for zone in report.get('zones', []):
        for phase in zone['phases']:
            raw = json.loads((root/dataset/(phase['name']+'.json')).read_text())
            rows = raw['rows']
            steady = [r[1] for r in rows if r[1]<100]
            stalls = [r for r in rows if r[1]>500]
            samples.append(dict(dataset=dataset,zone=zone['name'],phase=phase['name'].rsplit('_',1)[-1],
                valid=phase['validDriving'],fps=phase['fps'],medianMs=phase['medianMs'],p95Ms=phase['p95Ms'],
                partialDriving=phase['validDriving'] and phase['movingFraction']<.7,
                worstMs=phase['worstMs'],stalls500=len(stalls),stalledSeconds=sum(r[1] for r in stalls)/1000,
                fpsExcludingIntervals100ms=len(steady)*1000/sum(steady) if steady else None,
                distanceM=phase['distance'],movingFraction=phase['movingFraction'],deviationM=phase['maxDeviation'],
                meanDrawCalls=statistics.mean(r[5] for r in rows),meanTriangles=statistics.mean(r[6] for r in rows),
                maxTriangles=max(r[6] for r in rows),gameCallbackMs=phase['sections']['total'],
                renderCallbackMs=phase['sections']['render'],vehicleAndPlayerMs=phase['sections']['player+car'],
                texturesEnd=phase['final']['textures'],geometriesEnd=phase['final']['geometries'],
                loadedLandmarksEnd=phase['final']['landmarks'],
                tileEnds=sum(e['kind']=='tile-end' for e in raw['events']),
                landmarkEnds=sum(e['kind']=='landmark-end' for e in raw['events']),
                textureUploadsOver3ms=sum(e['kind']=='texture' for e in raw['events']),
                freezes=[dict(t=r[0],interval=r[1],callback=r[7],render=r[8],x=r[2],z=r[3],speed=r[4],pending=r[12],loadingLandmark=r[13]) for r in stalls]))
summary=dict(samples=samples,system={})
for dataset in datasets:
    path=root/dataset/'system.jsonl'
    if not path.exists():
        continue
    ss=[json.loads(line) for line in path.read_text().splitlines()]
    summary['system'][dataset]=dict(samples=len(ss),
        minAvailableMiB=min(s['memory']['MemAvailableKiB'] for s in ss)/1024,
        minSwapFreeMiB=min(s['memory']['SwapFreeKiB'] for s in ss)/1024,
        maxRendererRSSMiB=max((p['rssBytes'] for s in ss for p in s['processes'] if '--type=renderer' in p['command']),default=0)/2**20,
        maxGpuProcessRSSMiB=max((p['rssBytes'] for s in ss for p in s['processes'] if '--type=gpu-process' in p['command']),default=0)/2**20,
        rendererMajorFaults=max((p['majorFaults'] for s in ss for p in s['processes'] if '--type=renderer' in p['command']),default=0))
(root/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
if samples:
    columns=[key for key in samples[0] if key!='freezes']
    with (root/'measurements.csv').open('w') as output:
        writer=csv.DictWriter(output,fieldnames=columns,extrasaction='ignore');writer.writeheader();writer.writerows(samples)
for sample in samples:
    print(sample['zone'],sample['phase'],round(sample['fps'],1),'p95',round(sample['p95Ms'],1),
          'stalls',sample['stalls500'],'triangles',round(sample['meanTriangles']/1e6,2),'valid',sample['valid'])

if '--plot' in sys.argv:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import Normalize
    from matplotlib.patches import Patch
    fig,(ax,bar)=plt.subplots(1,2,figsize=(15,8),gridspec_kw={'width_ratios':[1.3,1]})
    for sample in [s for s in samples if s['valid']]:
        raw=json.loads((root/sample['dataset']/(sample['zone']+'_'+sample['phase']+'.json')).read_text())
        rows=raw['rows']
        dots=ax.scatter([r[2] for r in rows],[-r[3] for r in rows],c=[r[1] for r in rows],
                        s=7,cmap='RdYlGn_r',norm=Normalize(16.67,100),alpha=.7)
        for r in rows:
            if r[1]>500:ax.scatter(r[2],-r[3],marker='x',color='black',s=28)
        if sample['phase']=='first':
            ax.annotate(sample['zone'].replace('_',' '),(rows[0][2],-rows[0][3]),fontsize=8,xytext=(4,6),textcoords='offset points')
    ax.set_aspect('equal');ax.set_xlabel('X, mètres vers l’est');ax.set_ylabel('Nord (−Z), mètres')
    ax.set_title('Trajets réellement mesurés\nCroix noire : intervalle > 500 ms');ax.grid(alpha=.2)
    fig.colorbar(dots,ax=ax,label='Intervalle entre images (ms), couleur plafonnée à 100')
    names=sorted({s['zone'] for s in samples})
    for i,name in enumerate(names):
        for phase,offset,color in [('first',-.18,'#d17b35'),('return',.18,'#2b82ac')]:
            ss=[s for s in samples if s['zone']==name and s['phase']==phase and s['valid']]
            if ss:bar.barh(i+offset,ss[-1]['fps'],height=.32,color=color,hatch='///' if ss[-1]['partialDriving'] else None)
    bar.set_yticks(range(len(names)),[name.replace('_',' ') for name in names]);bar.set_xlabel('FPS moyens, pauses comprises')
    bar.set_title('Premier passage / retour');bar.axvline(60,color='gray',linestyle=':');bar.legend(handles=[Patch(color='#d17b35',label='Premier passage'),Patch(color='#2b82ac',label='Retour'),Patch(facecolor='white',edgecolor='black',hatch='///',label='Conduite partielle')],loc='lower right');bar.grid(axis='x',alpha=.2)
    fig.suptitle('Diagnostic conduite — Electron, RTX 3060, 1600 × 900, effets normaux',fontsize=13)
    fig.tight_layout();fig.savefig(root/'diagnostic_conduite.png',dpi=150);fig.savefig(root/'diagnostic_conduite.svg');plt.close(fig)
