export const defaults = () => ({layers: [
  {name: 'Numbers', keys: [['1','2','3'],['4','5','6'],['7','8','9']]},
  {name: 'Letters', keys: [['a','b','c'],['d','e','f'],['g','h','i']]}
]});
export const screenDefaults = () => ({enabled:true, rotation:180, contrast:160,
  show_eyes:true, blink:true, header:'layer', custom_title:'CoryDora',
  idle_text:'ready', show_keypress:true});
export const modifiers = {ctrl:1,control:1,shift:2,alt:4,option:4,cmd:8,command:8,gui:8,win:8};
export const namedKeys = {
  enter:40,return:40,esc:41,escape:41,backspace:42,tab:43,space:44,
  minus:45,equal:46,left_bracket:47,right_bracket:48,backslash:49,
  semicolon:51,quote:52,grave:53,comma:54,period:55,slash:56,caps_lock:57,
  print_screen:70,scroll_lock:71,pause:72,insert:73,home:74,page_up:75,
  delete:76,end:77,page_down:78,right:79,left:80,down:81,up:82
};
export function parseAction(value) {
  if (typeof value !== 'string') throw Error('Each key must be a string.');
  if (value.toLowerCase() === 'none') return {modifiers:0,codes:[]};
  let mask = 0; const codes = [];
  for (const raw of value.split('+')) {
    const token = raw.trim(), name = token.toLowerCase(); let code;
    if (Object.hasOwn(modifiers,name)) { mask |= modifiers[name]; continue; }
    if (/^[a-z]$/.test(name)) { code = 4 + name.charCodeAt(0)-97; if (token !== name) mask |= 2; }
    else if (/^[0-9]$/.test(token)) code = token === '0' ? 39 : 30 + Number(token)-1;
    else if (Object.hasOwn(namedKeys,name)) code = namedKeys[name];
    else if (/^f([1-9]|1[0-2])$/.test(name)) code = 58 + Number(name.slice(1))-1;
    else throw Error(`Unknown key: ${token || '(empty)'}`);
    if (!codes.includes(code)) codes.push(code);
  }
  if (codes.length > 6) throw Error('A shortcut can contain at most six non-modifier keys.');
  return {modifiers:mask,codes};
}
export function validateKeymap(value) {
  if (!value || Array.isArray(value) || typeof value !== 'object' || !Array.isArray(value.layers) || value.layers.length < 1 || value.layers.length > 16)
    throw Error('Provide a layers array with 1 to 16 layers.');
  value.layers.forEach((layer,index) => {
    if (!layer || Array.isArray(layer) || typeof layer !== 'object') throw Error(`Layer ${index+1} must be an object.`);
    if (layer.name !== undefined && typeof layer.name !== 'string') throw Error('Layer names must be strings.');
    if (!Array.isArray(layer.keys) || layer.keys.length !== 3) throw Error(`Layer ${index+1} needs three rows.`);
    layer.keys.forEach(row => {
      if (!Array.isArray(row) || row.length !== 3) throw Error('Each row needs three keys.');
      row.forEach(parseAction);
    });
  });
  return structuredClone(value);
}
export function validateScreen(value) {
  if (!value || Array.isArray(value) || typeof value !== 'object') throw Error('Screen config must be an object.');
  const base = screenDefaults();
  for (const key of Object.keys(value)) if (!Object.hasOwn(base,key)) throw Error(`Unknown screen option: ${key}`);
  const result = {...base,...value};
  for (const key of ['enabled','show_eyes','blink','show_keypress']) if (typeof result[key] !== 'boolean') throw Error(`${key} must be true or false.`);
  if (!Number.isInteger(result.rotation) || ![0,180].includes(result.rotation)) throw Error('Rotation must be 0 or 180.');
  if (!Number.isInteger(result.contrast) || result.contrast < 16 || result.contrast > 255) throw Error('Brightness must be 16 to 255.');
  if (!['layer','custom'].includes(result.header)) throw Error('Header must be layer or custom.');
  for (const key of ['custom_title','idle_text']) if (typeof result[key] !== 'string' || result[key].length > 21 || /[^\x20-\x7e]/.test(result[key]))
    throw Error(`${key} needs at most 21 printable ASCII characters.`);
  return result;
}

// Dependency-free, uncompressed ZIP for the two small JSON configuration files.
export function zipFiles(files) {
  const encode = new TextEncoder(); const chunks = [], central = []; let offset = 0;
  const crc32 = bytes => { let crc = 0xffffffff; for (const byte of bytes) {crc ^= byte; for (let i=0;i<8;i++) crc = (crc>>>1) ^ ((crc&1) ? 0xedb88320 : 0);} return (crc^0xffffffff)>>>0; };
  const record = (size, fields) => {const data = new Uint8Array(size), view = new DataView(data.buffer); for (const [at,value,width] of fields) width===2 ? view.setUint16(at,value,true) : view.setUint32(at,value,true); return data;};
  for (const [name,text] of Object.entries(files)) {
    const filename = encode.encode(name), bytes = encode.encode(text), crc = crc32(bytes);
    const local = record(30,[[0,0x04034b50,4],[4,20,2],[6,0x800,2],[14,crc,4],[18,bytes.length,4],[22,bytes.length,4],[26,filename.length,2]]);
    const directory = record(46,[[0,0x02014b50,4],[4,20,2],[6,20,2],[8,0x800,2],[16,crc,4],[20,bytes.length,4],[24,bytes.length,4],[28,filename.length,2],[42,offset,4]]);
    chunks.push(local,filename,bytes); central.push(directory,filename); offset += local.length+filename.length+bytes.length;
  }
  const length = central.reduce((sum,item)=>sum+item.length,0);
  const end = record(22,[[0,0x06054b50,4],[8,Object.keys(files).length,2],[10,Object.keys(files).length,2],[12,length,4],[16,offset,4]]);
  const output = new Uint8Array(offset+length+end.length); let position=0;
  for (const item of [...chunks,...central,end]) {output.set(item,position); position+=item.length;}
  return output;
}
