/* 02G.3: source-scoped preview additions; HTML5 playback unchanged. */
const MIMI_BUILTIN_AUDIO=(()=>{
"use strict";
const cards=new Map(),targets=new Map(),voices=["zf_001","zm_009"];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const testPath="audio/diagnostic/playback-test.mp3?v=1c3d43f";
let player=null,seq=0,statusNode=null,watch=null,deviceUtterance=null;
function init(data,units){
  cards.clear();targets.clear();
  for(const [route,d] of Object.entries(data))d.items.forEach((w,i)=>{
    const id=route+"-"+String(i+1).padStart(3,"0");cards.set(w,id);
    targets.set(id+"-word",{route,kind:"word",text:w[0],pinyin:w[1]});
    targets.set(id+"-example",{route,kind:"example",text:w[5],pinyin:null});
  });
  for(const [route,list] of Object.entries(units))list.forEach((u,j)=>targets.set("unit-"+route+"-"+String(j+1).padStart(3,"0"),{route,kind:"unit",index:j,text:u[2][u[3]],pinyin:null}));
  if(typeof MIMI_FR08B8_OFFICE!=="undefined")for(const t of MIMI_FR08B8_OFFICE){if(!/^office-supp-\d{3}$/.test(t.id)||targets.has(t.id)||!t.text||!t.pinyin)throw Error("Invalid supplemental target");targets.set(t.id,{route:"office",kind:"supplement",text:t.text,pinyin:t.pinyin});}
}
// FR08B.8: separate explicit static delivery allowlist, never inherited from a held ledger.
const normalizeReading=s=>String(s||"").normalize("NFC").toLowerCase().replace(/\s+/g,"");
function direct(id){
 const t=targets.get(id),e=typeof MIMI_FR08B8_DIRECT==="undefined"?null:MIMI_FR08B8_DIRECT.entries?.[id];
 if(!t||!e||e.text!==t.text||(t.pinyin!==null&&e.pinyin!==t.pinyin)||e.path!=="audio/approved/"+id+".mp3"||!/^[a-f0-9]{64}$/.test(e.sha256||"")||e.rightsCleared!==true||e.independentReview!==true||e.learningApproved!==true||e.commercialApproved!==false||!Array.isArray(e.reviewerEvidence)||e.reviewerEvidence.length<2||new Set(e.reviewerEvidence).size!==e.reviewerEvidence.length||!e.reviewerEvidence.every(x=>typeof x==="string"&&x.trim())||typeof e.rightsEvidence!=="string"||!e.rightsEvidence.trim()||typeof e.credit!=="string"||!e.credit.trim())return null;
 return e;
}
function approved(id,voice){
  const t=targets.get(id);if(!t||!voices.includes(voice))return null;
  const key=id+"-"+voice;
  // Existing HSK registry and existing approval policy are unchanged.
  // Office and exercise registries remain empty until equivalent documented approvals.
  if(t.kind==="unit"||!["h1","h2"].includes(t.route))return null;
  const e=typeof MIMI_HSK_AUDIO_RELEASE==="undefined"?null:MIMI_HSK_AUDIO_RELEASE.entries?.[key];
  return e&&e.reviewed===true&&e.rightsCleared===true&&e.text===t.text&&(t.kind!=="word"||e.pinyin===t.pinyin)&&e.path==="audio/hsk/"+key+".mp3"&&/^[a-f0-9]{64}$/.test(e.sha256||"")?e:null;
}
function preview(id,recording){
  const t=targets.get(id),r=typeof MIMI_AUDIO_PREVIEW==="undefined"?null:MIMI_AUDIO_PREVIEW.entries?.[id]?.find(x=>x.id===recording);
  if(!t||!r||r.learningPreview!==true||r.automaticPassed!==true||r.commercialApproved!==false||r.independentReview!==false||r.text!==t.text||(t.kind==="word"&&r.pinyin!==t.pinyin)||!/^[a-f0-9]{64}$/.test(r.sha256||""))return null;
  const aishell=r.source==="AISHELL-3"&&r.license==="Apache-2.0"&&/^SSB[0-9]{8}$/.test(r.id)&&r.path==="audio/preview/aishell3/"+r.id+".mp3";
  const shtooka=t.kind==="word"&&/^h[12]-[0-9]{3}-word$/.test(id)&&r.source==="Shtooka / audio-cmn"&&r.license==="CC-BY-SA-3.0-US"&&r.speaker==="Yue Tan"&&r.sourceCommit==="f759a0f18f27690742957619e1248ed91e9b3f2c"&&/^[a-f0-9]{40}$/.test(r.sourceBlob||"")&&r.id==="YT-"+id&&r.path==="audio/preview/shtooka/"+id+".mp3"&&["both_text_references_match","cedict_match_known_neutral_variant"].includes(r.readingScreen);
  const shared=r.sourceTargetId?MIMI_AUDIO_PREVIEW.entries?.[r.sourceTargetId]?.find(x=>x.source==="Shtooka / audio-cmn"&&x.sourceBlob===r.sourceBlob&&x.sha256===r.sha256&&x.path===r.path&&x.text===r.sourceText&&x.learningPreview===true&&x.automaticPassed===true&&x.commercialApproved===false):null;
  const phrase=r.phrasePreview===true&&r.intonationCertified===false&&r.readingScreen==="whole_phrase_dual_asr"&&r.source==="Shtooka / audio-cmn"&&r.speaker==="Yue Tan"&&r.license==="CC-BY-SA-3.0-US"&&r.sourceCommit==="f759a0f18f27690742957619e1248ed91e9b3f2c"&&/^[a-f0-9]{40}$/.test(r.sourceBlob||"")&&r.id==="YTP-"+id&&(t.kind!=="word"||t.route==="office")&&t.text.trim().replace(/[。！!]+$/,"")===r.sourceText&&r.sourcePath==="64k/hsk/cmn-"+r.sourceText+".mp3"&&(r.sourceTargetId?!!shared:r.path==="audio/preview/shtooka/phrase/"+id+".mp3");
  const nativeLicenses=["CC0-1.0","CC-BY-4.0","CC-BY-SA-4.0","CC-BY-3.0","CC-BY-SA-3.0"];
  const native=t.kind==="word"&&/^(h1|h2|office)-[0-9]{3}-word$/.test(id)&&r.source==="Lingua Libre / Wikimedia Commons"&&nativeLicenses.includes(r.license)&&r.id==="LL-"+id&&r.path==="audio/preview/lingua-libre/"+id+".mp3"&&r.readingScreen==="exact_pinyin_dual_asr"&&r.toneCertified===false&&/^[a-f0-9]{64}$/.test(r.sourceSha256||"")&&/^[a-f0-9]{40}$/.test(r.sourceSha1||"")&&typeof r.artist==="string"&&r.artist.trim()&&typeof r.sourcePage==="string"&&r.sourcePage.startsWith("https://commons.wikimedia.org/wiki/File:")&&typeof r.licenseUrl==="string"&&/^https?:\/\/creativecommons\.org\//.test(r.licenseUrl);
  const rc3=r.source==="Wikimedia Commons RC3"&&nativeLicenses.includes(r.license)&&r.id==="WC3-"+id&&r.path==="audio/preview/commons-rc3/"+id+".mp3"&&r.readingScreen===(t.kind==="word"?"exact_pinyin_dual_asr":"whole_phrase_dual_asr")&&r.toneCertified===false&&r.sourceText===t.text.trim().replace(/[。！？!?]+$/,"")&&["lingua-libre","commons-pinyin"].includes(r.sourceType)&&(r.sourceType==="lingua-libre"||t.kind==="word")&&/^[a-f0-9]{64}$/.test(r.sourceSha256||"")&&/^[a-f0-9]{40}$/.test(r.sourceSha1||"")&&typeof r.artist==="string"&&r.artist.trim()&&typeof r.sourcePage==="string"&&r.sourcePage.startsWith("https://commons.wikimedia.org/wiki/File:")&&typeof r.licenseUrl==="string"&&/^https?:\/\/creativecommons\.org\//.test(r.licenseUrl);
  const fr08a=id==="h1-007-word"&&t.kind==="word"&&t.text==="好"&&t.pinyin==="hǎo"&&r.id==="FR08A-h1-007-word"&&r.source==="Shtooka Project / Wikimedia Commons"&&r.license==="CC-BY-2.0-FR"&&r.licenseUrl==="https://creativecommons.org/licenses/by/2.0/fr/deed.en"&&r.artist==="Wei Gao, Vion Nicolas"&&r.credit==="The Shtooka Project"&&r.sourceTitle==="File:Zh-hǎo.ogg"&&r.sourcePage==="https://commons.wikimedia.org/wiki/File:Zh-h%C7%8Eo.ogg"&&r.sourceSha256==="d490fdc48559f2f374622cf1caecfccae38d5968ace53391db5866d589a4fcc3"&&r.sha256==="998a8ff7a36d0aa341858a919a7cbf90b38f0152a889df04c4ed0047a6bdd3bb"&&r.path==="audio/preview/fr08a-native/h1-007-word.mp3"&&r.readingScreen==="explicit_source_reading_dual_asr"&&r.toneCertified===false;
  return aishell||shtooka||phrase||native||rc3||fr08a?r:null;
}
function setStatus(node,msg){if(node)node.textContent=msg;}
function clearWatch(){if(watch!==null){clearTimeout(watch);watch=null;}}
function stop(notify=true){
  seq++;clearWatch();
  if(deviceUtterance){try{globalThis.speechSynthesis.cancel();}catch(e){}deviceUtterance=null;}
  if(player){try{player.pause();player.removeAttribute("src");player.load();}catch(e){}player=null;}
  if(notify)setStatus(statusNode,"Đã dừng.");
  statusNode=null;
}
// Optional personal practice only; never a recording, never counts toward MP3 coverage.
function localMandarin(){
 try{
   if(typeof globalThis.SpeechSynthesisUtterance!=="function"||!globalThis.speechSynthesis)return null;
   return globalThis.speechSynthesis.getVoices().find(v=>v.localService===true&&/^(?:zh-(?:CN|Hans(?:-CN)?)|cmn(?:-Hans)?-CN)$/i.test(v.lang))||null;
 }catch(e){return null;}
}
function speakDevice(t,p,status){
 const voice=localMandarin();
 stop(false);
 if(!voice){setStatus(status,"Thiết bị chưa cung cấp giọng Quan thoại cục bộ phù hợp. Không tự đổi sang giọng khác hoặc dịch vụ trực tuyến.");return;}
 statusNode=status;const token=seq;
 try{
  const u=new SpeechSynthesisUtterance(t.text);
  deviceUtterance=u;u.voice=voice;u.lang=voice.lang;u.rate=p.querySelector(".mp3-rate")?.value==="0.75"?0.75:1;
  u.onstart=()=>{if(token===seq){clearWatch();setStatus(status,"Đang đọc bằng giọng thiết bị · chưa thẩm định.");}};
  u.onend=()=>{if(token===seq){clearWatch();deviceUtterance=null;setStatus(status,"Đã đọc xong bằng giọng thiết bị.");}};
  u.onerror=()=>{if(token===seq){clearWatch();deviceUtterance=null;setStatus(status,"Giọng thiết bị không đọc được câu này.");}};
  setStatus(status,"Đang khởi động giọng thiết bị…");
  watch=setTimeout(()=>{if(token===seq){stop(false);setStatus(status,"Giọng thiết bị không bắt đầu đọc. Vẫn chưa có bản thu MP3 cho mục này.");}},8000);
  globalThis.speechSynthesis.speak(u);
 }catch(e){stop(false);setStatus(status,"Không thể dùng giọng đọc của thiết bị.");}
}
if(typeof window!=="undefined")window.addEventListener("pagehide",()=>stop(false));
function line(id,label){
  const t=targets.get(id);if(!t)return "";
  const commercial=voices.filter(v=>approved(id,v)).map(v=>'<button type="button" class="primary" data-mp3-action="play" data-id="'+esc(id)+'" data-voice="'+v+'">🔊 '+(v==="zf_001"?"Nữ":"Nam")+'</button>').join("");
  const rr=typeof MIMI_AUDIO_PREVIEW==="undefined"?[]:(MIMI_AUDIO_PREVIEW.entries?.[id]||[]);
  const playable=rr.filter(r=>preview(id,r.id));
  const learning=playable.map((r,j)=>'<button type="button" class="primary" data-mp3-action="preview" data-id="'+esc(id)+'" data-recording="'+esc(r.id)+'">🔊 Nghe bản thu'+(rr.length>1?' '+(j+1):'')+'</button>').join("");
  const d=direct(id);
  const controls=commercial+learning+(d?'<button type="button" class="primary" data-mp3-action="direct" data-id="'+esc(id)+'">🔊 Nghe MP3</button><p class="mini muted">'+esc(d.credit)+' · Đã duyệt học tập; chưa duyệt thương mại.</p>':"");
  return '<div class="mp3-line"><strong>'+esc(label)+'</strong><span lang="zh-CN" class="mp3-han">'+esc(t.text)+'</span>'+(controls?'<div class="mp3-buttons">'+controls+'</div>'+(learning?'<p class="mini muted">Người thật · '+esc(playable.map(r=>r.source==="Shtooka Project / Wikimedia Commons"?"Wei Gao, Vion Nicolas / Shtooka (CC BY 2.0 FR)":r.source==="AISHELL-3"?"AISHELL-3 (Apache 2.0)":r.source==="Lingua Libre / Wikimedia Commons"?"Lingua Libre ("+r.license+")":r.source==="Wikimedia Commons RC3"?"Wikimedia Commons ("+r.license+")":"Yue Tan / Shtooka (CC BY-SA 3.0 US)").filter((x,j,a)=>a.indexOf(x)===j).join(" · "))+' · Học thử, chưa thẩm định độc lập.</p>'+ (playable.some(r=>r.readingScreen==="cedict_match_known_neutral_variant")?'<p class="mini muted">Biến thể thanh nhẹ có trong từ điển; thanh điệu bản thu chưa được xác nhận độc lập.</p>':'')+(playable.some(r=>r.phrasePreview)?'<p class="mini muted">Bản đọc cụm từ; ngữ điệu câu chưa thẩm định độc lập.</p>':''):''):'<p class="mini muted">Chưa có MP3 đạt điều kiện học thử.</p><button type="button" data-mp3-action="device" data-id="'+esc(id)+'">Nghe tạm bằng giọng thiết bị</button><p class="mini muted">Đọc tổng hợp cục bộ nếu thiết bị có giọng Quan thoại; không phải MP3, chưa thẩm định phát âm. Có thể không hoạt động trên máy này.</p>')+'</div>';
}
function panel(inner){
  return '<section class="mp3-panel" aria-label="Nghe phát âm"><h2>Nghe phát âm</h2>'+inner+'<div class="mp3-settings"><label>Tốc độ <select class="mp3-rate" aria-label="Tốc độ phát"><option value="1">Bình thường</option><option value="0.75">Chậm (0,75×)</option></select></label><button type="button" data-mp3-action="stop">Dừng</button></div><button type="button" class="full mp3-test" data-mp3-action="test">🔊 Thử loa (tiếng bíp MP3)</button><p class="mp3-status" role="status" aria-live="polite">Thử loa để kiểm tra phát file ngay trên web.</p><p class="mini muted">Tiếng bíp chỉ kiểm tra trình phát, không phải phát âm tiếng Trung. Không cần cài giọng đọc. Âm thanh học thử có kiểm định tự động, chưa thẩm định độc lập. Không phải bản thương mại. <a href="audio/preview/README.md">Nguồn và giấy phép</a> · <a href="audio/preview/shtooka/NOTICE.md">Ghi nguồn Shtooka</a> · <a href="audio/preview/lingua-libre/NOTICE.md">Ghi nguồn Lingua Libre</a> · <a href="audio/preview/commons-rc3/NOTICE.md">Ghi nguồn Commons RC3</a> · <a href="audio/preview/fr08a-native/NOTICE.md">Ghi nguồn FR-08A</a>.</p></section>';
}
function box(w){const id=cards.get(w);return id?panel(line(id+"-word","Từ / cụm từ")+line(id+"-example","Câu ví dụ")):"";}
function unitBox(route,index){return panel(line("unit-"+route+"-"+String(index+1).padStart(3,"0"),"Câu đúng"));}
function click(b,allowUnit){
  const p=b.closest(".mp3-panel"),status=p?.querySelector(".mp3-status");
  if(!p)return;
  const a=b.dataset.mp3Action;
  if(a==="stop"){stop();setStatus(status,"Đã dừng.");return;}
  if(!["test","play","preview","direct","device"].includes(a))return;
  const isTest=a==="test",t=targets.get(b.dataset.id);
  if(!isTest&&(!t||(t.kind==="unit"&&!allowUnit(t))))return;
  if(a==="device"){if(direct(b.dataset.id)||voices.some(v=>approved(b.dataset.id,v))||(typeof MIMI_AUDIO_PREVIEW!=="undefined"&&(MIMI_AUDIO_PREVIEW.entries?.[b.dataset.id]||[]).some(r=>preview(b.dataset.id,r.id))))return;speakDevice(t,p,status);return;}
  const entry=isTest?null:a==="preview"?preview(b.dataset.id,b.dataset.recording):a==="direct"?direct(b.dataset.id):approved(b.dataset.id,b.dataset.voice);
  if(!isTest&&!entry){setStatus(status,"Bản MP3 chưa được phê duyệt.");return;}
  stop(false);statusNode=status;const token=seq;
  try{
    const audio=new Audio();player=audio;audio.preload="none";audio.volume=1;audio.playbackRate=isTest?1:(p.querySelector(".mp3-rate")?.value==="0.75"?0.75:1);audio.preservesPitch=true;
    audio.onplaying=()=>{if(token===seq){clearWatch();setStatus(status,isTest?"Đang phát tiếng bíp MP3…" :a==="preview"?"Đang phát bản thu học thử…":"Đang phát MP3 MIMI…");}};
    audio.onended=()=>{if(token===seq){clearWatch();setStatus(status,isTest?"File MP3 đã phát xong. Bạn có nghe tiếng bíp không?":"Đã phát xong.");}};
    audio.onerror=()=>{if(token===seq){clearWatch();setStatus(status,"Không phát được file MP3 (mã "+(audio.error?.code||"?")+"). Kiểm tra kết nối hoặc tải lại trang.");}};
    audio.src=isTest?testPath:entry.path;
    setStatus(status,"Đang tải MP3…");
    watch=setTimeout(()=>{if(token===seq){stop(false);setStatus(status,"Chưa tải được MP3 sau 10 giây. Hãy thử lại.");}},10000);
    Promise.resolve(audio.play()).catch(()=>{if(token===seq){clearWatch();setStatus(status,"Trình duyệt không phát được MP3. Thử bấm lại hoặc kiểm tra kết nối.");}});
  }catch(e){clearWatch();player=null;setStatus(status,"Thiết bị không hỗ trợ phát MP3 HTML5.");}
}
// Office/tutor reuse: exact text, exact lexical Pinyin when supplied for a word.
function exactOffice(text,py){
 const norm=s=>String(s||"").normalize("NFC").toLowerCase().replace(/[\s。！？!?，,、；;：:.]/g,"");
 for(const [id,t] of targets){
   if(t.route!=="office"||t.kind==="unit"||t.text!==text)continue;
   if(t.kind==="word"&&norm(t.pinyin)!==norm(py))continue;
   const rr=typeof MIMI_AUDIO_PREVIEW==="undefined"?[]:(MIMI_AUDIO_PREVIEW.entries?.[id]||[]);
   if(voices.some(v=>approved(id,v))||rr.some(r=>preview(id,r.id)))return id;
 }
 return null;
}
function exactSupplement(text,py){
 for(const [id,t] of targets)if(t.kind==="supplement"&&t.text===text&&normalizeReading(t.pinyin)===normalizeReading(py)&&direct(id))return id;
 return null;
}
function officePanel(text,py){
 const id=exactSupplement(text,py)||exactOffice(text,py);
 if(id)return panel(line(id,"Bản thu có sẵn"));
 for(const [sid,t] of targets)if(t.kind==="supplement"&&t.text===text&&normalizeReading(t.pinyin)===normalizeReading(py))return panel(line(sid,"Luyện nghe cá nhân"));
 return "";
}
function officeCoverage(list){return {total:list.length,available:list.filter(t=>exactSupplement(t.zh,t.py)||exactOffice(t.zh,t.py)).length};}
return {init,box,unitBox,click,stop,approved,preview,direct,testPath,exactOffice,officePanel,officeCoverage};
})();
