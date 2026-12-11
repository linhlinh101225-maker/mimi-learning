/* FR-03: local practice exams and licensed stroke practice. No original exam bank or TTS. */
const MIMI_FR03=(()=>{
"use strict";
const KEY="mimi_fr03_practice_v1",counts={h1:40,h2:60,office:30};
let data={},s={active:null,results:[],writing:{}},storageOK=true,locked=false;
const plain=x=>x&&typeof x==="object"&&!Array.isArray(x);
function bank(k,p){if(!Object.hasOwn(counts,k)||!Number.isInteger(p)||p<0||p>=(k==="office"?1:3))return [];const items=data[k].items,n=items.length;return Array.from({length:counts[k]},(_,i)=>{const idx=(p*counts[k]+i)%n,w=items[idx],reverse=i%2===1,field=reverse?0:2,opts=[w[field]];for(let j=1;j<n&&opts.length<4;j++){const v=items[(idx+j)%n][field];if(!opts.includes(v)&&!items.some(x=>x[reverse?2:0]===w[reverse?2:0]&&x[field]===v))opts.push(v)}const shift=(i+p)%opts.length;return {id:k+":"+idx,prompt:reverse?w[2]:w[0],answer:w[field],opts:opts.slice(shift).concat(opts.slice(0,shift)),explain:w[0]+" · "+w[1]+" · "+w[2],kind:reverse?"vi-zh":"zh-vi"}})}
function validExam(a){if(!plain(a)||!bank(a.route,a.paper).length||!Array.isArray(a.answers)||a.answers.length!==counts[a.route]||!Number.isInteger(a.index)||a.index<0||a.index>=a.answers.length||!(a.deadline===null||Number.isFinite(a.deadline))||!Number.isFinite(a.started))return false;const q=bank(a.route,a.paper);return a.answers.every((v,i)=>v===null||q[i].opts.includes(v))}
function load(d){data=d;try{const raw=JSON.parse(localStorage.getItem(KEY)||"{}");if(!plain(raw)||("active" in raw&&raw.active!==null&&!validExam(raw.active))||("results" in raw&&!Array.isArray(raw.results))||("writing" in raw&&!plain(raw.writing)))throw Error("bad store");if(raw.active)s.active=raw.active;s.results=(raw.results||[]).filter(a=>validExam(a)&&Number.isFinite(a.finished)&&typeof a.reason==="string").slice(-20);for(const [c,n] of Object.entries(raw.writing||{}))if(Object.hasOwn(MIMI_FR03_STROKES.records,c)&&plain(n)&&Number.isSafeInteger(n.self)&&n.self>=0&&Number.isSafeInteger(n.pass)&&n.pass>=0)s.writing[c]=n}catch(e){storageOK=false;locked=true}}
function save(){if(locked)return;try{localStorage.setItem(KEY,JSON.stringify(s))}catch(e){storageOK=false}}
function start(k,p,timed,now=Date.now()){const q=bank(k,p);if(s.active||!q.length)return false;s.active={route:k,paper:p,index:0,answers:q.map(()=>null),started:now,deadline:timed?now+q.length*60000:null};save();return true}
function score(a){const q=bank(a.route,a.paper);return q.reduce((n,v,i)=>n+Number(v.answer===a.answers[i]),0)}
function finish(reason="submitted",now=Date.now()){if(!s.active)return null;const r={...s.active,finished:now,reason};s.results.push(r);s.results=s.results.slice(-20);s.active=null;save();return r}
function expire(now=Date.now()){return s.active?.deadline!==null&&s.active&&now>=s.active.deadline?finish("timeout",now):null}
function answer(v,now=Date.now()){if(expire(now)||!s.active)return false;const q=bank(s.active.route,s.active.paper)[s.active.index];if(!q.opts.includes(v))return false;s.active.answers[s.active.index]=v;save();return true}
function move(i,now=Date.now()){if(expire(now)||!s.active||!Number.isInteger(i)||i<0||i>=s.active.answers.length)return false;s.active.index=i;save();return true}
function snapshot(){return JSON.parse(JSON.stringify({...s,storageOK}))}
function medians(c){return MIMI_FR03_STROKES.records[c].medians.map(m=>m.map(([x,y])=>[x*240/1024,(900-y)*240/1024]))}
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
function resample(points,n=20){if(!points.length)return [];let lengths=[0];for(let i=1;i<points.length;i++)lengths.push(lengths.at(-1)+dist(points[i],points[i-1]));let total=lengths.at(-1);if(!total)return Array.from({length:n},()=>points[0]);let j=1;return Array.from({length:n},(_,i)=>{let x=i*total/(n-1);while(j<lengths.length-1&&lengths[j]<x)j++;let t=(x-lengths[j-1])/(lengths[j]-lengths[j-1]||1);return points[j-1].map((v,k)=>v+(points[j][k]-v)*t)})}
function assess(c,lines){const m=medians(c);if(lines.length!==m.length)return {ok:false,msg:"Bạn viết "+lines.length+" nét; mẫu có "+m.length+" nét."};const fails=[];for(let i=0;i<m.length;i++){const a=resample(lines[i]),b=resample(m[i]);if(!a.length||a.reduce((n,p,j)=>n+dist(p,b[j]),0)/a.length>33||dist(a[0],b[0])>47||dist(a.at(-1),b.at(-1))>47)fails.push(i+1)}return fails.length?{ok:false,msg:"Cần luyện lại nét "+fails.join(", ")+". Vị trí, hướng hoặc thứ tự chưa khớp."}:{ok:true,msg:"Các nét khớp tương đối về số lượng, vị trí và thứ tự. Không phải điểm thi HSK."}}
function record(c,kind){if(!Object.hasOwn(MIMI_FR03_STROKES.records,c)||!["self","pass"].includes(kind))return;const n=s.writing[c]||(s.writing[c]={self:0,pass:0});n[kind]++;save()}
return {KEY,load,bank,start,score,finish,expire,answer,move,snapshot,medians,assess,record};
})();
