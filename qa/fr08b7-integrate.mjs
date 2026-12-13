// Opt-in owner QA only. Never use held D samples as released learning audio.
import {mountBatch,readConfig,saveConfig} from "./fr08b6-player.mjs";
import {PILOT} from "./fr08b6-batch.mjs";
import {checkConfig} from "./fr08b5-inline-audio.mjs";
export function exactTarget(zh,py){return PILOT.find(t=>t.text===zh&&t.pinyin===py)?.targetId||null;}
export function installOwnerQA({app=document.getElementById("app"),mount=mountBatch,loadGoogle=loadGoogleScripts}={}){
 if(!app||new URLSearchParams(location.search).get("audioqa")!=="1")return null;
 if(globalThis.MIMI_FR08B7)return globalThis.MIMI_FR08B7;
 const el=(tag,text)=>{const n=document.createElement(tag);if(text)n.textContent=text;return n;};
 const panel=el("section"),controls=el("div"),close=el("button","Đóng nghe thử"),title=el("h3","Nghe thử riêng tư · Giọng D"),warning=el("p","QA nội bộ: chưa thẩm định phát âm độc lập, chưa phát hành học tập hoặc thương mại.");
 close.type="button";warning.className="muted";panel.dataset.fr08b7Panel="1";panel.setAttribute("aria-label","Kiểm thử âm thanh riêng tư");panel.append(title,warning,close);
 const form=el("details"),summary=el("summary","Cấu hình Google của thiết bị");form.append(summary);
 const inputs={};for(const [k,label,type] of [["clientId","Web OAuth Client ID","text"],["developerKey","Picker browser API key","password"],["appId","Project number","text"]]){
 const l=el("label",label),i=el("input");i.type=type;i.autocomplete="off";i.spellcheck=false;i.style.width="100%";inputs[k]=i;l.append(i);form.append(l);}
 const l=el("label"," Ghi nhớ cấu hình trên thiết bị riêng này"),remember=el("input");remember.type="checkbox";l.prepend(remember);form.append(l);
 const setup=el("button","Tải cấu hình Google"),forget=el("button","Xóa cấu hình đã nhớ"),msg=el("p");setup.type=forget.type="button";msg.setAttribute("role","status");form.append(setup,forget,msg);panel.append(form,controls);
 const qa=mount({host:controls,targets:PILOT});
 let active=null,loading=false,configGeneration=0,configured=false;
 function fill(){const saved=readConfig();if(saved?.origin===location.origin){for(const k of Object.keys(inputs))inputs[k].value=saved[k]||"";remember.checked=true;}else form.open=true;}
 fill();
 async function configure(){if(loading)return;loading=true;setup.disabled=true;const e=++configGeneration;
 try{const cfg=checkConfig({...Object.fromEntries(Object.entries(inputs).map(([k,i])=>[k,i.value.trim()])),origin:location.origin});
 await loadGoogle();if(e!==configGeneration)return;qa.setConfig(cfg);configured=true;try{saveConfig(cfg,remember.checked);}catch{}inputs.developerKey.value="";msg.textContent="Đã sẵn sàng. Kết nối Google để tìm các MP3 đã cấp quyền.";form.open=false;
 }catch{if(e===configGeneration){msg.textContent="Chưa tải được cấu hình Google. Kiểm tra lại ba thông tin.";form.open=true;}}
 finally{loading=false;setup.disabled=false;}}
 setup.onclick=configure;
 forget.onclick=()=>{configGeneration++;qa.disconnect();configured=false;try{saveConfig({},false);}catch{}for(const i of Object.values(inputs))i.value="";remember.checked=false;msg.textContent="Đã xóa cấu hình.";form.open=true;};
 remember.onchange=()=>{if(!remember.checked)try{saveConfig({},false);}catch{}};
 function detach(){qa.stopPlayback();panel.remove();active=null;}
 close.onclick=detach;
 function attach(host,id){if(!app.contains(host)||host.dataset.fr08b7Target!==id)return;
  qa.stopPlayback();panel.remove();active=host;qa.focusTarget(id);host.append(panel);
  // Public audio and private QA must never play simultaneously.
  try{if(typeof MIMI_BUILTIN_AUDIO!=="undefined")MIMI_BUILTIN_AUDIO.stop(false);}catch{}
  if(!configured&&remember.checked&&inputs.clientId.value&&inputs.developerKey.value&&inputs.appId.value)configure();
 }
 function scan(){if(active&&!app.contains(active))detach();
 for(const host of app.querySelectorAll("[data-fr08b7-target]")){if(host.querySelector("[data-fr08b7-open]"))continue;
 const id=host.dataset.fr08b7Target;if(!PILOT.some(t=>t.targetId===id))continue;
 const b=el("button","Nghe thử riêng tư (QA)");b.type="button";b.dataset.fr08b7Open="1";b.onclick=()=>attach(host,id);host.append(b);}}
 const observer=new MutationObserver(scan);observer.observe(app,{childList:true,subtree:true});scan();
 const stopOnPublic=e=>{if(e.target.closest("button[data-mp3-action]"))qa.stopPlayback();else if(panel.contains(e.target)&&e.target.closest("button")?.textContent==="Nghe kiểm thử"){try{if(typeof MIMI_BUILTIN_AUDIO!=="undefined")MIMI_BUILTIN_AUDIO.stop(false);}catch{}}};
 document.addEventListener("click",stopOnPublic,true);
 const api={marker(zh,py){const id=exactTarget(zh,py);return id?'<div data-fr08b7-target="'+id+'"></div>':"";},destroy(){configGeneration++;observer.disconnect();document.removeEventListener("click",stopOnPublic,true);detach();qa.destroy();delete globalThis.MIMI_FR08B7;}};
 globalThis.MIMI_FR08B7=api;return api;
}
let scripts;
function loadGoogleScripts(){if(scripts)return scripts;
 const script=src=>new Promise((resolve,reject)=>{const s=document.createElement("script");s.src=src;s.async=true;s.onload=resolve;s.onerror=()=>{s.remove();reject(Error("Google script unavailable"));};document.head.append(s);});
 scripts=Promise.all([globalThis.google?.accounts?.oauth2?Promise.resolve():script("https://accounts.google.com/gsi/client"),globalThis.gapi?Promise.resolve():script("https://apis.google.com/js/api.js")])
 .then(()=>globalThis.google?.picker?undefined:new Promise((resolve,reject)=>gapi.load("picker",{callback:resolve,onerror:reject,timeout:15000,ontimeout:reject})))
 .catch(e=>{scripts=null;throw e;});return scripts;
}
