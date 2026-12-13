/* UPDATE 03: original office text + deterministic workplace coach. No new TTS or public candidate files. */
const MIMI_OFFICE03=(()=>{
"use strict";
const d=MIMI_OFFICE03_DATA,esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const core=r=>d.lessons[r[0]-1]?.core[r[1]-1],boss=r=>Array.isArray(r)?d.lessons[r[0]-1]?.dialogue[r[1]-1]:r;
let mode="silent",lesson=0,section="core",position=0,scenario=0,turn=0,route="main",history=[],feedback="",attempts=0,wrong=0,typed="";
const button=(s,a,v="",cls="")=>'<button type="button" class="'+cls+'" data-office03="'+esc(a)+'" data-value="'+esc(v)+'">'+esc(s)+'</button>';
const select=(id,label,options,selected)=>'<label for="'+id+'">'+esc(label)+'</label><select id="'+id+'" data-office03-select="'+id+'">'+options.map((x,i)=>'<option value="'+i+'"'+(i===selected?" selected":"")+'>'+esc(x)+'</option>').join("")+'</select>';
function recording(x){return mode==="listen"&&typeof MIMI_BUILTIN_AUDIO!=="undefined"?MIMI_BUILTIN_AUDIO.officePanel(x.zh,x.py):""}
function line(x,listen=true){const audio=listen?recording(x):"";return '<div class="card"><small>'+esc(x.role||"Mẫu câu")+'</small><div class="han" lang="zh-CN">'+esc(x.zh)+'</div><div class="py">'+esc(x.py)+'</div>'+(x.cue?'<p class="muted">Gợi ý gần đúng: '+esc(x.cue)+'</p>':"")+'<p>'+esc(x.vi)+'</p>'+(x.use?'<p class="muted">'+esc(x.use)+'</p>':"")+(listen&&mode==="listen"?(audio||'<p class="muted">Chưa có bản thu đủ điều kiện cho đúng câu này.</p>'):"")+'</div>'}
function options(q){const a=[{ref:q.good,route:"main"}];if(q.alt)a.push({ref:q.alt,route:"alternate"});for(const r of [...(q.bads||[]),[14,1],[17,1],[12,1],[19,1],[4,3],[13,4]]){if(a.length>=3)break;if(!a.some(x=>core(x.ref).zh===core(r).zh))a.push({ref:r,route:"wrong"})}const shift=(scenario+turn)%3;return a.slice(shift).concat(a.slice(0,shift))}
function currentBoss(q){return turn===1&&route==="alternate"&&q.alternateBoss?boss(q.alternateBoss):boss(q.boss)}
function reset(n){scenario=n;turn=0;route="main";history=[];feedback="";attempts=0;wrong=0;typed=""}
function view(){
 const l=d.lessons[lesson],list=l[section==="dialogue"?"dialogue":"core"],z=d.scenarios[scenario],q=z.turns[turn];
 const cov=mode==="listen"&&typeof MIMI_BUILTIN_AUDIO!=="undefined"?MIMI_BUILTIN_AUDIO.officeCoverage(list):null;
 let out='<h1>Gia sư công sở Mimi</h1><p class="muted">160 mẫu câu · 40 bài · 20 tình huống với sếp. Kịch bản cố định, không chấm câu tự do.</p><section><h2>Chế độ học</h2><div class="row">'+button("Không âm thanh","mode","silent",mode==="silent"?"primary":"")+button("Nghe bản thu","mode","listen",mode==="listen"?"primary":"")+'</div><p class="muted">'+(mode==="silent"?"Học bằng chữ Hán, Pinyin và gợi ý gần đúng.":"Ưu tiên MP3 có sẵn, không cần tài khoản Google. Nếu thiếu MP3, có thể thử giọng Quan thoại cục bộ của thiết bị; không phải bản thu đã kiểm định.")+'</p></section>';
 out+='<section><h2>Mẫu câu và hội thoại</h2>'+select("office03lesson","Bài học",d.lessons.map((l,i)=>(i+1)+". "+l.title),lesson)+'<p>'+esc(l.goal)+'</p><div class="row">'+button("Mẫu câu","section","core",section==="core"?"primary":"")+button("Hội thoại","section","dialogue",section==="dialogue"?"primary":"")+'</div>'+(cov?'<p class="muted" role="status">MP3 trực tiếp: '+cov.available+'/'+cov.total+' câu trong phần này.</p>':"")+'<p class="muted">'+(position+1)+' / '+list.length+'</p>'+line(list[position])+'<div class="row">'+(position?button("Trước","step",-1):"")+(position+1<list.length?button("Tiếp","step",1,"primary"):"")+'</div></section>';
 out+='<section><h2>Luyện giao tiếp với sếp</h2>'+select("office03scenario","Tình huống",d.scenarios.map(x=>x.title),scenario)+'<p>'+esc(z.context)+'</p>';
 for(const h of history)out+='<div class="notice"><b>Sếp (mô phỏng)</b>'+line(h.boss,false)+'<b>Bạn</b>'+line(h.reply,false)+'<p>'+esc(h.hint)+'</p></div>';
 if(q){out+='<p class="muted">Lượt '+(turn+1)+'/'+z.turns.length+'</p><b>Sếp (mô phỏng)</b>'+line(currentBoss(q))+'<p><b>Mục tiêu:</b> '+esc(q.hint)+'</p><div class="options">'+options(q).map((x,i)=>button(core(x.ref).zh,"answer",i)).join("")+'</div>'+'<label for="fr04typed">Hoặc nhập câu chữ Hán để đối chiếu mẫu</label><input id="fr04typed" maxlength="180" value="'+esc(typed)+'" placeholder="Nhập câu trả lời">'+button("Đối chiếu câu","typed")+(feedback?'<p role="status" class="notice">'+esc(feedback)+'</p>':"")}
 else out+='<p role="status">Đã hoàn thành '+z.turns.length+' lượt. Số lần chọn: '+attempts+' · Chọn chưa phù hợp: '+wrong+'. Không đổi điểm hoặc tiến độ giáo trình.</p>'+button("Luyện lại","reset");
 return out+'</section>';
}
function action(a,v){
 if(a==="mode"&&["silent","listen"].includes(v))mode=v;
 else if(a==="section"&&["core","dialogue"].includes(v)){section=v;position=0}
 else if(a==="step"&&[-1,1].includes(Number(v)))position=Math.max(0,Math.min(d.lessons[lesson][section].length-1,position+Number(v)));
 else if(a==="lesson"&&Number.isInteger(Number(v))&&d.lessons[Number(v)]){lesson=Number(v);position=0}
 else if(a==="scenario"&&Number.isInteger(Number(v))&&d.scenarios[Number(v)])reset(Number(v));
 else if(a==="reset")reset(scenario);
 else if(a==="typed"){const q=d.scenarios[scenario].turns[turn];if(!q)return;const n=MIMI_FR04.normalizedHan(typed);if(!n||!/^\p{Script=Han}+$/u.test(n)){feedback="Nhập chữ Hán để đối chiếu với mẫu, không chấm Pinyin.";return}const i=options(q).findIndex(o=>o.route!=="wrong"&&MIMI_FR04.normalizedHan(core(o.ref).zh)===n);if(i>=0){typed="";action("answer",i)}else feedback="Chưa khớp mẫu trả lời của lượt này. Không kết luận câu tự do sai ngữ pháp.";}
 else if(a==="answer"){const q=d.scenarios[scenario].turns[turn];if(!q)return;const item=options(q)[Number(v)];if(!item)return;attempts++;const x=core(item.ref);
 if(item.route==="wrong"){wrong++;MIMI_PERSONAL06.tutorEvent(d.scenarios[scenario].id,"wrong");feedback="Câu này có nghĩa: "+x.vi+" — chưa khớp mục tiêu: "+q.hint+". Không kết luận câu sai ngữ pháp."}
 else{MIMI_PERSONAL06.tutorEvent(d.scenarios[scenario].id,"right");history.push({boss:currentBoss(q),reply:x,hint:q.hint});if(item.route==="alternate")route="alternate";turn++;if(turn===d.scenarios[scenario].turns.length)MIMI_PERSONAL06.tutorEvent(d.scenarios[scenario].id,"completed");feedback=""}}
}
function setTyped(v){typed=String(v).slice(0,180)}
function openScenario(id){const n=d.scenarios.findIndex(x=>x.id===id);if(n>=0)reset(n)}
function openLesson(id){const n=d.lessons.findIndex(x=>x.id===id);if(n<0)return false;lesson=n;section="core";position=0;return true}
return {view,action,core,boss,options,openScenario,openLesson,setTyped};
})();
