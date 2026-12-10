/* UPDATE 02F.1: in-page pronunciation preview, fixed curriculum text only.
   No Google Translate audio extraction, network API keys, or MP3 approval. */
const MIMI_DIRECT_SPEECH=(()=>{
"use strict";
const cards=new Map(),targets=new Map(),ambiguous=new Set(["长","还","得","着","过","的","们","呢","吗","了","谁","行","不","一"]);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let seq=0,current=null,currentStatus=null;
function init(data,units){
  cards.clear();targets.clear();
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
    return Array.from(speechSynthesis.getVoices()).filter(v=>/^zh(?:[-_](?:CN|Hans|SG)(?:[-_].*)?)?$/i.test(v.lang||"")&&(v.localService===true||v.localService===false)).sort((a,b)=>Number(/^zh[-_]CN$/i.test(b.lang))-Number(/^zh[-_]CN$/i.test(a.lang))||Number(!!b.default)-Number(!!a.default));
  }catch(e){return [];}
}
function setStatus(el,msg){if(el)el.textContent=msg;}
function stop(notify=true){
  seq++;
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
  return '<div class="direct-settings"><label>Giọng đọc <select class="direct-mode" aria-label="Nguồn giọng đọc"><option value="local">Trên thiết bị (ưu tiên)</option><option value="remote">Giọng mạng của trình duyệt (nếu có)</option></select></label><label>Tốc độ <select class="direct-rate" aria-label="Tốc độ đọc"><option value="1">Bình thường</option><option value="0.75">Chậm (0,75×)</option></select></label><button type="button" data-direct="stop" class="direct-stop">Dừng</button></div><p class="direct-status" role="status" aria-live="polite">Bấm loa để nghe ngay tại đây.</p><p class="mini muted">Giọng đọc máy tham khảo; không phải MP3 đã duyệt hoặc giọng Google Dịch được bảo đảm. Chế độ giọng mạng chỉ gửi văn bản bài học khi bạn chọn và bấm nghe; có thể dùng Internet. Không gửi tiến độ hay nội dung tự nhập.</p>';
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
  if(b.dataset.direct!=="play")return;
  const t=targets.get(b.dataset.key);
  if(!t||t.blocked||(t.kind==="unit"&&!allowUnit(t)))return;
  const mode=p.querySelector(".direct-mode")?.value==="remote"?"remote":"local";
  const rate=p.querySelector(".direct-rate")?.value==="0.75"?0.75:1;
  stop(false);currentStatus=status;
  const v=voices().find(x=>x.localService===(mode==="local"));
  if(!v){
    setStatus(status,mode==="local"?"Chưa thấy giọng Quan thoại cục bộ. Hãy cài dữ liệu giọng tiếng Trung trong Cài đặt chuyển văn bản thành giọng nói của Android, rồi thử lại. Nếu trình duyệt có giọng mạng, có thể chủ động chọn chế độ đó.":"Trình duyệt không cung cấp giọng Quan thoại qua mạng. Hãy thử giọng trên thiết bị.");
    return;
  }
  const token=seq;
  try{
    const u=new SpeechSynthesisUtterance(t.text);
    u.voice=v;u.lang=v.lang;u.rate=rate;
    u.onstart=()=>{if(token===seq)setStatus(status,"Đang phát ngay trong MIMI…");};
    u.onend=()=>{if(token===seq){current=null;setStatus(status,"Đã phát xong.");}};
    u.onerror=()=>{if(token===seq){current=null;setStatus(status,"Không phát được giọng đã chọn. Kiểm tra âm lượng, dữ liệu giọng hoặc kết nối rồi thử lại.");}};
    current=u;setStatus(status,"Đang chuẩn bị giọng đọc…");speechSynthesis.speak(u);
  }catch(e){current=null;setStatus(status,"Thiết bị chưa hỗ trợ phát giọng đọc này.");}
}
return {init,box,unitBox,click,stop,voices};
})();
