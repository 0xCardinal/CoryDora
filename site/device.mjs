import {validateKeymap,validateScreen} from './model.mjs';
export class CoryDoraDriver {
  constructor(onDisconnect=()=>{}){this.onDisconnect=onDisconnect;this.port=null;this.pending=new Map();this.sequence=0;this.buffer='';}
  async connect(){
    if(!globalThis.navigator?.serial)throw Error('Live connection requires a browser with Web Serial, such as desktop Chrome or Edge.');
    this.port=await navigator.serial.requestPort({filters:[{usbVendorId:0x2e8a},{usbVendorId:0x239a}]});
    try{
      await this.port.open({baudRate:115200});
      if(this.port.setSignals)await this.port.setSignals({dataTerminalReady:true});
      this.writer=this.port.writable.getWriter();this.reader=this.port.readable.getReader();this.readTask=this.readLoop();
      const hello=await this.request('hello');
      if(hello.device!=='corydora'||hello.protocol!==1)throw Error('This port is not running the supported CoryDora application.');
      return await this.request('get_config');
    }catch(error){await this.disconnect();if(error.name==='NotFoundError')throw error;throw Error(`${error.message} If two ports appear, select the data port. Install the current firmware and reconnect the pad first.`);}
  }
  async request(op,values={}){
    if(!this.writer)throw Error('Connect the macropad first.');
    const id=++this.sequence;
    const response=new Promise((resolve,reject)=>{const timer=setTimeout(()=>{this.pending.delete(id);reject(Error('The device did not respond.'));},5000);this.pending.set(id,{resolve,reject,timer});});
    // Attach a handler before awaiting the write so early disconnects cannot leak a rejection.
    response.catch(()=>{});
    try{await this.writer.write(new TextEncoder().encode(JSON.stringify({id,op,...values})+'\n'));}
    catch(error){const entry=this.pending.get(id);if(entry){clearTimeout(entry.timer);this.pending.delete(id);entry.reject(error);}}
    return response;
  }
  async readLoop(){
    const decoder=new TextDecoder();
    try{while(this.reader){const {value,done}=await this.reader.read();if(done)break;this.buffer+=decoder.decode(value,{stream:true});if(this.buffer.length>32768)throw Error('Device response is too large.');let end;while((end=this.buffer.indexOf('\n'))>=0){const line=this.buffer.slice(0,end);this.buffer=this.buffer.slice(end+1);this.acceptLine(line);}}}
    catch(error){this.lastError=error.message;}
    finally{if(this.reader){this.reader.releaseLock();this.reader=null;}this.rejectPending('Device disconnected.');this.onDisconnect();}
  }
  acceptLine(line){let message;try{message=JSON.parse(line);}catch{return;}const entry=this.pending.get(message.id);if(!entry)return;clearTimeout(entry.timer);this.pending.delete(message.id);message.ok?entry.resolve(message.result):entry.reject(Error(message.error||'Device rejected the configuration.'));}
  rejectPending(reason){for(const entry of this.pending.values()){clearTimeout(entry.timer);entry.reject(Error(reason));}this.pending.clear();}
  async disconnect(){this.rejectPending('Device disconnected.');if(this.reader){try{await this.reader.cancel();await this.readTask;}catch{}}if(this.writer){try{this.writer.releaseLock();}catch{}this.writer=null;}if(this.port){try{await this.port.close();}catch{}this.port=null;}this.buffer='';}
  async apply(keymap,screen,layer){validateKeymap(keymap);validateScreen(screen);return this.request('apply',{keymap,screen,layer});}
}

export async function chooseDeviceDirectory(){
  if(!globalThis.showDirectoryPicker)throw Error('Direct saving needs a browser with directory access, such as desktop Chrome or Edge. You can download the JSON files instead.');
  const directory=await showDirectoryPicker({id:'corydora-drive',mode:'readwrite'});
  if(directory.name.toUpperCase()!=='CIRCUITPY')throw Error('Select the CIRCUITPY drive itself, not the extracted download folder.');
  let marker;
  try{marker=JSON.parse(await (await (await directory.getFileHandle('device.json')).getFile()).text());const boot=await(await(await directory.getFileHandle('boot_out.txt')).getFile()).text();if(!boot.includes('CircuitPython'))throw Error('No CircuitPython boot log');}
  catch{throw Error('Choose the root of CIRCUITPY after installing this fork’s application bundle. Its device.json marker was not found.');}
  if(marker.device!=='corydora'||marker.config_protocol!==1)throw Error('This folder is not a supported CoryDora drive.');
  return directory;
}
export async function saveToDevice(directory,keymap,screen){
  validateKeymap(keymap);validateScreen(screen);
  // Read both originals before changing either file. The caller retains this backup locally.
  const originals={};
  for(const name of ['keymap.json','screen.json']){try{originals[name]=await(await(await directory.getFileHandle(name)).getFile()).text();}catch(error){if(error.name!=='NotFoundError')throw error;originals[name]=null;}}
  try{localStorage.setItem('corydora-device-backup',JSON.stringify({savedAt:new Date().toISOString(),files:originals}));}catch{/* The browser may disallow storage; source files are also returned. */}
  for(const [name,value] of [['keymap.json',keymap],['screen.json',screen]]){
    const file=await directory.getFileHandle(name,{create:true});const writer=await file.createWritable();
    try{await writer.write(JSON.stringify(value,null,2)+'\n');await writer.close();}
    catch(error){try{await writer.abort();}catch{}throw Error(`Could not finish saving ${name}: ${error.message}. Reconnect the pad and retry; the two-file update may be incomplete.`);}
  }
  return originals;
}
