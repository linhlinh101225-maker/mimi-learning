/* FR-02: learning tools adapted to the existing published preview only. */
const MIMI_LEARN02=(()=>{
"use strict";
const KEY="mimi_fr02_learning_v1";
let s={book:{},spoken:{},days:{},goal:10,mode:"standard"},data={},ok=true,locked=false;
const valid=k=>{const m=/^(h1|h2|office):([0-9]+)$/.exec(k);return !!(m&&data[m[1]]?.items[Number(m[2])]&&String(Number(m[2]))===m[2])};
const count=n=>Number.isSafeInteger(n)&&n>=0?n:0;
function load(d){data=d;try{const raw=JSON.parse(localStorage.getItem(KEY)||"{}");if(!raw||typeof raw!=="object"||Array.isArray(raw)||["book","spoken","days"].some(k=>Object.hasOwn(raw,k)&&(!raw[k]||typeof raw[k]!=="object"||Array.isArray(raw[k]))))throw Error("bad data");for(const k of Object.keys(raw.book||{}))if(valid(k)&&raw.book[k]===true)s.book[k]=true;for(const [k,v] of Object.entries(raw.spoken||{}))if(valid(k))s.spoken[k]=count(v);for(const [k,v] of Object.entries(raw.days||{}))if(/^\d{4}-\d{2}-\d{2}$/.test(k))s.days[k]=count(v);if([5,10,20].includes(raw.goal))s.goal=raw.goal;if(["silent","standard"].includes(raw.mode))s.mode=raw.mode}catch(e){ok=false;locked=true}}
function save(){if(locked)return;try{localStorage.setItem(KEY,JSON.stringify(s))}catch(e){ok=false}}
function day(now=new Date()){return [now.getFullYear(),String(now.getMonth()+1).padStart(2,"0"),String(now.getDate()).padStart(2,"0")].join("-")}
function event(now=new Date()){const k=day(now);s.days[k]=count(s.days[k])+1;save()}
function pin(k){if(!valid(k))return;if(s.book[k])delete s.book[k];else s.book[k]=true;save()}
function speak(k){if(!valid(k))return;s.spoken[k]=count(s.spoken[k])+1;event()}
function config(field,v){if(field==="goal"&&[5,10,20].includes(Number(v)))s.goal=Number(v);else if(field==="mode"&&["silent","standard"].includes(v))s.mode=v;else return;save()}
function snapshot(){return JSON.parse(JSON.stringify({...s,today:count(s.days[day()]),storageOK:ok}))}
function sentence(w){if(typeof w[5]!=="string"||/[^\p{Script=Han}\p{P}\s]/u.test(w[5]))return null;const chars=[...w[5]].filter(x=>/\p{Script=Han}/u.test(x));if(chars.length<2||chars.length>40)return null;const tokens=chars.slice();if(new Set(tokens).size<2)return null;tokens.push(tokens.shift());return {tokens,answer:chars.join("")}}
return {load,event,pin,speak,config,snapshot,sentence,KEY};
})();
