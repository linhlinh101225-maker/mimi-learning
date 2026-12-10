/* Update 02: first-party MP3 player; explicit local-only TTS preview. No network TTS. */
const MIMI_HSK_AUDIO=(()=>{
"use strict";
const ids=new Map(),byId=new Map();
const risky=new Set(["长","还","得","着","过","的","们","呢","吗","了","谁","行","不","一"]);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let seq=0,player=null,utterance=null,speechActive=false,activeStatus=null;
function init(data){ids.clear();byId.clear();for(const k of ["h1","h2"])data[k].items.forEach((w,i)=>{let id=k+"-"+String(i+1).padStart(3,"0");ids.set(w,id);byId.set(id,w);});}
function release(id,kind,voice,w){const key=id+"-"+kind+"-"+voice;const e=typeof MIMI_HSK_AUDIO_RELEASE==="undefined"?null:MIMI_HSK_AUDIO_RELEASE.entries?.[key];const expected=kind==="word"?w[0]:w[5];return e&&e.reviewed===true&&e.rightsCleared===true&&e.text===expected&&(kind!=="word"||e.pinyin===w[1])&&e.path==="audio/hsk/"+key+".mp3"&&/^[a-f0-9]{64}$/.test(e.sha256||"")?e:null;}
function localVoices(){try{return typeof speechSynthesis==="undefined"?[]:speechSynthesis.getVoices().filter(v=>v.localService===true&&/^zh(?:[-_](?:CN|Hans|SG)(?:[-_].*)?)?$/i.test(v.lang));}catch(e){return [];}}
function setStatus(el,t){if(el)el.textContent=t;}
function stop(notify=true){seq++;if(player){player.pause();player.removeAttribute("src");player.load();player=null;}if(speechActive){try{speechSynthesis.cancel();}catch(e){}speechActive=false;}utterance=null;if(notify)setStatus(activeStatus,"Đã dừng.");activeStatus=null;}
function buttons(id,kind,w){const name=kind==="word"?"từ":"ví dụ";const entries=["zf_001","zm_009"].filter(v=>release(id,kind,v,w));let out='<div class="audio-line"><strong>Nghe '+name+'</strong>';
for(const v of ["zf_001","zm_009"]){let label=v==="zf_001"?"Nữ":"Nam";if(entries.includes(v))out+='<button type="button" data-audio="mp3" data-id="'+id+'" data-kind="'+kind+'" data-voice="'+v+'">'+label+' · MP3</button>'; }
if(!entries.length)out+='<span class="muted">MP3 đang chờ sản xuất và duyệt.</span>';
if(kind==="word"&&risky.has(w[0]))out+='<span class="muted">Từ/âm dễ đọc sai khi đứng riêng: chỉ mở khi có bản thu đã kiểm định. Có thể thử nghe câu ví dụ.</span>';
else out+='<button type="button" data-audio="local" data-id="'+id+'" data-kind="'+kind+'">Nghe thử cục bộ</button>';
return out+'</div>';}
function box(w){let id=ids.get(w);if(!id)return '<p class="mini muted">Âm thanh Công sở thuộc Update 03.</p>';return '<section class="audio-panel" aria-label="Âm thanh HSK"><h2>Nghe phát âm</h2>'+buttons(id,"word",w)+buttons(id,"example",w)+'<div class="audio-settings"><label>Tốc độ <select class="audio-speed" aria-label="Tốc độ phát"><option value="1">Bình thường</option><option value="0.75">Chậm (0,75×)</option></select></label><button type="button" data-audio="stop">Dừng</button></div><p class="mini muted">Nghe thử sử dụng giọng Quan thoại cục bộ do thiết bị cung cấp, không phải MP3 chuẩn MIMI; có thể đọc sai. Không tự gửi văn bản sang dịch vụ đọc mạng.</p><p class="audio-status" role="status" aria-live="polite">Chọn nội dung cần nghe.</p></section>';}
function click(b){const a=b.dataset.audio;if(a==="stop"){stop();setStatus(b.closest(".audio-panel")?.querySelector(".audio-status"),"Đã dừng.");return;}const w=byId.get(b.dataset.id),kind=b.dataset.kind;if(!w||!["word","example"].includes(kind))return;
const panel=b.closest(".audio-panel"),status=panel?.querySelector(".audio-status"),speed=panel?.querySelector(".audio-speed")?.value==="0.75"?0.75:1;
stop(false);activeStatus=status;const token=seq,txt=kind==="word"?w[0]:w[5];
if(a==="mp3"){const e=release(b.dataset.id,kind,b.dataset.voice,w);if(!e){setStatus(status,"Bản MP3 chưa được duyệt.");return;}try{const audio=new Audio();player=audio;audio.preload="none";audio.playbackRate=speed;audio.onplaying=()=>{if(token===seq)setStatus(status,"Đang phát MP3 MIMI.");};audio.onended=()=>{if(token===seq)setStatus(status,"Đã phát xong.");};audio.onerror=()=>{if(token===seq)setStatus(status,"Không tải được MP3. Hãy thử lại.");};audio.src=e.path;setStatus(status,"Đang tải MP3…");Promise.resolve(audio.play()).catch(()=>{if(token===seq)setStatus(status,"Không phát được MP3. Hãy thử lại.");});}catch(e){setStatus(status,"Trình duyệt không hỗ trợ phát MP3.");}return;}
if(a!=="local")return;if(kind==="word"&&risky.has(w[0])){setStatus(status,"Chưa mở nghe thử cho âm dễ đọc sai.");return;}
let voice=localVoices()[0];if(!voice||typeof SpeechSynthesisUtterance==="undefined"){setStatus(status,"Không có giọng tiếng Trung cục bộ phù hợp trên thiết bị. MP3 MIMI vẫn chưa có.");return;}
try{let u=new SpeechSynthesisUtterance(txt);utterance=u;u.voice=voice;u.lang=voice.lang;u.rate=speed;u.onstart=()=>{if(token===seq)setStatus(status,"Đang nghe thử giọng cục bộ.");};u.onend=()=>{if(token===seq){speechActive=false;utterance=null;setStatus(status,"Đã nghe thử xong.");}};u.onerror=()=>{if(token===seq){speechActive=false;utterance=null;setStatus(status,"Giọng cục bộ không phát được. Không tự chuyển sang dịch vụ mạng.");}};speechActive=true;setStatus(status,"Đang yêu cầu giọng cục bộ…");speechSynthesis.speak(u);}catch(e){speechActive=false;setStatus(status,"Giọng cục bộ không phát được.");}}
return {init,box,click,stop,release,localVoices};
})();