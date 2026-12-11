/* UPDATE 06: local recommendations from observed learning and tutor choices; no external AI or assessment claims. */
const MIMI_PERSONAL06=(()=>{
"use strict";
const KEY="mimi_personal06_v1",GOALS=[5,10,15,20],FOCUS=["balanced","review","office"],DAY=86400000;
let state={goal:10,focus:"balanced",tutor:{}},ok=true,readOnly=false;
const validScenario=id=>typeof id==="string"&&/^S(0[1-9]|1[0-9]|20)$/.test(id);
function load(){readOnly=false;ok=true;try{const r=JSON.parse(localStorage.getItem(KEY)||"{}");if(!r||typeof r!=="object"||Array.isArray(r)||("tutor" in r&&(!r.tutor||typeof r.tutor!=="object"||Array.isArray(r.tutor))))throw Error("Unreadable preferences");state={goal:GOALS.includes(r.goal)?r.goal:10,focus:FOCUS.includes(r.focus)?r.focus:"balanced",tutor:{}};for(const [id,x] of Object.entries(r.tutor||{})){if(validScenario(id)&&x&&Number.isInteger(x.completed)&&x.completed>=0&&Number.isInteger(x.wrong)&&x.wrong>=0&&Number.isInteger(x.right)&&x.right>=0)state.tutor[id]={completed:x.completed,wrong:x.wrong,right:x.right,last:Number.isFinite(x.last)?x.last:0}}}catch(e){ok=false;readOnly=true}}
function save(){if(readOnly)return;try{localStorage.setItem(KEY,JSON.stringify(state))}catch(e){ok=false}}
function configure(field,value){if(field==="goal"&&GOALS.includes(Number(value)))state.goal=Number(value);else if(field==="focus"&&FOCUS.includes(value))state.focus=value;else return false;save();return true}
function tutorEvent(id,type,now=Date.now()){if(!validScenario(id)||!["wrong","right","completed"].includes(type))return;const r=state.tutor[id]||{completed:0,wrong:0,right:0,last:0};r[type]++;r.last=now;state.tutor[id]=r;save()}
function snapshot(){return JSON.parse(JSON.stringify({...state,storageOK:ok}))}
function recommend(route,done,stats,scenarios){
 const cfg=snapshot(),weak=scenarios.filter(s=>cfg.tutor[s.id]?.wrong>0&&cfg.tutor[s.id].completed===0);
 const practice=weak[0]||scenarios.find(s=>!(cfg.tutor[s.id]?.completed>0))||scenarios[0];
 const due=Math.max(0,Number(stats?.due)||0),quota=Math.min(cfg.goal,due);
 let action="lesson",reason="Tiếp tục thẻ học hiện tại.";
 if(cfg.focus==="office"){action="office";reason="Ưu tiên mục tiêu luyện giao tiếp công sở."}
 else if(due>0&&(cfg.focus==="review"||due>=cfg.goal||done)){action="review";reason="Có thẻ đã đến hạn ôn; ưu tiên củng cố trước."}
 else if(done){action="office";reason="Lộ trình đã hoàn thành; có thể luyện thêm tình huống công sở."}
 return {action,reason,quota,goal:cfg.goal,due,scenarioId:practice?.id||null,weak:weak.length,route}
}
return {load,configure,tutorEvent,snapshot,recommend,KEY,GOALS,FOCUS};
})();
MIMI_PERSONAL06.load();
