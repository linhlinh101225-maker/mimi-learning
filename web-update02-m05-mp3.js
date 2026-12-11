/* M05-E QA only: voice-D release adapter. Preserve existing legacy preview/playback behavior. */
const MIMI_BUILTIN_AUDIO=(()=>{
"use strict";
const cards=new Map(),targets=new Map(),voices=["zf_001","zm_009","melo_female"];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const testPath="audio/diagnostic/playback-test.mp3?v=1c3d43f";
let player=null,seq=0,statusNode=null,watch=null;
function init(data,units){
  cards.clear();targets.clear();
  for(const [route,d] of Object.entries(data))d.items.forEach((w,i)=>{
    const id=route+"-"+String(i+1).padStart(3,"0");cards.set(w,id);
    targets.set(id+"-word",{route,kind:"word",text:w[0],pinyin:w[1]});
    targets.set(id+"-example",{route,kind:"example",text:w[5],pinyin:null});
  });
  for(const [route,list] of Object.entries(units))list.forEach((u,j)=>targets.set("unit-"+route+"-"+String(j+1).padStart(3,"0"),{route,kind:"unit",index:j,text:u[2][u[3]],pinyin:null}));
}
function approvedD(id,t){
  const r=typeof MIMI_RC3_M05_RELEASE==="undefined"?null:MIMI_RC3_M05_RELEASE;
  if(!r||r.schema!==1||r.voice!=="melo_female"||r.gateB!=="RELEASE_AUTHORIZED"||r.releaseAuthorized!==true||r.qualityValidated!==true||r.rightsCleared!==true)return null;
  const e=r.entries?.[id];
  return e&&e.targetId===id&&e.voice==="melo_female"&&e.reviewed===true&&e.rightsCleared===true&&e.text===t.text&&(t.kind!=="word"||e.pinyin===t.pinyin)&&e.path==="audio/melo-reviewed/"+id+".mp3"&&/^[a-f0-9]{64}$/.test(e.sha256||"")&&/^[a-f0-9]{64}$/.test(e.reviewEvidenceSha256||"")&&/^[a-f0-9]{64}$/.test(e.rightsEvidenceSha256||"")?e:null;
}
function approved(id,voice){
  const t=targets.get(id);if(!t||!voices.includes(voice))return null;
  if(voice==="melo_female")return approvedD(id,t);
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
  return aishell||shtooka||phrase||native||rc3?r:null;
}
function setStatus(node,msg){if(node)node.textContent=msg;}
function clearWatch(){if(watch!==null){clearTimeout(watch);watch=null;}}
function stop(notify=true){
  seq++;clearWatch();
  if(player){try{player.pause();player.removeAttribute("src");player.load();}catch(e){}player=null;}
  if(notify)setStatus(statusNode,"Đã dừng.");
  statusNode=null;
}
function line(id,label){
  const t=targets.get(id);if(!t)return "";
  const commercial=voices.filter(v=>approved(id,v)).map(v=>'<button type="button" class="primary" data-mp3-action="play" data-id="'+esc(id)+'" data-voice="'+v+'">🔊 '+(v==="melo_female"?"Giọng D":v==="zf_001"?"Nữ":"Nam")+'</button>').join("");
  const rr=typeof MIMI_AUDIO_PREVIEW==="undefined"?[]:(MIMI_AUDIO_PREVIEW.entries?.[id]||[]);
  const playable=rr.filter(r=>preview(id,r.id));
  const learning=playable.map((r,j)=>'<button type="button" class="primary" data-mp3-action="preview" data-id="'+esc(id)+'" data-recording="'+esc(r.id)+'">🔊 Nghe bản thu'+(rr.length>1?' '+(j+1):'')+'</button>').join("");
  const controls=commercial+learning;
  return '<div class="mp3-line"><strong>'+esc(label)+'</strong><span lang="zh-CN" class="mp3-han">'+esc(t.text)+'</span>'+(controls?'<div class="mp3-buttons">'+controls+'</div>'+(learning?'<p class="mini muted">Người thật · '+esc(playable.map(r=>r.source==="AISHELL-3"?"AISHELL-3 (Apache 2.0)":r.source==="Lingua Libre / Wikimedia Commons"?"Lingua Libre ("+r.license+")":r.source==="Wikimedia Commons RC3"?"Wikimedia Commons ("+r.license+")":"Yue Tan / Shtooka (CC BY-SA 3.0 US)").filter((x,j,a)=>a.indexOf(x)===j).join(" · "))+' · Học thử, chưa thẩm định độc lập.</p>'+ (playable.some(r=>r.readingScreen==="cedict_match_known_neutral_variant")?'<p class="mini muted">Biến thể thanh nhẹ có trong từ điển; thanh điệu bản thu chưa được xác nhận độc lập.</p>':'')+(playable.some(r=>r.phrasePreview)?'<p class="mini muted">Bản đọc cụm từ; ngữ điệu câu chưa thẩm định độc lập.</p>':''):''):'<p class="mini muted">Chưa có bản thu đạt điều kiện học thử.</p>')+'</div>';
}
function panel(inner){
  return '<section class="mp3-panel" aria-label="Phát MP3 trực tiếp"><h2>Nghe phát âm · MP3</h2>'+inner+'<div class="mp3-settings"><label>Tốc độ <select class="mp3-rate" aria-label="Tốc độ phát"><option value="1">Bình thường</option><option value="0.75">Chậm (0,75×)</option></select></label><button type="button" data-mp3-action="stop">Dừng</button></div><button type="button" class="full mp3-test" data-mp3-action="test">🔊 Thử loa (tiếng bíp MP3)</button><p class="mp3-status" role="status" aria-live="polite">Thử loa để kiểm tra phát file ngay trên web.</p><p class="mini muted">Tiếng bíp chỉ kiểm tra trình phát, không phải phát âm tiếng Trung. Không cần cài giọng đọc. Âm thanh học thử có kiểm định tự động, chưa thẩm định độc lập. Không phải bản thương mại. <a href="audio/preview/README.md">Nguồn và giấy phép</a> · <a href="audio/preview/shtooka/NOTICE.md">Ghi nguồn Shtooka</a> · <a href="audio/preview/lingua-libre/NOTICE.md">Ghi nguồn Lingua Libre</a> · <a href="audio/preview/commons-rc3/NOTICE.md">Ghi nguồn Commons RC3</a>.</p></section>';
}
function box(w){const id=cards.get(w);return id?panel(line(id+"-word","Từ / cụm từ")+line(id+"-example","Câu ví dụ")):"";}
function unitBox(route,index){return panel(line("unit-"+route+"-"+String(index+1).padStart(3,"0"),"Câu đúng"));}
function click(b,allowUnit){
  const p=b.closest(".mp3-panel"),status=p?.querySelector(".mp3-status");
  if(!p)return;
  const a=b.dataset.mp3Action;
  if(a==="stop"){stop();setStatus(status,"Đã dừng.");return;}
  if(!["test","play","preview"].includes(a))return;
  const isTest=a==="test",t=targets.get(b.dataset.id);
  if(!isTest&&(!t||(t.kind==="unit"&&!allowUnit(t))))return;
  const entry=isTest?null:a==="preview"?preview(b.dataset.id,b.dataset.recording):approved(b.dataset.id,b.dataset.voice);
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
return {init,box,unitBox,click,stop,approved,preview,testPath};
})();
