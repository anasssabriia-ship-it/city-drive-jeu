from pathlib import Path
from datetime import datetime
import json,math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/freeze_study_20261109'
rows=[]
for p in (OUT/'logs/accrocs').glob('*.jsonl'):
    for line in p.read_text().splitlines():
        try:r=json.loads(line)
        except ValueError:continue
        if r.get('at','').startswith('2026-11-09'):rows.append(r)
traffic=json.loads((OUT/'traffic-probe.json').read_text());fig,axes=plt.subplots(2,2,figsize=(15,10));fig.suptitle('Étude des blocages — données enregistrées et reproductions CPU',fontsize=17)
ax=axes[0,0];hours=[(datetime.fromisoformat(r['at'].replace('Z','+00:00')).hour+datetime.fromisoformat(r['at'].replace('Z','+00:00')).minute/60)for r in rows]
col=['#bb3c38'if r.get('longFrame',{}).get('render',0)>=r['ms']*.6 else'#9ca4ae'for r in rows]
ax.scatter(hours,[r['ms']/1000 for r in rows],c=col,s=15,alpha=.7);ax.set(xlabel='Heure UTC du 9 novembre',ylabel='Intervalle enregistré (s)',title='446 accrocs >150 ms : rouge = rendu ≥60 %');ax.grid(alpha=.2)
ax=axes[0,1];ax.scatter([r['x']for r in rows],[r['z']for r in rows],s=[12+35*math.log1p(r['ms']/500)for r in rows],c=col,alpha=.5)
for label,x,z in [('Départ / mosquée',-37.5,-88),('Mégarama',-3330,930),('Calypso / Nassa',-4235,1180),("Val d’Anfa",-4128,1429)]:
    offset={'Départ / mosquée':(-105,24),'Mégarama':(20,18),'Calypso / Nassa':(65,0),"Val d’Anfa":(65,-4)}[label]
    ax.annotate(label,(x,z),xytext=offset,textcoords='offset points',fontsize=9,arrowprops={'arrowstyle':'-','color':'#555'})
ax.set(xlabel='Coordonnée X du jeu (m)',ylabel='Coordonnée Z du jeu (m)',title='Lieux des accrocs (taille = durée)',ylim=(1620,-420));ax.grid(alpha=.2)
ax=axes[1,0];models=sorted(traffic['assets'],key=lambda a:-a['far']['triangles'])[:6];x=np.arange(len(models));ax.bar(x-.18,[r['near']['triangles']/1000 for r in models],.36,label='Proche',color='#426995');ax.bar(x+.18,[r['far']['triangles']/1000 for r in models],.36,label='Lointain',color='#d59548');ax.set_xticks(x,[Path(r['url']).stem for r in models],rotation=25,ha='right');ax.set(ylabel='Milliers de triangles par modèle',title='Trafic : moins de dessins, autant de triangles');ax.legend();ax.grid(axis='y',alpha=.2)
ax=axes[1,1];c=traffic['closedBitmapCacheAccounting'];values=[c['estimateBeforeClose']/1048576,c['estimateAfterClose']/1048576,c['expectedStillResidentGpuBytes']/1048576];ax.bar(['Cache avant close','Cache après close','Texture GPU restante\n(estimation)'],values,color=['#426995','#bb3c38','#d59548']);ax.set(ylabel='Mio',title='Reproduction : texture RGBA8 2048² avec mipmaps');
for i,v in enumerate(values):ax.text(i,v+.6,f'{v:.3f}'if v<1 else f'{v:.1f}',ha='center')
ax.set_ylim(0,max(values)*1.18);ax.grid(axis='y',alpha=.2)
fig.text(.5,.015,'Les journaux ne contiennent que les accrocs : aucun FPS ni taux de blocage déduit. Comparaisons de géométrie et mémoire CPU, sans nouvelle mesure GPU.',ha='center',fontsize=9)
fig.tight_layout(rect=[0,.04,1,.96]);fig.savefig(OUT/'analyse_blocages.png',dpi=150);fig.savefig(OUT/'analyse_blocages.svg');plt.close(fig)
