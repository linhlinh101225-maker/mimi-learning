/* UPDATE 05: deterministic local spaced review. No network, no course-data writes. */
const MIMI_RETENTION05=(()=>{
"use strict";
const KEY="mimi_retention05_v1",DAY=86400000,INTERVALS=[1,3,7,14,30];
let records={},data={},storageOK=true,readOnly=false,clock=()=>Date.now();
const valid=k=>{const m=/^(h1|h2|office):([0-9]+)$/.exec(k);return !!(m&&data[m[1]]?.items[Number(m[2])]&&String(Number(m[2]))===m[2])};
const fresh=now=>({due:now,level:0,correct:0,wrong:0,last:null});
function load(d,legacy,now=Date.now()){
 data=d;records={};storageOK=true;readOnly=false;
 try{
  const raw=JSON.parse(localStorage.getItem(KEY)||"{}");if(!raw||typeof raw!=="object"||Array.isArray(raw)||("records" in raw&&(!raw.records||typeof raw.records!=="object"||Array.isArray(raw.records))))throw Error("Unreadable review data");
  for(const [k,r] of Object.entries(raw.records||{})){
   if(valid(k)&&r&&Number.isFinite(r.due)&&Number.isInteger(r.level)&&r.level>=0&&r.level<=5&&Number.isInteger(r.correct)&&r.correct>=0&&Number.isInteger(r.wrong)&&r.wrong>=0)records[k]={due:r.due,level:r.level,correct:r.correct,wrong:r.wrong,last:Number.isFinite(r.last)?r.last:null};
  }
 }catch(e){storageOK=false;readOnly=true}
 // Previous progress identifies material encountered, not mastered. Seed only missing records.
 for(const [route,d] of Object.entries(data)){
  const n=legacy.done[route]?d.items.length:legacy.pos[route];
  for(let i=0;i<n;i++){const k=route+":"+i;if(!records[k])records[k]=fresh(now)}
 }
 for(const k of Object.keys(legacy.miss||{}))if(valid(k)&&!records[k])records[k]=fresh(now);
}
function persist(){if(readOnly)return;try{localStorage.setItem(KEY,JSON.stringify({schema:1,records}));}catch(e){storageOK=false}}
function encounter(k,now=clock()){
 if(!valid(k))return;
 if(!records[k])records[k]={...fresh(now),due:now+DAY};
 persist();
}
function lapse(k,now=clock()){
 if(!valid(k))return;
 const r=records[k]||fresh(now);records[k]={...r,due:now,level:0,wrong:r.wrong+1,last:now};persist()
}
function recall(k,ok,now=clock()){
 if(!valid(k)||!records[k])return;
 if(!ok){lapse(k,now);return}
 const r=records[k],level=Math.min(5,r.level+1);
 records[k]={...r,level,due:now+INTERVALS[level-1]*DAY,correct:r.correct+1,last:now};persist()
}
function due(route="all",now=clock()){
 return Object.keys(records).filter(k=>(route==="all"||k.startsWith(route+":"))&&records[k].due<=now).sort((a,b)=>records[a].due-records[b].due||records[b].wrong-records[a].wrong||a.localeCompare(b))
}
function stats(route="all",now=clock()){
 const rows=Object.entries(records).filter(([k])=>route==="all"||k.startsWith(route+":"));return {tracked:rows.length,due:rows.filter(([,r])=>r.due<=now).length,scheduled:rows.filter(([,r])=>r.due>now).length,weak:rows.filter(([,r])=>r.wrong>0&&r.level===0).length,storageOK}
}
function get(k){return records[k]?{...records[k]}:null}
return {load,encounter,lapse,recall,due,stats,get,KEY,DAY};
})();
