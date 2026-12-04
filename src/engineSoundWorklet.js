import { EngineSynth, ENGINE_PARAMETERS } from './engineSoundDSP.js';

class EngineSoundProcessor extends AudioWorkletProcessor {
  static get parameterDescriptors() {
    return ENGINE_PARAMETERS.map(name=>({name,defaultValue:name==='rpm'?800:0,automationRate:'k-rate'}));
  }
  constructor() { super();this.synth=new EngineSynth(sampleRate);this.controls={}; }
  process(inputs,outputs,parameters) {
    const output=outputs[0];if(!output?.length)return true;
    for(const name of ENGINE_PARAMETERS)this.controls[name]=parameters[name][0];
    this.synth.render(output[0],output[1],this.controls);return true;
  }
}
registerProcessor('city-drive-engine',EngineSoundProcessor);
