"use strict";
const fs=require("node:fs"),vm=require("node:vm"),crypto=require("node:crypto"),assert=require("node:assert/strict");
const read=p=>fs.readFileSync(p,"utf8");
const html=read("index.html");
const parse=n=>JSON.parse(html.match(new RegExp("^const "+n+"=(.*);\\s*$","m"))[1]);
const data=parse("DATA"),units=parse("UNITS"),extra=parse("EXTRA");
for(const [k,d] of Object.entries(data))for(const [,items] of extra[k])d.items.push(...items);
const targets=[];
for(const [route,d] of Object.entries(data))d.items.forEach((w,i)=>{
 const id=route+"-"+String(i+1).padStart(3,"0");
 targets.push({id:id+"-word",route,kind:"word",text:w[0],pinyin:w[1]},{id:id+"-example",route,kind:"example",text:w[5],pinyin:null});
});
for(const [route,rows] of Object.entries(units))rows.forEach((u,i)=>targets.push({id:"unit-"+route+"-"+String(i+1).padStart(3,"0"),route,kind:"unit",text:u[2][u[3]],pinyin:null}));
assert.equal(targets.length,988);
const prior=JSON.parse(read("audio/qa-02g1-all-targets.json")).targets;
const map=new Map(prior.map(t=>[t.id,t]));
assert.equal(map.size,988);
for(const t of targets)for(const k of ["id","route","kind","text","pinyin"])assert.equal(t[k],map.get(t.id)[k],t.id+" "+k);
const ctx=vm.createContext({DATA:data,UNITS:units});
for(const path of ["audio/release.js","audio/preview/registry-02g4c.js","web-update03-mp3.js","web-update03-office-data.js"])vm.runInContext(read(path),ctx,{filename:path});
vm.runInContext("MIMI_BUILTIN_AUDIO.init(DATA,UNITS)",ctx);
const reg=vm.runInContext("MIMI_AUDIO_PREVIEW.entries",ctx);
const player=vm.runInContext("MIMI_BUILTIN_AUDIO",ctx);
assert.equal(vm.runInContext("Object.keys(MIMI_HSK_AUDIO_RELEASE.entries).length",ctx),0);
const files=new Map();
for(const [id,rs] of Object.entries(reg)){
 assert(map.has(id),"unknown target "+id);
 for(const r of rs){
  assert(r.learningPreview===true&&r.commercialApproved===false&&r.independentReview===false);
  assert.match(r.path,/^audio\/preview\/[a-zA-Z0-9_/-]+\.mp3$/);
  if(!files.has(r.path))files.set(r.path,crypto.createHash("sha256").update(fs.readFileSync(r.path)).digest("hex"));
  assert.equal(r.sha256,files.get(r.path),r.path);
 }
}
const rows=targets.map(t=>({...t,registered:!!reg[t.id]?.length,eligible:(reg[t.id]||[]).some(r=>!!player.preview(t.id,r.id))}));
const stats={};
for(const r of rows){const v=stats[r.route+":"+r.kind]??={total:0,registered:0,eligible:0,missing:0};v.total++;v.registered+=Number(r.registered);v.eligible+=Number(r.eligible);v.missing+=Number(!r.eligible)}
const o=vm.runInContext("MIMI_OFFICE03_DATA",ctx),supp=[];
for(const l of o.lessons)for(const kind of ["core","dialogue"])l[kind].forEach((r,i)=>supp.push({id:l.id+":"+kind+":"+(i+1),kind,text:r.zh,pinyin:r.py,existingTarget:player.exactOffice(r.zh,r.py)}));
for(const sc of o.scenarios)sc.turns.forEach((r,i)=>{if(r.alternateBoss)supp.push({id:sc.id+":alternateBoss:"+(i+1),kind:"alternateBoss",text:r.alternateBoss.zh,pinyin:r.alternateBoss.py,existingTarget:player.exactOffice(r.alternateBoss.zh,r.alternateBoss.py)})});
assert.equal(supp.filter(x=>x.kind==="core").length,160);
assert.equal(supp.filter(x=>x.kind==="dialogue").length,164);
const report={stage:"technical-inventory-not-independent-review",main:{total:rows.length,registered:rows.filter(r=>r.registered).length,eligible:rows.filter(r=>r.eligible).length,missing:rows.filter(r=>!r.eligible).length,uniqueFiles:files.size,stats,rows},officeSupplement:{total:supp.length,exactExistingTarget:supp.filter(x=>x.existingTarget).length,rows:supp},commercialApproved:0,independentReview:false,fullCoverage:rows.every(r=>r.eligible)&&supp.every(r=>r.existingTarget)};
console.log("FR08A_INVENTORY",JSON.stringify({...report,main:{...report.main,rows:undefined},officeSupplement:{...report.officeSupplement,rows:undefined}}));
fs.writeFileSync(process.argv[2]||"fr08a-audio-inventory.json",JSON.stringify(report,null,2)+"\n");
