"""Offline plots of actual simulation telemetry and the synthesized WAV."""
from pathlib import Path
import json,wave
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
O=Path(__file__).resolve().parents[1]/'render-backups/gameplay_20261029'
r=json.loads((O/'validation.json').read_text());t=json.loads((O/'engine-telemetry.json').read_text())
fig,axes=plt.subplots(3,1,figsize=(12,11),layout='constrained')
for version,label in [('before','Avant'),('after','Après')]:
    rows=[x for x in r['driving'] if x['version']==version]
    axes[0].plot([x['fps']for x in rows],[x['zeroTo100']for x in rows],'o-',label=label)
axes[0].set(xlabel='Cadence simulée (images/s)',ylabel='0–100 km/h (s)',title='Même voiture et mêmes commandes : dépendance à la cadence réduite')
axes[0].grid(alpha=.25);axes[0].legend()
time=[x['time']for x in t];rpm=[x['rpm']for x in t]
axes[1].plot(time,rpm,color='#a83925',label='Régime moteur')
axes[1].set(xlabel='Temps (s)',ylabel='tr/min',title='Télémétrie réellement transmise au synthétiseur sonore')
gear=axes[1].twinx();gear.step(time,[x['gear']for x in t],color='#427b9a',alpha=.7,where='post',label='Rapport');gear.set_ylabel('Rapport')
axes[1].grid(alpha=.25)
with wave.open(str(O/'moteur_v8_demo.wav'),'rb')as f:
    rate=f.getframerate();audio=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype(float).reshape(-1,2).mean(1)/32768
axes[2].specgram(audio,NFFT=2048,Fs=rate,noverlap=1536,cmap='magma',vmin=-95,vmax=-35)
axes[2].plot(time,np.array(rpm)/60*4,color='#88e0ef',linewidth=1,label='4 allumages / tour du V8')
axes[2].set(ylim=(0,1600),xlabel='Temps (s)',ylabel='Fréquence (Hz)',title='Spectrogramme du fichier de démonstration — son synthétisé')
axes[2].legend(loc='upper right')
fig.suptitle('Validation CPU et audio hors jeu — aucune mesure de FPS du rendu',fontsize=14)
fig.savefig(O/'validation_gameplay.png',dpi=150)
print('Gameplay plots saved')
