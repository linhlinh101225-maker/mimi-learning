"use strict";
const {chromium,webkit,devices}=require("playwright"),assert=require("node:assert/strict");
const KEYS=["mimi_web02_preview_v1","mimi_retention05_v1","mimi_personal06_v1"];
async function run(engine,device){
 const b=await engine.launch({headless:true});
 try{
 const p=await b.newPage({...devices[device]});const errors=[],blocked=[];
 p.on("pageerror",e=>errors.push(e.message));p.on("request",r=>{if(/melo-reviewed|vault-encrypted/.test(r.url()))blocked.push(r.url())});
 await p.goto("http://127.0.0.1:8765/");
 const legacy={route:"office",pos:{h1:17,h2:8,office:11},done:{h1:false,h2:false,office:false},miss:{"office:1":2},unitPass:{"h1:0":true,"office:0":true},webVersion:8};
 await p.evaluate(({keys,legacy})=>{localStorage.setItem(keys[0],JSON.stringify(legacy));localStorage.setItem(keys[1],JSON.stringify({schema:1,records:{"office:1":{due:1,level:0,correct:1,wrong:1,last:1}}}));localStorage.setItem(keys[2],JSON.stringify({goal:15,focus:"office",tutor:{S01:{completed:1,right:2,wrong:0,last:1}}}))},{keys:KEYS,legacy});await p.reload();
 const before=await p.evaluate(keys=>keys.map(k=>localStorage.getItem(k)),KEYS);
 const data=await p.evaluate(()=>MIMI_OFFICE03_DATA.lessons.map(x=>({id:x.id,title:x.title,first:x.core[0].zh,core:x.core.length,dialogue:x.dialogue.length})));
 assert.equal(data.length,40);assert.equal(data.reduce((n,x)=>n+x.core,0),160);assert.equal(data.reduce((n,x)=>n+x.dialogue,0),164);
 assert.equal(new Set(data.map(x=>x.id)).size,40);
 assert.equal(await p.evaluate(()=>MIMI_OFFICE03.openLesson("unknown")),false);
 for(const [i,x] of data.entries()){
  await p.locator('[data-act="fr01catalog"]').click();
  assert.equal(await p.locator('[data-act="fr01office"]').count(),40);
  await p.locator('[data-act="fr01office"][data-val="'+x.id+'"]').click();
  assert.equal(await p.locator("#office03lesson").inputValue(),String(i));
  assert.equal(await p.locator(".han").first().innerText(),x.first);
  await p.locator('#nav [data-act="tab"][data-val="learn"]').click();
 }
 assert.deepEqual(await p.evaluate(keys=>keys.map(k=>localStorage.getItem(k)),KEYS),before);
 assert.equal(await p.evaluate(()=>Object.keys(MIMI_HSK_AUDIO_RELEASE.entries).length),0);
 assert.deepEqual(errors,[]);assert.deepEqual(blocked,[]);
 console.log("FR01_QA",JSON.stringify({device,originalOfficeLessonLinks:40,core:160,dialogue:164,allThreeStoresUnchanged:true,releaseEntries:0,realDevice:false}));
 }finally{await b.close()}
}
(async()=>{for(const [e,d] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]])await run(e,d)})().catch(e=>{console.error(e);process.exitCode=1});
