"use strict";
const {chromium,webkit,devices}=require("playwright"),assert=require("node:assert/strict");
const KEYS=["mimi_web02_preview_v1","mimi_retention05_v1","mimi_personal06_v1"];
const URL="http://127.0.0.1:8765/";
async function run(engine,device){
 const b=await engine.launch({headless:true});
 try{
  const p=await b.newPage({...devices[device],viewport:{width:320,height:680}});
  const errors=[],blocked=[],failed=[];
  p.on("pageerror",e=>errors.push(e.message));p.on("request",r=>{if(/melo-reviewed|vault-encrypted/.test(r.url()))blocked.push(r.url())});
  p.on("response",r=>{if(r.status()>=400&&r.url().startsWith(URL))failed.push(r.status()+" "+r.url())});
  await p.goto(URL);
  await p.locator('[data-act="route"][data-val="h1"]').click();
  const old=await p.evaluate(keys=>keys.map(k=>localStorage.getItem(k)),KEYS);
  await p.locator('#nav [data-act="tab"][data-val="search"]').click();
  const counts=[];
  for(let i=0;i<18;i++){
   const n=await p.locator(".search07-result").count();assert(n<=24&&n>0);counts.push(n);
   if(i<17)await p.locator('[data-act="search07page"][data-val="1"]').click();
  }
  assert.equal(counts.reduce((a,b)=>a+b,0),424);
  await p.locator('[data-act="search07page"][data-val="-1"]').click();
  await p.locator("#query").fill("爸爸");assert(await p.locator(".search07-result").count()>0);
  await p.locator("#query").fill("zzzz-no-match-07");assert.equal(await p.locator(".search07-result").count(),0);
  await p.locator("#query").fill("");assert.equal(await p.locator(".search07-result").count(),24);
  assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1),true);
  assert.deepEqual(await p.evaluate(keys=>keys.map(k=>localStorage.getItem(k)),KEYS),old);
  const source=await p.evaluate(()=>({cards:Object.values(DATA).reduce((n,d)=>n+d.items.length,0),units:Object.values(UNITS).reduce((n,d)=>n+d.length,0),release:Object.keys(MIMI_HSK_AUDIO_RELEASE.entries).length}));
  assert.deepEqual(source,{cards:424,units:140,release:0});
  // Unreadable local data must not be silently overwritten.
  const damaged=["{broken-progress","{broken-retention","{broken-personal"];
  await p.evaluate(({keys,damaged})=>keys.forEach((k,i)=>localStorage.setItem(k,damaged[i])),{keys:KEYS,damaged});
  await p.reload();
  assert.match(await p.locator("main").innerText(),/Không thể đọc hoặc lưu tiến độ/);
  await p.locator('[data-act="route"][data-val="h1"]').click();
  await p.locator('[data-act="lesson"]').click();
  await p.locator('[data-act="lesson04stage"][data-val="1"]').click();
  await p.locator('[data-act="lesson04stage"][data-val="2"]').click();
  const correct=await p.evaluate(()=>DATA.h1.items[state.pos.h1][2]);
  const choices=p.locator('[data-act="answer"]');const i=await choices.evaluateAll((n,c)=>n.findIndex(x=>x.dataset.val===c),correct);assert(i>=0);
  await choices.nth(i).click();await p.locator('[data-act="next"]').click();
  await p.locator('#nav [data-act="tab"][data-val="profile"]').click();await p.locator('[data-act="personal06settings"]').click();
  await p.locator("#personal06goal").selectOption("5");
  assert.deepEqual(await p.evaluate(keys=>keys.map(k=>localStorage.getItem(k)),KEYS),damaged);
  assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1),true);
  assert.deepEqual(errors,[]);assert.deepEqual(blocked,[]);assert.deepEqual(failed,[]);
  // Storage denied: no blank page, and learning remains available in memory.
  const q=await b.newPage({...devices[device]});
  await q.addInitScript(()=>{Object.defineProperty(window,"localStorage",{get(){throw new Error("Storage denied")}})});
  const deniedErrors=[];q.on("pageerror",e=>deniedErrors.push(e.message));await q.goto(URL);
  await q.locator('[data-act="route"][data-val="h1"]').click();
  await q.locator('[data-act="lesson"]').click();assert.equal(await q.locator(".word .han").innerText(),"爸爸");assert.deepEqual(deniedErrors,[]);
  console.log("UPDATE07_QA",JSON.stringify({device,viewport:320,pages:counts.length,searchCards:424,renderLimit:24,source,legacyUnchanged:true,damagedStoresPreserved:3,storageDenied:true,noHorizontalOverflow:true,httpErrors:0,pageErrors:0,realDevice:false}));
 }finally{await b.close()}
}
(async()=>{for(const [e,d] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]])await run(e,d)})().catch(e=>{console.error(e);process.exitCode=1});
