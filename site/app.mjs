import {defaults,screenDefaults,parseAction,validateKeymap,validateScreen,namedKeys,zipFiles} from './model.mjs';
import {CoryDoraDriver,chooseDeviceDirectory,saveToDevice} from './device.mjs';
import * as sound from './sound.mjs';
const $ = id => document.getElementById(id);
const $$ = selector => [...document.querySelectorAll(selector)];
let keymap=defaults(), screen=screenDefaults(), layer=0, selected=0, invalid=false, activeTab='keys', happyUntil=0, lastKey='';
let connected=false, directory=null, busy=false, turn=0;
const hasSerial='serial' in navigator, hasDirectory='showDirectoryPicker' in window;
const driver=new CoryDoraDriver(()=>{connected=false;updateConnection();});
document.addEventListener('pointerdown',()=>{document.documentElement.dataset.input='pointer';});
document.addEventListener('keydown',()=>{document.documentElement.dataset.input='keyboard';});
setTimeout(()=>document.documentElement.classList.remove('intro'),1400);

function updateConnection(){
  const state=connected?'connected':hasSerial?'offline':'unsupported';
  $('device-chip').dataset.state=state;
  $('device-state').textContent={connected:'Connected',offline:'Not connected',unsupported:'Download only'}[state];
  $('device-chip').title=state==='unsupported'?'Live editing needs desktop Chrome or Edge':'';
  $('connect-device').querySelector('.label').textContent=connected?'Disconnect':'Connect';
  $('connect-device').dataset.tip=connected?'Disconnect':hasSerial?'Connect over USB':'Needs desktop Chrome or Edge';
  $('apply-device').disabled=!connected||busy||invalid;
  $('apply-device').dataset.tip=connected?'Apply live · until restart':'Connect first';
  $('connect-device').disabled=busy||!hasSerial;
  $('save-device').disabled=busy||invalid||!hasDirectory;
  $('save-device').dataset.tip=hasDirectory?'Save to CIRCUITPY · persistent':'Needs desktop Chrome or Edge';
  $('device-help').textContent=!hasSerial||!hasDirectory?'This browser can’t reach the pad. Download both files and copy them to CIRCUITPY, or use desktop Chrome or Edge over HTTPS.':connected?'Connected. Apply to try, Save to keep.':'';
}
try {const draft=JSON.parse(localStorage.getItem('corydora-draft')); if(draft){keymap=validateKeymap(draft.keymap);screen=validateScreen(draft.screen);}} catch { /* A bad or unavailable local draft leaves defaults intact. */ }
const presets={numbers:[['1','2','3'],['4','5','6'],['7','8','9']],letters:[['a','b','c'],['d','e','f'],['g','h','i']],shortcuts:[['cmd+c','cmd+v','cmd+x'],['cmd+z','cmd+shift+z','cmd+a'],['tab','enter','none']],navigation:[['home','up','end'],['left','none','right'],['page_up','down','page_down']]};
const actionAt=()=>keymap.layers[layer].keys[Math.floor(selected/3)][selected%3];

// Status is a transient toast; errors stay until the next message.
let toastTimer=0;
function status(message,error=false){const el=$('status');el.textContent=message;el.classList.toggle('error',error);el.classList.add('show');clearTimeout(toastTimer);if(!error)toastTimer=setTimeout(()=>el.classList.remove('show'),2600);}
function setInvalid(value){invalid=value;for(const id of ['download-all','download-keymap','download-screen'])$(id).disabled=value;updateConnection();}
function save(){try{localStorage.setItem('corydora-draft',JSON.stringify({keymap,screen}));}catch{status('Draft is in memory only. Browser storage is unavailable.');}}
function button(text,listener){const item=document.createElement('button');item.textContent=text;item.addEventListener('click',listener);return item;}

// Keycap legends: Mac-style glyphs for modifiers and common keys.
const glyphs={cmd:'⌘',command:'⌘',gui:'⌘',win:'⊞',ctrl:'⌃',control:'⌃',alt:'⌥',option:'⌥',shift:'⇧',enter:'↵',return:'↵',tab:'⇥',backspace:'⌫',delete:'⌦',esc:'esc',escape:'esc',space:'␣',up:'↑',down:'↓',left:'←',right:'→',page_up:'PgUp',page_down:'PgDn',home:'Home',end:'End',caps_lock:'⇪',minus:'-',equal:'=',comma:',',period:'.',slash:'/',backslash:'\\',semicolon:';',quote:'\'',grave:'`',left_bracket:'[',right_bracket:']'};
function legend(value){
  if(value.toLowerCase()==='none')return '';
  const parts=value.split('+').map(part=>part.trim()),mods=parts.length>1;
  return parts.map(part=>{const name=part.toLowerCase();if(glyphs[name])return glyphs[name];if(/^f\d+$/.test(name))return name.toUpperCase();return mods&&part.length===1?part.toUpperCase():part;}).join('');
}

function render(){
  const current=keymap.layers[layer],name=current.name||`Layer ${layer+1}`;
  $('preview-layer').textContent=`Layer ${layer+1}: ${name}`;
  const focusedKey=document.activeElement?.closest?.('.key')?Number(document.activeElement.dataset.index):-1;
  const focusedLayer=document.activeElement?.closest?.('#layer-tabs')?Number(document.activeElement.dataset.index):-1;
  const keys=current.keys.flat();
  $('key-grid').replaceChildren(...keys.map((value,index)=>{
    const text=legend(value),item=button(text,()=>pickKey(index));
    item.className=`key${text===''?' off':text.length>7?' xlong':text.length>3?' long':''}`;
    item.dataset.index=index;item.style.setProperty('--i',index);
    item.setAttribute('aria-label',`Key ${index+1}: ${value==='none'?'off':value}`);
    item.setAttribute('aria-pressed',String(index===selected));
    item.tabIndex=index===selected?0:-1;
    return item;
  }));
  if(focusedKey>=0)$('key-grid').children[focusedKey]?.focus();
  $('layer-tabs').replaceChildren(...keymap.layers.map((entry,index)=>{
    const item=button('',()=>pickLayer(index));
    const number=document.createElement('b');number.textContent=String(index+1);
    item.append(number,entry.name||'Untitled');item.dataset.index=index;
    item.setAttribute('aria-label',`Layer ${index+1}: ${entry.name||'Untitled'}`);
    item.setAttribute('aria-current',String(index===layer));
    return item;
  }));
  if(focusedLayer>=0)$('layer-tabs').children[focusedLayer]?.focus();
  $('knob-preview').style.setProperty('--turn',`${turn}deg`);
  if(document.activeElement!==$('layer-name'))$('layer-name').value=current.name||'';
  if(document.activeElement!==$('key-action')){$('key-action').value=actionAt();$('key-action').removeAttribute('aria-invalid');}
  $('selected-title').textContent=`Key ${selected+1} · ${name}`;
  $('move-earlier').disabled=layer===0;$('move-later').disabled=layer===keymap.layers.length-1;$('remove-layer').disabled=keymap.layers.length===1;$('add-layer').disabled=keymap.layers.length===16;
  $('screen-enabled').checked=screen.enabled;
  for(const radio of $$('input[name=screen-header]'))radio.checked=radio.value===screen.header;
  for(const radio of $$('input[name=screen-rotation]'))radio.checked=Number(radio.value)===screen.rotation;
  if(document.activeElement!==$('screen-title'))$('screen-title').value=screen.custom_title;
  if(document.activeElement!==$('screen-idle'))$('screen-idle').value=screen.idle_text;
  $('screen-contrast').value=screen.contrast;$('contrast-value').textContent=String(screen.contrast);
  $('screen-eyes').checked=screen.show_eyes;$('screen-blink').checked=screen.blink;$('screen-keypress').checked=screen.show_keypress;
  $('custom-title-field').hidden=screen.header!=='custom';
  const limit=screen.show_eyes?15:21;
  for(const [id,text] of [['title-count',screen.custom_title],['idle-count',screen.idle_text]]){$(id).textContent=`${text.length}/${limit}`;$(id).classList.toggle('over',text.length>limit);$(id).title=text.length>limit?'Clipped on the device':'';}
  $('oled-button').setAttribute('aria-current',String(activeTab==='screen'));
  if(activeTab==='json')refreshJson();renderOLED();
}
function pickKey(index){selected=index;lastKey=keymap.layers[layer].keys[Math.floor(index/3)][index%3];happyUntil=Date.now()+800;setInvalid(false);$('key-error').textContent='';$('key-action').removeAttribute('aria-invalid');if(activeTab!=='keys')selectTab('keys');render();}
function pickLayer(index,steps=index-layer){turn+=steps*36;layer=index;lastKey='';setInvalid(false);$('key-error').textContent='';render();}

// Arrow keys move between caps like a 3x3 grid (roving tabindex).
$('key-grid').addEventListener('keydown',event=>{
  const from=Number(event.target.dataset?.index);if(Number.isNaN(from))return;
  const step={ArrowLeft:-1,ArrowRight:1,ArrowUp:-3,ArrowDown:3}[event.key];
  let to=step===undefined?null:from+step;
  if(event.key==='Home')to=0;if(event.key==='End')to=8;
  if(to===null||to<0||to>8||(Math.abs(step)===1&&Math.floor(to/3)!==Math.floor(from/3)))return;
  event.preventDefault();const caps=$('key-grid').children;for(const cap of caps)cap.tabIndex=-1;caps[to].tabIndex=0;caps[to].focus();
});

function jsonKind(){return document.querySelector('input[name=json-kind]:checked').value;}
function refreshJson(){$('json-editor').value=JSON.stringify(jsonKind()==='screen'?screen:keymap,null,2);$('json-error').textContent='';}
function selectTab(name){activeTab=name;for(const tab of ['keys','screen','json']){const on=tab===name;$(`tab-${tab}`).setAttribute('aria-selected',String(on));$(`tab-${tab}`).tabIndex=on?0:-1;$(`panel-${tab}`).hidden=!on;}$('oled-button').setAttribute('aria-current',String(name==='screen'));if(name==='json')refreshJson();}
for(const name of ['keys','screen','json']){$(`tab-${name}`).addEventListener('click',()=>selectTab(name));$(`tab-${name}`).addEventListener('keydown',event=>{if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;event.preventDefault();const tabs=['keys','screen','json'],current=tabs.indexOf(name),index=event.key==='Home'?0:event.key==='End'?2:(current+(event.key==='ArrowRight'?1:2))%3;selectTab(tabs[index]);$(`tab-${tabs[index]}`).focus();});}
$('oled-button').addEventListener('click',()=>selectTab('screen'));

$('layer-name').addEventListener('input',event=>{keymap.layers[layer].name=event.target.value;save();render();});
function setKey(value){try{parseAction(value);keymap.layers[layer].keys[Math.floor(selected/3)][selected%3]=value;$('key-error').textContent='';$('key-action').removeAttribute('aria-invalid');setInvalid(false);save();render();}catch(error){$('key-error').textContent=error.message;$('key-action').setAttribute('aria-invalid','true');setInvalid(true);}}
$('key-action').addEventListener('input',event=>setKey(event.target.value));
$('key-action').addEventListener('change',()=>{if(!invalid)status(`Key ${selected+1} saved.`);});
for(const chip of $$('[data-fill]'))chip.addEventListener('click',()=>{$('key-action').value=chip.dataset.fill;setKey(chip.dataset.fill);status(`Key ${selected+1} → ${chip.dataset.fill}`);});
$('add-layer').addEventListener('click',()=>{if(keymap.layers.length>=16)return;keymap.layers.push({name:`Layer ${keymap.layers.length+1}`,keys:Array.from({length:3},()=>['none','none','none'])});layer=keymap.layers.length-1;setInvalid(false);save();selectTab('keys');render();$('layer-name').focus();$('layer-name').select();status(`Layer ${layer+1} added.`);});
$('remove-layer').addEventListener('click',()=>{if(keymap.layers.length===1)return;if(!confirm(`Remove the ${keymap.layers[layer].name || 'selected'} layer?`))return;keymap.layers.splice(layer,1);layer=Math.min(layer,keymap.layers.length-1);setInvalid(false);save();render();status('Layer removed.');});
function move(delta){const other=layer+delta;if(other<0||other>=keymap.layers.length)return;[keymap.layers[layer],keymap.layers[other]]=[keymap.layers[other],keymap.layers[layer]];layer=other;save();render();}
$('move-earlier').addEventListener('click',()=>move(-1));$('move-later').addEventListener('click',()=>move(1));
for(const chip of $$('[data-preset]'))chip.addEventListener('click',()=>{if(!confirm(`Replace all nine keys on this layer with ${chip.textContent}?`))return;keymap.layers[layer].keys=structuredClone(presets[chip.dataset.preset]);setInvalid(false);$('key-error').textContent='';save();render();status(`${chip.textContent} applied.`);});
$('knob-preview').addEventListener('click',()=>{sound.detent();pickLayer((layer+1)%keymap.layers.length,1);});

function setScreen(property,value,target){try{screen=validateScreen({...screen,[property]:value});setInvalid(false);target?.removeAttribute('aria-invalid');save();render();}catch(error){setInvalid(true);target?.setAttribute('aria-invalid','true');status(error.message,true);}}
const screenFields={'screen-enabled':['enabled','checked'],'screen-title':['custom_title','value'],'screen-idle':['idle_text','value'],'screen-contrast':['contrast','number'],'screen-eyes':['show_eyes','checked'],'screen-blink':['blink','checked'],'screen-keypress':['show_keypress','checked']};
for(const [id,[property,type]] of Object.entries(screenFields))$(id).addEventListener('input',event=>setScreen(property,type==='checked'?event.target.checked:type==='number'?Number(event.target.value):event.target.value,event.target));
for(const radio of $$('input[name=screen-header]'))radio.addEventListener('change',()=>setScreen('header',radio.value));
for(const radio of $$('input[name=screen-rotation]'))radio.addEventListener('change',()=>setScreen('rotation',Number(radio.value)));
$('preview-keypress').addEventListener('click',()=>{sound.press();setTimeout(sound.release,90);lastKey=actionAt();happyUntil=Date.now()+800;const cap=$('key-grid').children[selected];cap?.classList.add('tap');setTimeout(()=>cap?.classList.remove('tap'),140);renderOLED();});

function applyJson(){try{const data=JSON.parse($('json-editor').value);if(jsonKind()==='screen')screen=validateScreen(data);else{keymap=validateKeymap(data);layer=Math.min(layer,keymap.layers.length-1);}setInvalid(false);save();render();status('JSON applied.');return true;}catch(error){$('json-error').textContent=error.message;status('Invalid JSON. Your draft was kept.',true);return false;}}
$('apply-json').addEventListener('click',applyJson);for(const radio of $$('input[name=json-kind]'))radio.addEventListener('change',refreshJson);
$('json-editor').addEventListener('input',()=>{$('json-error').textContent='';});

// Menu: anchor under its button on wide screens, close after any choice.
const menu=$('more-menu');
menu.addEventListener('toggle',event=>{$('more-button').setAttribute('aria-expanded',String(event.newState==='open'));if(event.newState==='open'){if(matchMedia('(min-width:641px)').matches){const r=$('more-button').getBoundingClientRect();menu.style.top=`${r.bottom+8}px`;menu.style.right=`${innerWidth-r.right}px`;}else{menu.style.top='';menu.style.right='';}menu.querySelector('button:not(:disabled)')?.focus();}});
menu.addEventListener('keydown',event=>{const items=[...menu.querySelectorAll('button:not(:disabled)')],i=items.indexOf(document.activeElement);if(event.key==='ArrowDown'||event.key==='ArrowUp'){event.preventDefault();items[(i+(event.key==='ArrowDown'?1:items.length-1))%items.length]?.focus();}});
for(const item of menu.querySelectorAll('button'))item.addEventListener('click',()=>menu.hidePopover?.());
$('help').addEventListener('toggle',event=>{$('help-button').setAttribute('aria-expanded',String(event.newState==='open'));});

$('import-button').addEventListener('click',()=>$('import-file').click());
$('import-file').addEventListener('change',async event=>{const file=event.target.files[0];if(!file)return;try{if(file.size>256*1024)throw Error('Choose a configuration file smaller than 256 KB.');const data=JSON.parse(await file.text());if(data&&Object.hasOwn(data,'layers')){keymap=validateKeymap(data);layer=0;selectTab('keys');}else{screen=validateScreen(data);selectTab('screen');}setInvalid(false);save();render();status(`Imported ${file.name}.`);}catch(error){status(`Import failed: ${error.message}`,true);}event.target.value='';});
$('reset-button').addEventListener('click',()=>{if(!confirm('Replace your local key and screen drafts with the defaults?'))return;keymap=defaults();screen=screenDefaults();layer=selected=0;setInvalid(false);save();render();status('Defaults restored.');});
function ready(){if(invalid){status('Fix the highlighted field first.',true);return false;}return activeTab!=='json'||applyJson();}
function download(name,content,type){const url=URL.createObjectURL(new Blob([content],{type})),link=document.createElement('a');link.href=url;link.download=name;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);status(`Downloaded ${name}. Copy to CIRCUITPY.`);}
const json=value=>JSON.stringify(value,null,2)+'\n';
$('download-keymap').addEventListener('click',()=>{if(ready())download('keymap.json',json(keymap),'application/json');});
$('download-screen').addEventListener('click',()=>{if(ready())download('screen.json',json(screen),'application/json');});
$('download-all').addEventListener('click',()=>{if(ready())download('corydora-config.zip',zipFiles({'keymap.json':json(keymap),'screen.json':json(screen)}),'application/zip');});

// OLED preview mirrors firmware/circuitpython/oled_status.py: 128x32, eyes drawn 2x at x=94.
const eyePatterns={open:['.####.','######','#..###','#..###','######','######','######','######','######','.####.'],happy:['......','......','......','..##..','.####.','##..##','#....#','......','......','......'],blink:['......','......','......','......','......','......','#....#','.####.','......','......']};
const motion=window.matchMedia('(prefers-reduced-motion: reduce)');
function renderOLED(){const canvas=$('oled-preview'),ctx=canvas.getContext('2d');ctx.fillStyle='#000';ctx.fillRect(0,0,128,32);canvas.style.rotate=screen.rotation===0?'180deg':'0deg';if(!screen.enabled)return;const intensity=Math.round(120+135*screen.contrast/255);ctx.fillStyle=`rgb(${intensity},${intensity},${intensity})`;ctx.font='10px monospace';ctx.textBaseline='alphabetic';const width=screen.show_eyes?15:21,title=screen.header==='custom'?screen.custom_title:`${layer}: ${keymap.layers[layer].name || ''}`;ctx.fillText(title.slice(0,width),2,11);ctx.fillText((screen.show_keypress&&lastKey?lastKey:screen.idle_text).slice(0,width),2,27);if(screen.show_eyes){const now=Date.now(),mood=now<happyUntil?'happy':(!motion.matches&&screen.blink&&now%4000<160?'blink':'open');for(const start of [1,9])eyePatterns[mood].forEach((row,y)=>[...row].forEach((pixel,x)=>{if(pixel==='#')ctx.fillRect(94+(start+x)*2,4+(1+y)*2,2,2);}));}}
for(const name of ['a','A','0','cmd+c','cmd+v','ctrl+alt+delete','shift+tab','none',...Object.keys(namedKeys),...Array.from({length:12},(_,i)=>`f${i+1}`)]){const option=document.createElement('option');option.value=name;$('key-options').append(option);}

$('connect-device').addEventListener('click',async()=>{if(connected){await driver.disconnect();connected=false;updateConnection();status('Disconnected. Your draft is unchanged.');return;}busy=true;updateConnection();status('Choose the CoryDora data port.');try{const config=await driver.connect();keymap=validateKeymap(config.keymap);screen=validateScreen(config.screen);layer=Math.min(config.state?.layer||0,keymap.layers.length-1);connected=true;save();render();status('Connected. Loaded the pad’s current setup.');}catch(error){if(error.name==='NotFoundError')status('Connection cancelled.');else status(error.message,true);}finally{busy=false;updateConnection();}});
$('apply-device').addEventListener('click',async()=>{if(!ready())return;busy=true;updateConnection();status('Applying…');try{const result=await driver.apply(keymap,screen,layer);if(result.state?.screen_available===false&&screen.enabled)status('Keys applied live; the OLED is unavailable. Check the display libraries and wiring.',true);else status('Applied live. Save to keep after restart.');}catch(error){status(error.message,true);}finally{busy=false;updateConnection();}});
$('save-device').addEventListener('click',async()=>{if(!ready())return;busy=true;updateConnection();try{if(!directory)directory=await chooseDeviceDirectory();status('Saving to CIRCUITPY…');await saveToDevice(directory,keymap,screen);status('Saved to CIRCUITPY. Reconnect the pad to verify.');}catch(error){if(error.name==='AbortError')status('Save cancelled.');else{directory=null;status(error.message,true);}}finally{busy=false;updateConnection();}});

// Physical feel: caps travel down while held, with switch sounds on press and release.
let held=null;
function down(cap){if(held)return;held=cap;cap.classList.add('down');sound.press();}
function up(){if(!held)return;held.classList.remove('down');held=null;sound.release();}
$('key-grid').addEventListener('pointerdown',event=>{const cap=event.target.closest('.key');if(cap&&event.button===0)down(cap);});
for(const type of ['pointerup','pointercancel'])addEventListener(type,up);
$('key-grid').addEventListener('pointerleave',up);
$('key-grid').addEventListener('keydown',event=>{if((event.key==='Enter'||event.key===' ')&&!event.repeat&&event.target.closest('.key')){down(event.target);if(event.key==='Enter')setTimeout(up,90);}});
$('key-grid').addEventListener('keyup',event=>{if(event.key===' ')up();});
function renderSound(){const off=sound.isMuted(),toggle=$('sound-toggle');toggle.setAttribute('aria-pressed',String(!off));toggle.dataset.tip=off?'Sound off':'Sound on';toggle.querySelector('use').setAttribute('href',`icons.svg#sound-${off?'off':'on'}`);}
$('sound-toggle').addEventListener('click',()=>{sound.setMuted(!sound.isMuted());renderSound();if(!sound.isMuted())sound.detent();});
renderSound();
render();updateConnection();setInterval(()=>{if(!document.hidden)renderOLED();},120);
