"""Short, crossfaded mono loops from the attributed real recordings.
The source files are preserved with hashes; only excerpts ship with the game.
"""
from pathlib import Path
import subprocess,json,wave
import numpy as np
from scipy import signal

ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'render-backups/vehicle_refine_20261110/sound_sources'
OUT=ROOT/'assets/audio/engines'
# Time ranges chosen from the source spectrogram. Idle and loaded layers are
# separate; playback speed follows RPM and their levels follow the throttle.
RANGES={
 'bmw_m8':[(2.2,.80,1100),(9.5,.75,2700),(17.5,.65,4400)],
 'aventador':[(9.0,.85,1000),(44.0,.65,3000),(48.0,.60,4600)],
 'ferrari_ff':[(5.0,.85,1000),(29.7,.75,2600),(67.2,.65,4200)],
 'gallardo':[(.65,.50,1600),(1.3,.48,3800),(1.9,.45,5500)],
 'logan':[(1.7,.70,1100),(3.2,.65,2300),(4.0,.55,3200)],
}
if __name__=='__main__':
 OUT.mkdir(exist_ok=True,parents=True);manifest={}
 source_meta=json.loads((SRC/'sources.json').read_text())
 for name,ranges in RANGES.items():
  path=ROOT/source_meta[name]['file'];layers=[]
  for i,(start,duration,rpm) in enumerate(ranges):
   raw=subprocess.run(['ffmpeg','-v','error','-ss',str(start),'-i',str(path),'-t',str(duration),'-f','f32le','-ac','1','-ar','22050','pipe:1'],capture_output=True,check=True).stdout
   a=np.frombuffer(raw,'<f4').astype(np.float64)
   a=signal.sosfilt(signal.butter(3,[38,4800],btype='bandpass',fs=22050,output='sos'),a)
   a-=a.mean();cross=min(1102,len(a)//5)
   # Equal-gain overlap; endpoints and their first derivatives are continuous.
   u=np.linspace(0,1,cross);fade=u*u*(3-2*u)
   blend=a[-cross:]*(1-fade)+a[:cross]*fade
   a=np.r_[a[cross:-cross],blend]
   a*=.22/max(.001,np.sqrt(np.mean(a*a)));a=np.tanh(a*1.15)*.75
   # Remove any residual discontinuity left by transients/high-frequency
   # content at the join, without changing the average engine envelope.
   edge=min(128,len(a)//20);target=(a[0]+a[-1])*.5
   fade=np.linspace(0,1,edge);a[:edge]=target*(1-fade)+a[:edge]*fade
   a[-edge:]=a[-edge:]*(1-fade)+target*fade
   file=f'{name}_{i}.wav'
   with wave.open(str(OUT/file),'wb') as target:
    target.setnchannels(1);target.setsampwidth(2);target.setframerate(22050);target.writeframes((a*32767).astype('<i2').tobytes())
   layers.append({'url':'assets/audio/engines/'+file,'rpm':rpm,'sourceStart':start,'sourceDuration':duration})
  manifest[name]={'layers':layers,**source_meta[name]}
 (OUT/'recordings.json').write_text(json.dumps(manifest,indent=2))
 print('15 engine loops:',sum(p.stat().st_size for p in OUT.glob('*.wav')),'bytes')
