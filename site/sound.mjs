// Switch and knob sounds, synthesised with Web Audio (no audio files).
// The AudioContext is created on the first user gesture, so nothing plays on load.
const KEY='corydora-sound';
let ctx=null, master=null, noise=null;
let muted=(()=>{try{return localStorage.getItem(KEY)==='off';}catch{return false;}})();

function audio(){
  if(muted)return null;
  if(!ctx){
    const Context=globalThis.AudioContext||globalThis.webkitAudioContext;if(!Context)return null;
    ctx=new Context();master=ctx.createGain();master.gain.value=.55;master.connect(ctx.destination);
    noise=ctx.createBuffer(1,Math.floor(ctx.sampleRate*.08),ctx.sampleRate);
    const data=noise.getChannelData(0);for(let i=0;i<data.length;i++)data[i]=Math.random()*2-1;
  }
  if(ctx.state==='suspended')ctx.resume();
  return ctx;
}
const vary=(value,amount=.07)=>value*(1+(Math.random()*2-1)*amount);

function burst(ac,{type='bandpass',freq,q=1,gain,decay,at=0}){
  const t=ac.currentTime+at,src=ac.createBufferSource(),filter=ac.createBiquadFilter(),amp=ac.createGain();
  src.buffer=noise;filter.type=type;filter.frequency.value=vary(freq);filter.Q.value=q;
  amp.gain.setValueAtTime(gain,t);amp.gain.exponentialRampToValueAtTime(.0001,t+decay);
  src.connect(filter).connect(amp).connect(master);src.start(t);src.stop(t+decay+.01);
}
function body(ac,{from,to,gain,decay}){
  const t=ac.currentTime,osc=ac.createOscillator(),amp=ac.createGain();
  osc.type='sine';osc.frequency.setValueAtTime(vary(from),t);osc.frequency.exponentialRampToValueAtTime(to,t+decay);
  amp.gain.setValueAtTime(gain,t);amp.gain.exponentialRampToValueAtTime(.0001,t+decay);
  osc.connect(amp).connect(master);osc.start(t);osc.stop(t+decay+.01);
}

// Bottom-out: a bright click plus a short low "thock" from the case.
export function press(){const ac=audio();if(!ac)return;burst(ac,{freq:2300,q:1.1,gain:.55,decay:.03});body(ac,{from:180,to:95,gain:.32,decay:.05});}
// Return stroke: lighter and higher.
export function release(){const ac=audio();if(!ac)return;burst(ac,{type:'highpass',freq:3200,q:.7,gain:.2,decay:.018});}
// Encoder detent: a tight tick.
export function detent(){const ac=audio();if(!ac)return;burst(ac,{freq:4200,q:5,gain:.4,decay:.012});burst(ac,{freq:2600,q:4,gain:.16,decay:.01,at:.028});}

export const isMuted=()=>muted;
export function setMuted(value){muted=value;try{localStorage.setItem(KEY,value?'off':'on');}catch{}if(value&&ctx)ctx.suspend();}
