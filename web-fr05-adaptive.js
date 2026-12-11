/* FR-05: deterministic correction and evidence-based plans; published source records only. */
const MIMI_FR05=(()=>{
"use strict";
const KEY="mimi_fr05_adaptive_v1",scopes=["all","h1","h2","office"];
let prefs={focus:"all",minutes:10,history:{}},ok=true,locked=false;
function load(){try{const r=JSON.parse(localStorage.getItem(KEY)||"{}");if(!r||typeof r!=="object"||Array.isArray(r)||("history" in r&&(!r.history||typeof r.history!=="object"||Array.isArray(r.history))))throw Error("bad store");if(scopes.includes(r.focus))prefs.focus=r.focus;if([5,10,20].includes(r.minutes))prefs.minutes=r.minutes;for(const [id,h] of Object.entries(r.history||{}))if(MIMI_FR04.get(id)?.kind==="core"&&h&&Number.isSafeInteger(h.attempt)&&h.attempt>=0&&Number.isSafeInteger(h.different)&&h.different>=0&&h.different<=h.attempt&&["match","other","different"].includes(h.lastStatus))prefs.history[id]={attempt:h.attempt,different:h.different,lastStatus:h.lastStatus}}catch(e){ok=false;locked=true}}
function save(){if(locked)return;try{localStorage.setItem(KEY,JSON.stringify(prefs))}catch(e){ok=false}}
function config(k,v){if(k==="focus"&&scopes.includes(v))prefs.focus=v;else if(k==="minutes"&&[5,10,20].includes(Number(v)))prefs.minutes=Number(v);else return;save()}
function snapshot(){return JSON.parse(JSON.stringify({...prefs,storageOK:ok}))}
function clear(){prefs.history={};save()}
function norm(v){return String(v??"").normalize("NFC").replace(/[\s，。！？、；：,.!?;:]/gu,"")}
function diff(a,b){const x=Array.from(a),y=Array.from(b);let p=0,t=0;while(p<x.length&&p<y.length&&x[p]===y[p])p++;while(t<x.length-p&&t<y.length-p&&x[x.length-1-t]===y[y.length-1-t])t++;return {prefix:x.slice(0,p).join(""),input:x.slice(p,x.length-t).join(""),target:y.slice(p,y.length-t).join(""),suffix:t?x.slice(x.length-t).join(""):""}}
function compare(v,id,record=false){const r=MIMI_FR04.get(id),q=norm(v);if(r?.kind!=="core"||String(v).length>160||!q||!/^\p{Script=Han}+$/u.test(q))return {status:"invalid"};const z=norm(r.title),known=MIMI_FR04.search("","office","core").filter(x=>norm(x.title)===q),status=q===z?"match":known.length?"other":"different";if(record){const h=prefs.history[id]||{attempt:0,different:0,lastStatus:"match"};h.attempt++;if(status!=="match")h.different++;h.lastStatus=status;prefs.history[id]=h;save()}return {status,source:r,known,diff:diff(q,z)}}
function plan(data,topics,state,retention,personal,scenarios,now=Date.now()){const order=prefs.focus==="all"?["office","h1","h2"]:[prefs.focus],rows=[],stats={};for(const k of order){let tracked=0,due=0,weak=0;for(const [i,w] of data[k].items.entries()){const id=k+":"+i,r=retention.get(id);if(!r)continue;tracked++;const isWeak=r.wrong>0&&r.level===0,isDue=r.due<=now;if(isWeak)weak++;if(isDue)due++;if(isWeak||isDue)rows.push({id,route:k,index:i,word:w[0],meaning:w[2],weak:isWeak,due:r.due,wrong:r.wrong})}stats[k]={tracked,due,weak,passedCards:state.done[k]?data[k].items.length:state.pos[k]}}
 rows.sort((a,b)=>Number(b.weak)-Number(a.weak)||order.indexOf(a.route)-order.indexOf(b.route)||a.due-b.due||b.wrong-a.wrong||a.index-b.index);
 const nextRoute=order.find(k=>!state.done[k]),next=nextRoute?{route:nextRoute,index:state.pos[nextRoute],title:topics[nextRoute].find(t=>state.pos[nextRoute]>=t.start&&state.pos[nextRoute]<t.end)?.title||""}:null;
 const errors=order.includes("office")?Object.entries(prefs.history).filter(([,h])=>h.lastStatus!=="match").sort((a,b)=>b[1].different-a[1].different).map(([id,h])=>({id,...h,source:MIMI_FR04.get(id)})):[];
 const past=personal.tutor||{},office=order.includes("office")?scenarios.slice().sort((a,b)=>Number((past[b.id]?.wrong||0)>0&&!past[b.id]?.completed)-Number((past[a.id]?.wrong||0)>0&&!past[a.id]?.completed)||Number(!!past[a.id]?.completed)-Number(!!past[b.id]?.completed))[0]:null;
 const selected=errors.length?scenarios.find(s=>s.turns.some(t=>t.good[0]===errors[0].source.lesson+1))||office:office;
 return {rows:rows.slice(0,prefs.minutes===5?3:5),eligible:rows.length,stats,next,scenario:selected?.id||null,errors:errors.slice(0,3),focus:prefs.focus,minutes:prefs.minutes}}
return {KEY,load,config,snapshot,clear,norm,diff,compare,plan};
})();
