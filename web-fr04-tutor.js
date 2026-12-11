/* FR-04: grounded tutor using only the current public curriculum. */
const MIMI_FR04=(()=>{
"use strict";
let rows=[],index=new Map(),groups=MIMI_FR04_MESSAGES;
function norm(s){return String(s??"").normalize("NFD").toLowerCase().replace(/u\u0308|u:|v/g,"v").replace(/\p{M}/gu,"").replace(/đ/g,"d").replace(/\s+/g," ").trim()}
function init(data,topics,units,office){rows=[];index=new Map();const add=r=>{rows.push(r);index.set(r.id,r)};
 for(const [k,d] of Object.entries(data)){for(const [i,w] of d.items.entries()){const j=topics[k].findIndex(t=>i>=t.start&&i<t.end);add({id:k+":card:"+i,route:k,kind:"card",lesson:j,title:w[0],py:w[1],vi:w[2],detail:w[3],pron:w[4],example:w[5],meaning:w[6],source:d.name+" · "+topics[k][j].title,card:i})}for(const [j,t] of topics[k].entries())add({id:k+":unit:"+j,route:k,kind:"unit",lesson:j,title:t.title,detail:units[k][j][0],source:d.name+" · "+(j+1)+". "+t.title})}
 for(const [i,l] of office.lessons.entries()){add({id:l.id,route:"office",kind:"officeLesson",lesson:i,title:l.title,detail:l.goal,source:l.id+" · "+l.title,original:l.id});for(const [j,x] of l.core.entries())add({id:l.id+":core:"+j,route:"office",kind:"core",lesson:i,title:x.zh,py:x.py,vi:x.vi,cue:x.cue,detail:x.use,source:l.id+" · "+l.title,original:l.id});for(const [j,x] of l.dialogue.entries())add({id:l.id+":dialogue:"+j,route:"office",kind:"dialogue",lesson:i,title:x.zh,py:x.py,vi:x.vi,cue:x.cue,detail:x.role,source:l.id+" · "+l.title,original:l.id})}
}
function search(q="",route="all",kind="all",context=null){const t=norm(q);return rows.filter(r=>(route==="all"||r.route===route)&&(kind==="all"||r.kind===kind)&&(!context||(r.route===context.route&&r.lesson===context.lesson&&["card","unit"].includes(r.kind)))&&(!t||[r.title,r.py,r.vi,r.cue,r.detail,r.example,r.meaning,r.source].some(v=>norm(v).includes(t))))}
function get(id){return index.get(id)}
function compose(g,v,greet,thanks){const item=groups[g]?.variants[v];if(!item)return [];const refs=item.refs.map(x=>x.slice());if(greet&&!(refs[0][0]===31&&refs[0][1]===1))refs.unshift([31,1]);if(thanks)refs.push([31,4]);return refs.map(([i,j])=>{const l=MIMI_OFFICE03_DATA.lessons[i-1],x=l.core[j-1];return {...x,source:l.id+" · "+l.title}})}
function normalizedHan(v){return String(v??"").normalize("NFC").replace(/[\p{P}\s]/gu,"")}
return {init,search,get,norm,compose,normalizedHan,groups};
})();
