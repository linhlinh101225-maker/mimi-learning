/* UPDATE 02F.2: in-page pronunciation preview, fixed curriculum text only.
   No Google Translate audio extraction, network API keys, or MP3 approval. */
const MIMI_DIRECT_SPEECH=(()=>{
"use strict";
const cards=new Map(),targets=new Map(),ambiguous=new Set(["长","还","得","着","过","的","们","呢","吗","了","谁","行","不","一"]);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let seq=0,current=null,currentStatus=null,watchdog=null,chosenMode='local',chosenRate='1';
function init(data,units){
  cards.clear();targets.clear();
  try{speechSynthesis.getVoices();speechSynthesis.addEventListener?.("voiceschanged",refresh);}catch(e){}
  for(const [route,d] of Object.entries(data))d.items.forEach((w,i)=>{
    const id=route+"-"+i;cards.set(w,id);
    targets.set(id+"-word",{text:w[0],blocked:ambiguous.has(w[0]),kind:"word"});
    targets.set(id+"-example",{text:w[5],blocked:false,kind:"example"});
  });
  for(const [route,list] of Object.entries(units))list.forEach((u,j)=>targets.set("unit-"+route+"-"+j,{text:u[2][u[3]],blocked:false,kind:"unit",route,index:j}));
}
function voices(){
  try{
    if(typeof speechSynthesis==="undefined"||typeof SpeechSynthesisUtterance==="undefined")return [];
    return Array.from(speechSynthesis.getVoices()).filter(v=>/^(?:zh|cmn)(?:[-_](?:CN|Hans|SG)(?:[-_](?:CN|SG))?)?$/i.test(v.lang||"")).sort((a,b)=>Number(/^zh[-_]CN$/i.test(b.lang))-Number(/^zh[-_]CN$/i.test(a.lang))||Number(!!b.default)-Number(!!a.default));
  }catch(e){return [];}
}
function setStatus(el,msg){if(el)el.textContent=msg;}
function clearWatch(){if(watchdog!==null){clearTimeout(watchdog);watchdog=null;}}
function describe(){const all=voices();return typeof speechSynthesis==="undefined"||typeof SpeechSynthesisUtterance==="undefined"?"Trình duyệt không hỗ trợ bộ đọc.":("Giọng Quan thoại tìm thấy: "+all.length+" (cục bộ: "+all.filter(v=>v.localService===true).length+")."+(all.length?"":" Nếu chưa thấy giọng, thử giọng hệ thống bên dưới."));}
function refresh(){try{document.querySelectorAll(".direct-voice-info").forEach(e=>e.textContent=describe());}catch(e){}}
function errorText(code){const details={"language-unavailable":"Chưa có giọng tiếng Trung.","voice-unavailable":"Giọng đã chọn không khả dụng.","synthesis-unavailable":"Bộ đọc hệ thống chưa sẵn sàng.","synthesis-failed":"Bộ đọc hệ thống gặp lỗi.","network":"Lỗi mạng.","audio-hardware":"Không tìm thấy thiết bị phát âm thanh.","audio-busy":"Thiết bị âm thanh đang bận.","not-allowed":"Trình duyệt chưa cho phép phát.","canceled":"Đã hủy.","interrupted":"Bị gián đoạn."};return (details[code]||"Không phát được âm thanh.")+" (Mã: "+(code||"unknown")+")";}
function stop(notify=true){
  seq++;clearWatch();
  if(current){try{speechSynthesis.cancel();}catch(e){}current=null;}
  if(notify)setStatus(currentStatus,"Đã dừng.");
  currentStatus=null;
}
function button(key,label){
  const t=targets.get(key);if(!t)return "";
  if(t.blocked)return '<p class="context-note">Từ đứng riêng có thể bị giọng máy đọc sai. Hãy nghe câu ví dụ và đối chiếu Pinyin.</p>';
  return '<button type="button" class="primary direct-play" data-direct="play" data-key="'+esc(key)+'"><span aria-hidden="true">🔊</span> '+esc(label)+'</button>';
}
function settings(){
  const opt=(v,t,cur)=>'<option value="'+v+'"'+(cur===v?' selected':'')+'>'+t+'</option>';
  return '<p class="direct-voice-info mini muted">'+esc(describe())+'</p><div class="direct-settings"><label>Giọng đọc <select class="direct-mode" aria-label="Nguồn giọng đọc">'+opt("local","Trên thiết bị (cục bộ)",chosenMode)+opt("system","Hệ thống tiếng Trung (có thể dùng mạng)",chosenMode)+opt("remote","Giọng mạng đã nhận diện",chosenMode)+'</select></label><label>Tốc độ <select class="direct-rate" aria-label="Tốc độ đọc">'+opt("1","Bình thường",chosenRate)+opt("0.75","Chậm (0,75×)",chosenRate)+'</select></label><button type="button" data-direct="stop" class="direct-stop">Dừng</button></div><button type="button" class="full" data-direct="test">Thử giọng hệ thống tiếng Trung</button><p class="direct-status" role="status" aria-live="polite">Bấm loa để nghe ngay tại đây.</p><p class="mini muted">Nếu không nghe được, bấm Thử giọng hệ thống. Nút thử phát một câu mẫu cố định, có thể dùng mạng. Chế độ hệ thống hoặc mạng chỉ gửi văn bản bài học khi bạn chủ động chọn và bấm nghe. Giọng máy là tham khảo, không phải MP3 đã duyệt hoặc giọng Google Dịch được bảo đảm.</p>';
}
function panel(inner,label){
  return '<section class="direct-panel" aria-label="'+esc(label)+'"><h2>'+esc(label)+'</h2>'+inner+settings()+'</section>';
}
function box(w){
  const id=cards.get(w);if(!id)return "";
  return panel('<div class="direct-actions"><div><strong lang="zh-CN">'+esc(w[0])+'</strong>'+button(id+"-word","Nghe từ / cụm từ")+'</div><div><strong lang="zh-CN">'+esc(w[5])+'</strong>'+button(id+"-example","Nghe câu ví dụ")+'</div></div>',"Nghe phát âm ngay trong MIMI");
}
function unitBox(route,index){
  const key="unit-"+route+"-"+index;const t=targets.get(key);if(!t)return "";
  return panel('<div class="direct-actions"><div><strong lang="zh-CN">'+esc(t.text)+'</strong>'+button(key,"Nghe câu đúng")+'</div></div>',"Nghe câu đúng");
}
function click(b,allowUnit){
  const p=b.closest(".direct-panel"),status=p?.querySelector(".direct-status");
  if(!p)return;
  if(b.dataset.direct==="stop"){stop();setStatus(status,"Đã dừng.");return;}
  const test=b.dataset.direct==="test";
  if(!test&&b.dataset.direct!=="play")return;
  const t=test?{text:"你好，欢迎学习中文。",kind:"test"}:targets.get(b.dataset.key);
  if(!t||t.blocked||(t.kind==="unit"&&!allowUnit(t)))return;
  const selector=p.querySelector(".direct-mode");
  const raw=test?"system":selector?.value;
  const mode=["local","system","remote"].includes(raw)?raw:"local";
  chosenMode=mode;chosenRate=p.querySelector(".direct-rate")?.value==="0.75"?"0.75":"1";
  if(test&&selector)selector.value="system";
  stop(false);currentStatus=status;refresh();
  if(typeof speechSynthesis==="undefined"||typeof SpeechSynthesisUtterance==="undefined"){setStatus(status,"Trình duyệt không hỗ trợ bộ đọc. Mở MIMI bằng Chrome Android.");return;}
  const list=voices(),v=mode==="local"?list.find(x=>x.localService===true):mode==="remote"?list.find(x=>x.localService===false):list.find(x=>x.localService===true)||list[0];
  if(!v&&mode!=="system"){
    setStatus(status,mode==="local"?"Chưa tìm thấy giọng Quan thoại cục bộ. Bấm Thử giọng hệ thống tiếng Trung ngay bên dưới.":"Không thấy giọng mạng tiếng Trung. Bấm Thử giọng hệ thống tiếng Trung.");
    return;
  }
  const token=seq;
  try{
    const u=new SpeechSynthesisUtterance(t.text);
    if(v)u.voice=v;
    u.lang=v?.lang?.replaceAll("_","-")||"zh-CN";u.rate=Number(chosenRate);u.volume=1;u.pitch=1;
    let started=false;
    u.onstart=()=>{if(token===seq){started=true;clearWatch();setStatus(status,"Đang phát ngay trong MIMI…");}};
    u.onend=()=>{if(token===seq){clearWatch();current=null;setStatus(status,started?"Bộ đọc báo đã phát xong. Nếu vẫn không nghe, kiểm tra âm lượng đa phương tiện và giọng tiếng Trung Android.":"Bộ đọc kết thúc nhưng không báo bắt đầu. Hãy kiểm tra giọng tiếng Trung Android.");}};
    u.onerror=e=>{if(token===seq){clearWatch();current=null;setStatus(status,errorText(e?.error));}};
    current=u;setStatus(status,"Đang chuẩn bị: "+(v?.name||"giọng hệ thống zh-CN")+"…");
    watchdog=setTimeout(()=>{if(token===seq&&!started){stop(false);setStatus(status,"Quá 8 giây chưa nhận được tín hiệu phát. Kiểm tra dữ liệu giọng tiếng Trung trong Android rồi thử lại.");}},8000);
    if(speechSynthesis.paused)speechSynthesis.resume();
    speechSynthesis.speak(u);
  }catch(e){clearWatch();current=null;setStatus(status,"Không khởi động được bộ đọc hệ thống.");}
}
return {init,box,unitBox,click,stop,voices};
})();
