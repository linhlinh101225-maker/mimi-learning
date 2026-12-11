"use strict";
const {chromium,webkit,devices}=require("playwright"),assert=require("node:assert/strict");
const URL="http://127.0.0.1:8765/",KEYS=["mimi_web02_preview_v1","mimi_retention05_v1","mimi_personal06_v1","mimi_fr02_learning_v1","mimi_fr03_practice_v1","mimi_fr05_adaptive_v1"],FR="mimi_fr06_onboarding_v1";
async function run(engine,device){
 const b=await engine.launch({headless:true});
 try{
 const p=await b.newPage({...devices[device]});const errors=[],http=[],outside=[];p.on("pageerror",e=>errors.push(e.message));p.on("response",r=>{if(r.url().startsWith(URL)&&r.status()>=400)http.push(r.url())});p.on("request",r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(URL))outside.push(r.url())});
 const click=async(a,v)=>p.locator('[data-act="'+a+'"]'+(v===undefined?"":'[data-val="'+v+'"]')).first().click();
 const raw=()=>p.evaluate(keys=>keys.map(k=>localStorage.getItem(k)),KEYS);
 const progress=async()=>{const a=await raw(),s=JSON.parse(a[0]);delete s.route;return [s,...a.slice(1)]};
 await p.goto(URL);await click("route","h1");await p.evaluate(()=>{state.pos.h1=4;state.pos.h2=2;state.pos.office=1;save()});await p.reload();const before=await progress();
 const inventory=await p.evaluate(()=>{const q=fr06Qs;return {count:q.length,h1:q.filter(x=>x.route==="h1").length,h2:q.filter(x=>x.route==="h2").length,distinct:q.every(x=>x.opts.length===4&&new Set(x.opts).size===4&&x.answer>=0&&x.answer<4),tasks:MIMI_FR06.tasks.length}});
 assert.deepEqual(inventory,{count:12,h1:6,h2:6,distinct:true,tasks:5});
 const thresholds=await p.evaluate(()=>{const q=fr06Qs,a=q.map(x=>x.answer);return [MIMI_FR06.score(q,[]).level,MIMI_FR06.score(q,a.map((v,i)=>i<3?v:-1)).level,MIMI_FR06.score(q,a.map((v,i)=>i<5||i>=6&&i<9?v:-1)).level,MIMI_FR06.score(q,a.map((v,i)=>i<4||i>=6?v:-1)).level]});
 assert.deepEqual(thresholds,["begin","h1","h2","h1"]);
 await click("choose");await click("fr06setup");await click("fr06test");await click("fr06answer","-1");await click("fr06skip");assert.equal(await p.locator("#fr06goal").count(),1);
 await click("fr06test");for(let i=0;i<12;i++){const a=await p.evaluate(i=>fr06Qs[i].answer,i);await click("fr06answer",String(a))}
 assert.equal(await p.locator("#fr06level").inputValue(),"h2");assert.match(await p.locator("main").innerText(),/6\/6/);
 await p.locator("#fr06goal").selectOption("work");await click("fr06commit");assert.equal(await p.evaluate(()=>state.route),"office");assert.deepEqual(await progress(),before);
 await click("choose");await click("fr06setup");assert.equal(await p.locator("#fr06goal").inputValue(),"work");await p.locator("#fr06goal").selectOption("general");await click("fr06commit");assert.equal(await p.evaluate(()=>state.route),"h2");assert.deepEqual(await progress(),before);
 await p.reload();assert.deepEqual(await p.evaluate(()=>MIMI_FR06.snapshot().prefs),{goal:"general",level:"h2",route:"h2"});
 await click("fr06hub");for(const a of ["fr05plan","fr04enter","office03","fr04message","fr05compare","fr06handoff"])assert.equal(await p.locator('[data-act="'+a+'"]').count(),1);
 await click("fr06handoff");assert(await p.locator("#fr06copy").isDisabled());const warning=await p.evaluate(()=>{const t="a@example.com https://example.com 0123456789 password: testfake sk-abcdefghijklmnop";const masked=MIMI_FR06.mask(t);return {count:MIMI_FR06.warnings(t).length,remaining:MIMI_FR06.warnings(masked).length,blocked:MIMI_FR06.prompt("explain",t)===""}});assert.equal(warning.count,5);assert.equal(warning.remaining,0);assert.equal(warning.blocked,true);
 await p.locator("#fr06text").fill("你好 a@example.com");await click("fr06build");assert.equal(await p.locator("#fr06preview").inputValue(),"");assert(await p.locator("#fr06copy").isDisabled());await click("fr06mask");assert.match(await p.locator("#fr06text").inputValue(),/ĐÃ ẨN/);await click("fr06build");assert(await p.locator("#fr06preview").inputValue());assert(await p.locator("#fr06copy").isDisabled());
 for(const task of ["explain","correct","vi-zh","zh-vi","message"]){await p.locator("#fr06task").selectOption(task);await p.locator("#fr06text").fill("请帮我学习中文");await click("fr06build");assert.equal(await p.locator("#fr06preview").inputValue(),await p.evaluate(()=>MIMI_FR06.prompt(fr06Task,fr06Text)));assert(await p.locator("#fr06copy").isDisabled())}
 await p.locator("#fr06confirm").check();await p.locator("#fr06text").fill("你好");assert(await p.locator("#fr06copy").isDisabled());assert.equal(await p.locator("#fr06preview").inputValue(),"");await click("fr06build");await p.locator("#fr06confirm").check();
 await p.evaluate(()=>Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async t=>{window.__fr06Copied=t}}}));await click("fr06copy");await p.waitForFunction(()=>typeof window.__fr06Copied==="string");assert.equal(await p.evaluate(()=>window.__fr06Copied),await p.locator("#fr06preview").inputValue());
 await p.evaluate(()=>Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async()=>{throw Error("denied")}}}));await click("fr06copy");await p.waitForFunction(()=>document.getElementById("fr06status").textContent.includes("Không thể"));
 assert.deepEqual(await progress(),before);assert.equal(await p.evaluate(()=>JSON.stringify(localStorage).includes("你好")),false);
 await p.reload();await click("fr06handoff");assert.equal(await p.locator("#fr06text").inputValue(),"");assert.equal(await p.locator("#fr06preview").inputValue(),"");
 const corrupt='{"goal":"bad"}';await p.evaluate(([k,v])=>localStorage.setItem(k,v),[FR,corrupt]);await p.reload();await click("choose");await click("fr06setup");await click("fr06commit");assert.equal(await p.evaluate(k=>localStorage.getItem(k),FR),corrupt);assert.equal(await p.evaluate(()=>MIMI_FR06.snapshot().storageOK),false);assert.deepEqual(await progress(),before);
 await p.evaluate(()=>MIMI_FR03.start("h1",0,false));await click("fr06hub");assert.match(await p.locator("main").innerText(),/Hoàn thành đề luyện/);
 assert.equal(await p.evaluate(()=>Object.keys(MIMI_HSK_AUDIO_RELEASE.entries).length),0);assert.deepEqual(errors,[]);assert.deepEqual(http,[]);assert.deepEqual(outside,[]);
 console.log("FR06_QA",JSON.stringify({device,inventory,thresholds,skipSurvey:true,routeSwitchPreserved:true,hub:true,fiveTemplates:true,warningFixture:warning,copyGuard:true,clipboardFixture:true,volatileDraft:true,corruptPreserved:true,sixStoresProgressPreserved:true,examGuard:true,externalRequests:outside.length,commercialAudio:0,realDevice:false}));
 }finally{await b.close()}
}
(async()=>{for(const [e,d] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]])await run(e,d)})().catch(e=>{console.error(e);process.exitCode=1});
