import { ENGINE_PARAMETERS, engineControls } from './engineSoundDSP.js';
import {engineProfile} from './engineProfiles.js';
import {RecordedEngine} from './recordedEngine.js';

export class EngineAudio {
  constructor(context,destination,noise) {
    this.context=context;this.destination=destination;this.backend='native';this.error=null;
    this.recordedVoice=new RecordedEngine(context,destination);
    // Immediate fallback, also used when AudioWorklet/app:// is unavailable.
    const ctx=context;
    this.osc=ctx.createOscillator();this.sub=ctx.createOscillator();
    const real=new Float32Array(17),imag=new Float32Array(17);
    for(let i=1;i<imag.length;i++)imag[i]=1/Math.pow(i,1.3);
    this.osc.setPeriodicWave(ctx.createPeriodicWave(real,imag));this.sub.type='triangle';
    this.filter=ctx.createBiquadFilter();this.filter.type='lowpass';
    this.gain=ctx.createGain();this.gain.gain.value=0;
    this.subGain=ctx.createGain();this.subGain.gain.value=.22;
    this.osc.connect(this.filter);this.sub.connect(this.subGain).connect(this.filter);
    this.noise=ctx.createBufferSource();this.noise.buffer=noise;this.noise.loop=true;
    this.noiseFilter=ctx.createBiquadFilter();this.noiseFilter.type='bandpass';this.noiseFilter.frequency.value=550;
    this.noiseGain=ctx.createGain();this.noiseGain.gain.value=0;
    this.noise.connect(this.noiseFilter).connect(this.noiseGain).connect(this.filter);
    this.filter.connect(this.gain).connect(destination);
    this.osc.start();this.sub.start();this.noise.start();
    this.ready=this.enableWorklet();
  }
  async enableWorklet() {
    const ctx=this.context;
    if(!ctx.audioWorklet||typeof AudioWorkletNode==='undefined')return;
    try {
      await ctx.audioWorklet.addModule(new URL('./engineSoundWorklet.js',import.meta.url));
      this.node=new AudioWorkletNode(ctx,'city-drive-engine',{numberOfInputs:0,numberOfOutputs:1,outputChannelCount:[2]});
      this.node.connect(this.destination);
      this.node.onprocessorerror=()=>{
        this.error='AudioWorklet processor failed';this.node.disconnect();this.node=null;this.backend='native';
        if(this.latest)this.update(this.latest);
      };
      this.backend='worklet';
      this.gain.gain.setTargetAtTime(0,ctx.currentTime,.04);
      if(this.latest)this.update(this.latest);
    } catch(error) {
      this.node?.disconnect();this.node=null;
      this.error=error.message??String(error);this.backend='native';
    }
  }
  update(state) {
    this.latest=state;
    const p=engineControls(state),t=this.context.currentTime;
    p.recorded=this.recordedVoice.update(p)?1:0;this.recording=p.recorded?this.recordedVoice.key:null;
    if(this.node) {
      for(const name of ENGINE_PARAMETERS)this.node.parameters.get(name).value=p[name];
      return;
    }
    const profile=engineProfile(p.profile),firing=profile.electric?120+p.speed*29:p.rpm/60*(profile.cylinders/2);
    this.osc.frequency.setTargetAtTime(firing,t,.055);
    this.sub.frequency.setTargetAtTime(firing/2,t,.055);
    this.filter.frequency.setTargetAtTime((p.cabin?600:900)+p.rpm*.15+p.load*1200,t,.08);
    this.noiseGain.gain.setTargetAtTime(.025+p.load*.12+p.speed/100*.08,t,.08);
    this.gain.gain.setTargetAtTime(p.on*p.gain*(.035+p.load*.1)*(1-p.shift*.3)*profile.volume*(1-p.recorded)*(profile.electric?Math.min(1,p.speed/3):1),t,.07);
  }
}
