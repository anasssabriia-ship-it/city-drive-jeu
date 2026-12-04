// Short attributed engine recordings plus Web Audio synthesis: one
// player engine, a bounded nearby-traffic pool, siren and one-shots. After OVERDRIVE
// CITY's audio.js (MIT, Copyright (c) 2026 appleweiping).
import { EngineAudio } from './engineAudio.js';
import {TrafficAudio} from './trafficAudio.js';
import {engineProfile} from './engineProfiles.js';

const storage = {
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, value) { try { localStorage.setItem(key, value); } catch { /* private mode */ } },
};

export class AudioSys {
  constructor() {
    this.ctx = null;
    this.muted = storage.get('citydrive_mute') === '1';
  }

  // Browsers only start audio after a user gesture (click or key).
  init() {
    if (this.ctx) { if(this.ctx.state==='suspended')this.ctx.resume().catch(()=>{});return; }
    const ctx = (this.ctx = new AudioContext());
    this.master = ctx.createGain();
    this.master.gain.value = this.muted ? 0 : 0.55;
    this.limiter=ctx.createDynamicsCompressor?.();
    if(this.limiter) {
      this.limiter.threshold.value=-4;this.limiter.knee.value=6;this.limiter.ratio.value=12;
      this.limiter.attack.value=.003;this.limiter.release.value=.2;
      this.master.connect(this.limiter).connect(ctx.destination);
    } else this.master.connect(ctx.destination);

    // Noise shared by shots and impacts
    const len = ctx.sampleRate;
    this.noiseBuf = ctx.createBuffer(1, len, ctx.sampleRate);
    const d = this.noiseBuf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;

    this.engineVoice=new EngineAudio(ctx,this.master,this.noiseBuf);
    this.trafficVoice=new TrafficAudio(ctx,this.master,this.noiseBuf);
    this.hornGain=ctx.createGain();this.hornGain.gain.value=0;this.hornGain.connect(this.master);
    for(const frequency of [310,390]){
      const horn=ctx.createOscillator();horn.type='triangle';horn.frequency.value=frequency;horn.connect(this.hornGain);horn.start();
    }

    // Siren: two tones (LFO on the frequency)
    this.sirOsc = ctx.createOscillator();
    this.sirOsc.type = 'square';
    this.sirOsc.frequency.value = 700;
    const lfo = ctx.createOscillator();
    lfo.type = 'square';
    lfo.frequency.value = 0.85;
    const lfoGain = ctx.createGain();
    lfoGain.gain.value = 120;
    lfo.connect(lfoGain).connect(this.sirOsc.frequency);
    this.sirGain = ctx.createGain();
    this.sirGain.gain.value = 0;
    const sirFilter = ctx.createBiquadFilter();
    sirFilter.type = 'lowpass';
    sirFilter.frequency.value = 1800;
    this.sirOsc.connect(sirFilter).connect(this.sirGain).connect(this.master);
    this.sirOsc.start();
    lfo.start();

    // Rain: looping noise, band-limited
    const rain = ctx.createBufferSource();
    rain.buffer = this.noiseBuf;
    rain.loop = true;
    const rainHi = ctx.createBiquadFilter();
    rainHi.type = 'highpass';
    rainHi.frequency.value = 600;
    const rainLo = ctx.createBiquadFilter();
    rainLo.type = 'lowpass';
    rainLo.frequency.value = 5000;
    this.rainGain = ctx.createGain();
    this.rainGain.gain.value = 0;
    rain.connect(rainHi).connect(rainLo).connect(this.rainGain).connect(this.master);
    rain.start();
  }

  rain(vol) {
    if (!this.ctx) return;
    this.rainGain.gain.setTargetAtTime(0.12 * vol, this.ctx.currentTime, 0.5);
  }

  // Thunder: a crack, then a long low rumble (vol 0..1: closer is louder)
  thunder(vol = 1) {
    if (!this.ctx) return;
    this.noise(0.25, 1800, 0.12 * vol, 'bandpass');
    const t = this.ctx.currentTime;
    const src = this.ctx.createBufferSource();
    src.buffer = this.noiseBuf;
    src.loop = true;
    src.playbackRate.value = 0.5;
    const f = this.ctx.createBiquadFilter();
    f.type = 'lowpass';
    f.frequency.value = 160;
    const g = this.ctx.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.9 * vol, t + 0.15);
    g.gain.exponentialRampToValueAtTime(0.25 * vol, t + 1.2);
    g.gain.exponentialRampToValueAtTime(0.001, t + 4);
    src.connect(f).connect(g).connect(this.master);
    src.onended=()=>{src.disconnect();f.disconnect();g.disconnect();};
    src.start(t);
    src.stop(t + 4.1);
  }

  toggleMute() {
    this.muted = !this.muted;
    storage.set('citydrive_mute', this.muted ? '1' : '0');
    if (this.master) this.master.gain.setTargetAtTime(this.muted ? 0 : .55,this.ctx.currentTime,.025);
    return this.muted;
  }

  // rpm: engine speed; load 0..1 (throttle); on: engine running. The listener
  // state distinguishes cabin/exterior, distance, road speed and tire slip.
  engine(rpm, load, on, state={}) {
    if (!this.ctx) return;
    this.engineVoice.update({rpm,load,on,...state});
  }
  traffic(cars,listener,dt){if(this.ctx)this.trafficVoice.update(cars,listener,dt)}
  horn(on){if(this.ctx)this.hornGain.gain.setTargetAtTime(on ? .045 : 0,this.ctx.currentTime,.025)}

  ignition(profile) { if(engineProfile(profile).electric)this.click();else this.noise(.25,180,.035); }
  reload() { this.click(); }
  doorClose() { this.noise(.12,220,.06); }
  doorOpen() { this.noise(.045,430,.028);this.noise(.09,130,.018); }
  footstep(speed) {
    const running=speed>2.5;
    this.noise(running ? .075 : .06,running ? 340 : 260,running ? .047 : .029);
    this.noise(.04,1600,running ? .012 : .007,'highpass');
  }

  siren(on, vol) {
    if (!this.ctx) return;
    this.sirGain.gain.setTargetAtTime(on ? 0.055 * vol : 0, this.ctx.currentTime, 0.2);
  }

  // Short whoop when a star is gained
  sirenBlip() {
    if (!this.ctx) return;
    const t = this.ctx.currentTime;
    const o = this.ctx.createOscillator();
    const g = this.ctx.createGain();
    o.type = 'sine';
    o.frequency.setValueAtTime(500, t);
    o.frequency.exponentialRampToValueAtTime(1100, t + 0.28);
    g.gain.setValueAtTime(0.12, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.35);
    o.connect(g).connect(this.master);
    o.onended=()=>{o.disconnect();g.disconnect();};
    o.start(t);
    o.stop(t + 0.4);
  }

  noise(dur, freq, gain, type = 'lowpass') {
    if (!this.ctx || gain < 0.002) return;
    const t = this.ctx.currentTime;
    const src = this.ctx.createBufferSource();
    src.buffer = this.noiseBuf;
    src.playbackRate.value = 0.8 + Math.random() * 0.4;
    const f = this.ctx.createBiquadFilter();
    f.type = type;
    f.frequency.value = freq;
    const g = this.ctx.createGain();
    g.gain.setValueAtTime(gain, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + dur);
    src.connect(f).connect(g).connect(this.master);
    src.onended=()=>{src.disconnect();f.disconnect();g.disconnect();};
    src.start(t);
    src.stop(t + dur);
  }

  shot(kind, vol = 1) {
    if (kind === 'fist') return this.noise(0.09, 300, 0.1 * vol);
    if (kind === 'smg') return this.noise(0.07, 2400, 0.16 * vol, 'bandpass');
    return this.noise(0.13, 1600, 0.22 * vol, 'bandpass');
  }

  impact(mag) { this.noise(0.18, 260, 0.28 * Math.min(1, mag)); }

  explosion(vol = 1) {
    this.noise(0.9, 220, 0.5 * vol);
    if (!this.ctx) return;
    const t = this.ctx.currentTime;
    const o = this.ctx.createOscillator();
    const g = this.ctx.createGain();
    o.type = 'sine';
    o.frequency.setValueAtTime(120, t);
    o.frequency.exponentialRampToValueAtTime(30, t + 0.7);
    g.gain.setValueAtTime(0.4 * vol, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.8);
    o.connect(g).connect(this.master);
    o.onended=()=>{o.disconnect();g.disconnect();};
    o.start(t);
    o.stop(t + 0.85);
  }

  click() { this.noise(0.03, 3000, 0.08, 'highpass'); }
  // The indicators' relay: a dry tick as the lamps light, a softer tock as they go out
  blinker(lit) { this.noise(0.018, lit ? 2600 : 1700, lit ? 0.07 : 0.045, 'bandpass'); }

  notes(seq, type = 'sine', vol = 0.14) {
    if (!this.ctx) return;
    const t0 = this.ctx.currentTime;
    for (const [freq, at, dur] of seq) {
      const o = this.ctx.createOscillator();
      const g = this.ctx.createGain();
      o.type = type;
      o.frequency.value = freq;
      g.gain.setValueAtTime(0, t0 + at);
      g.gain.linearRampToValueAtTime(vol, t0 + at + 0.02);
      g.gain.exponentialRampToValueAtTime(0.001, t0 + at + dur);
      o.connect(g).connect(this.master);
      o.onended=()=>{o.disconnect();g.disconnect();};
      o.start(t0 + at);
      o.stop(t0 + at + dur + 0.05);
    }
  }

  ding() { this.notes([[880, 0, 0.3], [1320, 0.09, 0.4]]); }
  cash() { this.notes([[660, 0, 0.15], [880, 0.08, 0.15], [1100, 0.16, 0.3]]); }
  jingle() { this.notes([[523, 0, 0.2], [659, 0.12, 0.2], [784, 0.24, 0.2], [1046, 0.36, 0.5]], 'triangle', 0.16); }
  fail() { this.notes([[440, 0, 0.3], [349, 0.2, 0.3], [262, 0.4, 0.6]], 'triangle', 0.15); }
  wasted() { this.notes([[196, 0, 0.8], [185, 0.5, 1.2]], 'sawtooth', 0.1); }
}
