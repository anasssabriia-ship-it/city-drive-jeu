import {engineProfile,soundRpm} from './engineProfiles.js';
const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,Number.isFinite(v)?v:lo));
export const ENGINE_PARAMETERS=['rpm','load','speed','slip','on','gain','cabin','shift','wet','profile','recorded'];

export function engineControls(state={}) {
  const distance=clamp(state.distance??0,0,10000);
  const profile=engineProfile(state.profile);
  return {rpm:clamp(soundRpm(profile,state.rpm??800),profile.electric?0:500,16000),load:clamp(state.load??0,0,1),profile:profile.id,recorded:0,
    speed:clamp(Math.abs(state.speed??0),0,100),slip:clamp(state.slip??0,0,1),
    on:state.on?1:0,gain:state.driving ? .8 : 1/(1+(distance/7)**2),
    cabin:state.driving?1:0,shift:state.shift?1:0,wet:clamp(state.wet??0,0,1)};
}

// A procedural four-stroke V8, not an authentic recording of a BMW/Mercedes.
// Four firing events per revolution, unequal pulse weights over the eight
// cylinders, filtered exhaust, induction/mechanical noise, rolling and slip.
// Pure DSP shared by the audio worklet and the offline WAV verification.
export class EngineSynth {
  constructor(sampleRate=48000) {
    this.sampleRate=sampleRate;this.phase=0;this.whine=0;this.squeal=0;this.seed=0x51d873;
    this.rpm=800;this.load=0;this.on=0;this.gain=0;this.dc=0;
    this.exhaust=0;this.body=0;this.intake=0;this.road=0;
    this.pulses=[1,.76,.94,.82,.9,.73,.98,.86];
  }
  render(left,right,controls) {
    const rate=this.sampleRate;
    const smooth=1-Math.exp(-1/(rate*.055));
    const loadSmooth=1-Math.exp(-1/(rate*.035));
    const profile=engineProfile(controls.profile),cylinders=profile.cylinders||8;
    const cutoff=profile.cutoff*(controls.cabin?.7:1)+this.rpm*.15+this.load*1200;
    const filter=1-Math.exp(-2*Math.PI*cutoff/rate);
    for(let i=0;i<left.length;i++) {
      this.rpm+=(controls.rpm-this.rpm)*smooth;this.load+=(controls.load-this.load)*loadSmooth;
      this.on+=(controls.on-this.on)*smooth;this.gain+=(controls.gain-this.gain)*smooth;
      this.phase=(this.phase+this.rpm/60*(cylinders/2)/rate)%cylinders;
      const phase=this.phase%1;
      const weight=profile.id===0?this.pulses[this.phase|0]:1+Math.sin((this.phase|0)*2.4)*(profile.cylinders===4?.20:.065);
      const pulse=(Math.exp(-phase*11)-Math.exp(-phase*85))*weight;
      this.dc+=(pulse-this.dc)*.002;
      const raw=(pulse-this.dc)*3.2+Math.sin(this.phase*Math.PI*2)*.12;
      this.exhaust+=(raw-this.exhaust)*filter;this.body+=(this.exhaust-this.body)*filter;
      this.seed^=this.seed<<13;this.seed^=this.seed>>>17;this.seed^=this.seed<<5;
      const noise=(this.seed>>>0)/2147483648-1;
      this.intake+=(noise-this.intake)*.18;this.road+=(noise-this.road)*.035;
      this.whine=(this.whine+(profile.electric?120+controls.speed*29:this.rpm/60*(3+profile.turbo*4))/rate)%1;
      this.squeal=(this.squeal+(850+controls.slip*650)/rate)%1;
      const load=.22+.58*this.load;
      const shift=1-controls.shift*.32;
      const combustion=this.body*load*shift+this.intake*(.02+.07*this.load)
        +Math.sin(this.whine*Math.PI*2)*(.013+profile.turbo*.05)*(this.rpm/7000);
      const electric=(Math.sin(this.whine*Math.PI*2)*.055+this.intake*.025)*Math.min(1,controls.speed/3)*(.25+.75*this.load);
      const engine=(profile.electric?electric:combustion)*(1-(controls.recorded??0))*profile.volume*this.on;
      const rolling=this.road*Math.min(1,controls.speed/38)*(.07+.045*controls.wet);
      const scrub=Math.max(0,controls.slip-.12)*Math.min(1,controls.speed/8)
        *(Math.sin(this.squeal*Math.PI*2)*.034+this.intake*.08)*(1-controls.wet*.4);
      const sound=engine+rolling+scrub;
      left[i]=Math.tanh((sound+this.intake*.003*this.on)*1.6)*.55*this.gain;
      if(right)right[i]=Math.tanh((sound-this.intake*.003*this.on)*1.6)*.55*this.gain;
    }
  }
}
