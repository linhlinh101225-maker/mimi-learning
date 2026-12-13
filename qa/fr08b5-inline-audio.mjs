// FR-08B.5 QA only: target/hash binding supplied from a trusted manifest.
// The caller must not use this module as an approval or release decision.
import {createPrivateAudio,requestFileConsent} from "./fr08b4-private-audio.mjs";
export function checkConfig({clientId,developerKey,appId,origin}){
  if(!/^[0-9]+-[A-Za-z0-9_-]+\.apps\.googleusercontent\.com$/.test(clientId||"")||
     !/^[A-Za-z0-9_-]{25,100}$/.test(developerKey||"")||!/^\d{6,20}$/.test(appId||"")||
     !/^https:\/\/[a-z0-9.-]+$/i.test(origin||""))throw Error("Cấu hình Google Cloud chưa hợp lệ.");
  return {clientId,developerKey,appId,origin};
}
export function pickFile({picker,token,config,onPick,onCancel}){
  if(!token||!picker?.PickerBuilder)throw Error("Chưa có phiên Google Picker.");
  const view=new picker.DocsView(picker.ViewId.DOCS).setMimeTypes("audio/mpeg");
  const instance=new picker.PickerBuilder().addView(view).setOAuthToken(token)
    .setDeveloperKey(config.developerKey).setAppId(config.appId).setOrigin(config.origin)
    .setCallback(data=>{
      if(data.action===picker.Action.CANCEL){onCancel();return;}
      if(data.action!==picker.Action.PICKED)return;
      const docs=data[picker.Response.DOCUMENTS];
      if(!Array.isArray(docs)||docs.length!==1||!(/^[A-Za-z0-9_-]{10,200}$/.test(docs[0][picker.Document.ID]||""))){onCancel();return;}
      onPick(docs[0][picker.Document.ID]);
    }).build();
  instance.setVisible(true);return instance;
}
export function mountInlineQA({host,targets,transport=createPrivateAudio(),consent=requestFileConsent,getPicker=()=>globalThis.google?.picker,now=()=>Date.now(),origin=location.origin}){
  if(!host||!Array.isArray(targets)||!targets.length)throw Error("QA host/manifest unavailable");
  // Trusted caller supplies expected SHA and bytes. No Drive IDs in manifest.
  const manifest=new Map();
  for(const r of targets){
    if(!/^[a-z0-9-]{1,80}$/.test(r.targetId)||!r.text||!/^[a-f0-9]{64}$/.test(r.sha256)||!Number.isInteger(r.size)||r.size<1||r.size>2097152||manifest.has(r.targetId))throw Error("Invalid QA manifest");
    manifest.set(r.targetId,Object.freeze({...r}));
  }
  let token=null,config=null,epoch=0,ready=false,dialog=null,timer=null,expiry=0;
  const el=(tag,label)=>{const e=document.createElement(tag);if(label)e.textContent=label;return e;};
  const status=el("p","QA nội bộ · chưa thẩm định phát âm, chưa phát hành."),panel=el("section");
  panel.setAttribute("aria-label","MP3 riêng tư - kiểm thử");status.setAttribute("role","status");
  const audio=el("audio");audio.controls=true;audio.preload="none";audio.hidden=true;
  const select=el("select");select.setAttribute("aria-label","Nội dung kiểm thử");
  for(const r of manifest.values()){const o=el("option",r.text+" · "+(r.pinyin||""));o.value=r.targetId;select.append(o);}
  const connect=el("button","Kết nối Google"),choose=el("button","Chọn MP3 từ Drive"),play=el("button","Phát MP3"),logoutButton=el("button","Ngắt kết nối");
  for(const b of [connect,choose,play,logoutButton])b.type="button";
  choose.disabled=true;play.disabled=true;logoutButton.disabled=true;connect.disabled=true;
  function resetMedia(){audio.pause();audio.removeAttribute("src");audio.load();audio.hidden=true;transport.clearMedia();}
  function disconnect(message="Đã ngắt kết nối."){
    epoch++;if(timer!==null){clearTimeout(timer);timer=null;}try{dialog?.setVisible(false);}catch{}dialog=null;resetMedia();transport.logout();token=null;expiry=0;ready=false;select.disabled=false;choose.disabled=true;play.disabled=true;logoutButton.disabled=true;connect.disabled=!config;status.textContent=message;
  }
  function setConfig(input){disconnect();config=null;connect.disabled=true;config=checkConfig({...input,origin});connect.disabled=false;status.textContent="Đã có cấu hình. Bấm Kết nối Google để cấp quyền từng tệp.";}
  connect.onclick=()=>{
    if(!config)return;
    disconnect();connect.disabled=true;select.disabled=true;const e=epoch;
    timer=setTimeout(()=>{if(e===epoch)disconnect("Phiên cấp quyền chưa hoàn thành.");},120000);
    try{consent(config.clientId,transport,(err,access,lifetime)=>{
      if(e!==epoch)return;
      if(timer!==null){clearTimeout(timer);timer=null;}select.disabled=false;
      if(err||!access){disconnect("Không xác thực được Google.");return;}
      token=access;expiry=now()+Math.max(0,Math.min(Number(lifetime)||0,3600)-30)*1000;
      if(expiry<=now()){disconnect("Phiên Google không hợp lệ.");return;}
      timer=setTimeout(()=>disconnect("Phiên Google đã hết hạn."),expiry-now());
      choose.disabled=false;logoutButton.disabled=false;status.textContent="Đã kết nối. Chọn đúng MP3 đã lưu trong kho QA.";
    },()=>e===epoch);}catch{disconnect("Không thể mở xác thực Google.");}
  };
  select.onchange=()=>{epoch++;ready=false;resetMedia();play.disabled=true;try{dialog?.setVisible(false);}catch{}dialog=null;status.textContent="Chọn MP3 tương ứng với nội dung này.";};
  choose.onclick=()=>{
    if(!token||now()>=expiry){disconnect("Phiên Google đã hết hạn.");return;}
    ready=false;play.disabled=true;resetMedia();const e=++epoch,r=manifest.get(select.value);
    try{dialog=pickFile({picker:getPicker(),token,config,onPick:fileId=>{
      if(e!==epoch||!token||now()>=expiry)return;
      try{transport.select({targetId:r.targetId,fileId,sha256:r.sha256,size:r.size});ready=true;play.disabled=false;status.textContent="Đã chọn. Bấm Phát để kiểm tra tệp và nghe.";}
      catch{status.textContent="Không thể xác nhận tệp đã chọn.";}
    },onCancel:()=>{if(e===epoch)status.textContent="Đã hủy chọn tệp.";}});}
    catch{status.textContent="Không mở được Google Picker.";}
  };
  play.onclick=async()=>{
    if(!ready||!token||now()>=expiry){disconnect("Phiên Google đã hết hạn hoặc chưa chọn tệp.");return;}
    const e=++epoch;resetMedia();play.disabled=true;status.textContent="Đang xác minh MP3…";
    try{const url=await transport.load(select.value);if(e!==epoch||!token||now()>=expiry)return;
      audio.src=url;audio.hidden=false;status.textContent="Đã xác minh tệp. Nếu trình duyệt chặn tự phát, bấm nút Play trên trình phát.";
      try{await audio.play();if(e===epoch)status.textContent="Đang phát MP3 kiểm thử.";}catch{}
    }catch{if(e===epoch){resetMedia();status.textContent="Tệp không khớp hoặc quyền truy cập không hợp lệ. Chọn lại đúng MP3.";ready=false;}}
    finally{if(e===epoch)play.disabled=!ready;}
  };
  logoutButton.onclick=()=>disconnect();
  audio.onended=()=>{if(token)status.textContent="Đã phát xong bản kiểm thử."};
  const visibility=()=>{if(!document.hidden&&token&&now()>=expiry)disconnect("Phiên Google đã hết hạn.");};
  const leave=()=>disconnect("Đã khóa khi rời trang.");
  document.addEventListener("visibilitychange",visibility);window.addEventListener("pagehide",leave);
  panel.append(status,select,connect,choose,play,logoutButton,audio);host.append(panel);
  return {setConfig,disconnect,destroy(){disconnect();document.removeEventListener("visibilitychange",visibility);window.removeEventListener("pagehide",leave);panel.remove();}};
}
