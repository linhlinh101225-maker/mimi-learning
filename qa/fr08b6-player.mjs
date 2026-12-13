import {createPrivateAudio,requestFileConsent} from "./fr08b4-private-audio.mjs";
import {checkConfig} from "./fr08b5-inline-audio.mjs";
import {PILOT,discover,openBatchPicker} from "./fr08b6-batch.mjs";
const KEY="mimi.qa.fr08b6.browser-config.v1";
export function mountBatch({host,targets=PILOT,transport=createPrivateAudio(),consent=requestFileConsent,find=discover,picker=()=>globalThis.google?.picker,now=()=>Date.now(),origin=location.origin}){
 const el=(tag,text)=>{const n=document.createElement(tag);if(text)n.textContent=text;return n;};
 const status=el("p","Chưa kết nối Google."),connect=el("button","Kết nối Google"),choose=el("button","Cấp quyền cho các MP3"),refresh=el("button","Tìm lại MP3 đã cấp quyền"),logout=el("button","Ngắt kết nối"),list=el("div"),audio=el("audio");
 status.setAttribute("role","status");audio.controls=true;audio.preload="none";audio.hidden=true;
 let cfg=null,token=null,expiry=0,timer=null,epoch=0,abort=null,dialog=null,bindings=new Map(),busy=false,mediaPending=false;
 const buttons=new Map(),rows=new Map();for(const t of targets){const r=el("section"),p=el("p",t.text+" · "+t.pinyin),b=el("button","Nghe kiểm thử");b.type="button";b.disabled=true;b.onclick=()=>play(t.targetId);buttons.set(t.targetId,b);rows.set(t.targetId,r);r.append(p,b);list.append(r);}
 for(const b of [connect,choose,refresh,logout])b.type="button";
 function live(){return !!token&&now()<expiry;}
 function sync(){connect.disabled=!cfg||!!token||busy;choose.disabled=!live()||busy;refresh.disabled=!live()||busy;logout.disabled=!token&&!busy;for(const [id,b] of buttons)b.disabled=!live()||busy||!bindings.has(id);}
 function clearAudio(){audio.pause();audio.removeAttribute("src");audio.load();audio.hidden=true;transport.clearMedia();}
 function disconnect(message="Đã ngắt kết nối."){
  epoch++;if(timer!==null)clearTimeout(timer);timer=null;abort?.abort();abort=null;try{dialog?.setVisible(false);}catch{}dialog=null;clearAudio();transport.logout();token=null;expiry=0;busy=false;mediaPending=false;bindings.clear();status.textContent=message;sync();
 }
 function setConfig(input){disconnect();cfg=null;sync();cfg=checkConfig({...input,origin});status.textContent="Đã có cấu hình. Bấm Kết nối Google.";sync();}
 async function scan(){
  if(!live()){disconnect("Cần kết nối lại Google.");return;}
  const e=++epoch;abort?.abort();abort=new AbortController();clearAudio();busy=true;bindings.clear();sync();status.textContent="Đang tìm các MP3 đã cấp quyền…";
  try{const m=await find({token,targets,signal:abort.signal});if(e!==epoch)return;if(!live()){disconnect("Phiên Google hết hạn.");return;}
   for(const [id,b] of m){transport.select(b);bindings.set(id,b);}
   status.textContent="Đã tự liên kết "+bindings.size+"/"+targets.length+" MP3. "+(bindings.size<targets.length?"Cấp quyền cho các tệp còn thiếu rồi tìm lại.":"Bấm nghe từng câu, không cần chọn lại tệp.");
  }catch{if(e===epoch)status.textContent="Không tìm được tệp đã cấp quyền. Hãy thử lại hoặc kết nối lại Google.";}
  finally{if(e===epoch){busy=false;sync();}}
 }
 connect.onclick=()=>{if(!cfg)return;disconnect();busy=true;sync();const e=epoch;status.textContent="Đang xác thực Google…";timer=setTimeout(()=>{if(e===epoch)disconnect("Chưa hoàn thành xác thực.");},120000);
  try{consent(cfg.clientId,transport,(err,access,lifetime)=>{if(e!==epoch)return;if(timer!==null)clearTimeout(timer);timer=null;
   if(err||!access){disconnect("Không xác thực được.");return;}
   token=access;expiry=now()+Math.max(0,Math.min(Number(lifetime)||0,3600)-30)*1000;
   if(!live()){disconnect("Phiên Google không hợp lệ.");return;}timer=setTimeout(()=>disconnect("Phiên Google hết hạn."),expiry-now());busy=false;scan();
  },()=>e===epoch);}catch{disconnect("Không mở được xác thực.");}
 };
 choose.onclick=()=>{if(!live())return;clearAudio();const e=++epoch;busy=true;sync();
  try{dialog=openBatchPicker({picker:picker(),token,config:cfg,onPicked:()=>{if(e===epoch)scan();},onCancel:()=>{if(e===epoch){busy=false;sync();status.textContent="Đã hủy chọn.";}}});}
  catch{busy=false;sync();status.textContent="Không mở được Picker.";}
 };
 refresh.onclick=scan;logout.onclick=()=>disconnect();
 async function play(id){if(!live()||busy||!bindings.has(id))return;const e=++epoch;clearAudio();busy=true;mediaPending=true;sync();status.textContent="Đang kiểm tra checksum…";
  try{const url=await transport.load(id);if(e!==epoch)return;if(!live()){disconnect("Phiên Google hết hạn.");return;}
   audio.src=url;audio.hidden=false;status.textContent="Đã xác minh MP3. Bấm Play nếu trình duyệt chưa tự phát.";
   try{await audio.play();if(e===epoch)status.textContent="Đang phát bản kiểm thử.";}catch{}
  }catch{if(e===epoch){clearAudio();bindings.delete(id);status.textContent="Tệp không khớp hoặc hết quyền. Tìm lại MP3.";}}
  finally{if(e===epoch){busy=false;mediaPending=false;sync();}}
 }
 audio.onended=()=>{if(live())status.textContent="Đã phát xong bản kiểm thử.";};
 const leave=()=>disconnect("Đã khóa khi rời trang."),visible=()=>{if(!document.hidden&&token&&!live())leave();};
 window.addEventListener("pagehide",leave);document.addEventListener("visibilitychange",visible);
 host.append(status,connect,choose,refresh,logout,list,audio);sync();
 function stopPlayback(){if(mediaPending){epoch++;mediaPending=false;busy=false;}clearAudio();sync();}
 function focusTarget(id){if(!rows.has(id))throw Error("Unknown pilot target");stopPlayback();for(const [key,row] of rows)row.hidden=key!==id;}
 return {setConfig,disconnect,stopPlayback,focusTarget,destroy(){disconnect();window.removeEventListener("pagehide",leave);document.removeEventListener("visibilitychange",visible);host.replaceChildren();}};
}
// Explicit opt-in only. Restricted browser configuration, NOT OAuth tokens or client secrets.
export function readConfig(storage=localStorage){try{return JSON.parse(storage.getItem(KEY)||"null");}catch{return null;}}
export function saveConfig(input,remember,storage=localStorage){if(!remember){storage.removeItem(KEY);return;}const c=checkConfig(input);storage.setItem(KEY,JSON.stringify({clientId:c.clientId,developerKey:c.developerKey,appId:c.appId,origin:c.origin}));}
