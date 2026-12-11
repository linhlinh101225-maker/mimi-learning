"use strict";
const fs=require("fs"),vm=require("vm"),assert=require("assert/strict");
const load=p=>fs.readFileSync(p,"utf8");
const targets=JSON.parse(load("audio/qa-02g1-all-targets.json")).targets;
assert.equal(targets.length,988);assert.equal(new Set(targets.map(t=>t.id)).size,988);
const data={},units={};
for(const route of ["h1","h2","office"]){
 const words=targets.filter(t=>t.route===route&&t.kind==="word").sort((a,b)=>a.id.localeCompare(b.id));
 data[route]={items:words.map(t=>[t.text,t.pinyin,null,null,null,targets.find(x=>x.id===t.id.replace(/-word$/,"-example")).text])};
 units[route]=targets.filter(t=>t.route===route&&t.kind==="unit").sort((a,b)=>a.id.localeCompare(b.id)).map(t=>[null,null,[t.text],0]);
}
assert.equal(Object.values(units).reduce((n,a)=>n+a.length,0),140);
const existing=load("web-update02g4-mp3.js");
const staged=load("web-update02-m05-mp3.js");
const release=load("audio/rc3-m05-release.js");
function app(script,registry=release){
 let c=vm.createContext({data,units,setTimeout,clearTimeout});
 vm.runInContext(load("audio/release.js")+"\n"+load("audio/preview/registry-02g4c.js")+"\n"+registry+"\n"+script+"\nMIMI_BUILTIN_AUDIO.init(data,units);",c);
 return vm.runInContext("MIMI_BUILTIN_AUDIO",c);
}
const old=app(existing),next=app(staged);
for(const t of targets)assert.equal(next.approved(t.id,"melo_female"),null);
for(const route of Object.keys(data)){
 for(const card of data[route].items)assert.equal(next.box(card),old.box(card));
 for(let i=0;i<units[route].length;i++)assert.equal(next.unitBox(route,i),old.unitBox(route,i));
}
const hash="a".repeat(64),target=targets.find(t=>t.id==="unit-office-001");
const entry={targetId:target.id,voice:"melo_female",reviewed:true,rightsCleared:true,text:target.text,path:"audio/melo-reviewed/"+target.id+".mp3",sha256:hash,reviewEvidenceSha256:hash,rightsEvidenceSha256:hash};
const make=(overrides={},e=entry)=>"const MIMI_RC3_M05_RELEASE="+JSON.stringify({schema:1,voice:"melo_female",gateB:"RELEASE_AUTHORIZED",releaseAuthorized:true,qualityValidated:true,rightsCleared:true,entries:{[target.id]:e},...overrides})+";";
assert.equal(app(staged,make({gateB:"LOCKED"})).approved(target.id,"melo_female"),null);
assert.equal(app(staged,make({qualityValidated:false})).approved(target.id,"melo_female"),null);
assert.equal(app(staged,make({rightsCleared:false})).approved(target.id,"melo_female"),null);
assert.equal(app(staged,make({}, {...entry,text:"incorrect"})).approved(target.id,"melo_female"),null);
assert.equal(app(staged,make({}, {...entry,path:"https://example.com/test.mp3"})).approved(target.id,"melo_female"),null);
assert.equal(app(staged,"").approved(target.id,"melo_female"),null);
assert.equal(app(staged,make()).approved(target.id,"melo_female").targetId,target.id);
console.log("M05_E_QA",JSON.stringify({targets:988,units:140,legacyPanelParity:true,lockedD:988,negativeGateCases:6,syntheticMetadataTest:true,realAudioReleased:0}));
