"use strict";
const {chromium,webkit,devices}=require("playwright"),assert=require("node:assert/strict");
const URL="http://127.0.0.1:8765/",KEYS=["mimi_web02_preview_v1","mimi_retention05_v1","mimi_personal06_v1","mimi_fr02_learning_v1","mimi_fr03_practice_v1"],FR="mimi_fr05_adaptive_v1";
async function run(engine,device){
 const b=await engine.launch({headless:true});
 try{
 const p=await b.newPage({...devices[device]});const errors=[],http=[];p.on("pageerror",e=>errors.push(e.message));p.on("response",r=>{if(r.url().startsWith(URL)&&r.status()>=400)http.push(r.url())});p.on("dialog",d=>d.accept());
 const click=async(a,v)=>p.locator('[data-act="'+a+'"]'+(v===undefined?"":'[data-val="'+v+'"]')).first().click();
 const raw=()=>p.evaluate(keys=>keys.map(k=>localStorage.getItem(k)),KEYS),snap=()=>p.evaluate(()=>MIMI_FR05.snapshot());
 await p.goto(URL);await click("route","h1");
 const before=await raw();
 const inventory=await p.evaluate(()=>{const rows=MIMI_FR04.search("","office","core");let match=0,other=0,different=0,invalid=0;for(const r of rows){if(MIMI_FR05.compare(r.title,r.id).status!=="match")throw Error("match "+r.id);match++;const x=rows.find(x=>MIMI_FR05.norm(x.title)!==MIMI_FR05.norm(r.title));const o=MIMI_FR05.compare(x.title,r.id);if(o.status!=="other"||!o.known.some(y=>y.id===x.id))throw Error("other "+r.id);other++;const d=MIMI_FR05.compare("龘龘龘",r.id);if(d.status!=="different"||d.diff.prefix+d.diff.input+d.diff.suffix!=="龘龘龘"||d.diff.prefix+d.diff.target+d.diff.suffix!==MIMI_FR05.norm(r.title))throw Error("diff "+r.id);different++;if(MIMI_FR05.compare("abc",r.id).status!=="invalid")throw Error("invalid");invalid++}return {rows:rows.length,match,other,different,invalid}});
 assert.deepEqual(inventory,{rows:160,match:160,other:160,different:160,invalid:160});assert.equal(Object.keys((await snap()).history).length,0);
 await click("fr05compare");assert.equal(await p.locator("#fr05phrase option").count(),160);
 const pair=await p.evaluate(()=>{const r=MIMI_FR04.get(fr05Id),x=MIMI_FR04.search("","office","core").find(x=>MIMI_FR05.norm(x.title)!==MIMI_FR05.norm(r.title));return {id:r.id,match:r.title,other:x.title}});
 await p.locator("#fr05input").fill("abc");await click("fr05check");assert.match(await p.locator('[role="status"]').innerText(),/Nhập câu chữ Hán/);assert.equal(Object.keys((await snap()).history).length,0);
 await p.locator("#fr05input").fill(pair.other);await click("fr05check");assert.match(await p.locator('[role="status"]').innerText(),/Khớp một mẫu khác/);assert.equal(await p.locator("mark").count(),2);await click("fr05check");assert.equal((await snap()).history[pair.id].attempt,1);
 await p.locator("#fr05input").fill("龘龘龘");await click("fr05check");assert.match(await p.locator('[role="status"]').innerText(),/Chưa khớp mẫu/);
 await p.locator("#fr05input").fill(pair.match);await click("fr05check");assert.match(await p.locator('[role="status"]').innerText(),/Khớp câu mẫu/);assert.deepEqual((await snap()).history[pair.id],{attempt:3,different:2,lastStatus:"match"});
 await click("fr05plan");assert.match(await p.locator("main").innerText(),/Chưa học không có nghĩa là học yếu/);assert.equal(await p.locator("#fr05focus option").count(),4);
 for(const k of ["all","h1","h2","office"]){await p.locator("#fr05focus").selectOption(k);for(const n of [5,10,20]){await p.locator("#fr05minutes").selectOption(String(n));assert.equal((await snap()).minutes,n);assert.equal((await snap()).focus,k)}}
 assert.deepEqual(await raw(),before);
 // Synthetic retained records verify ranking; no writes to real SRS.
 const ranking=await p.evaluate(()=>{const now=Date.now(),records={"h1:0":{due:now-1000,wrong:0,level:0},"h1:1":{due:now+1000,wrong:2,level:0},"h1:2":{due:now+1000,wrong:3,level:2},"h2:0":{due:now-500,wrong:1,level:0}};MIMI_FR05.config("focus","all");MIMI_FR05.config("minutes",5);const a=MIMI_FR05.plan(DATA,TOPICS,state,{get:k=>records[k]},MIMI_PERSONAL06.snapshot(),MIMI_OFFICE03_DATA.scenarios,now);MIMI_FR05.config("focus","h1");const b=MIMI_FR05.plan(DATA,TOPICS,state,{get:k=>records[k]},MIMI_PERSONAL06.snapshot(),MIMI_OFFICE03_DATA.scenarios,now);return {order:a.rows.map(x=>x.id),weak:a.stats.h1.weak,scope:b.rows.map(x=>x.route),excluded:!a.rows.some(x=>x.id==="h1:2"),scenario:b.scenario}});
 assert.deepEqual(ranking.order,["h1:1","h2:0","h1:0"]);assert.equal(ranking.weak,1);assert(ranking.scope.every(x=>x==="h1"));assert.equal(ranking.excluded,true);assert.equal(ranking.scenario,null);
 await p.reload();assert.equal((await snap()).focus,"h1");assert.equal((await snap()).minutes,5);assert.equal((await snap()).history[pair.id].attempt,3);
 await click("fr05plan");await click("fr05clear");assert.equal(Object.keys((await snap()).history).length,0);assert.deepEqual(await raw(),before);
 const corrupt='{"history":[]}';await p.evaluate(([k,v])=>localStorage.setItem(k,v),[FR,corrupt]);await p.reload();await click("fr05plan");await p.locator("#fr05minutes").selectOption("20");assert.equal(await p.evaluate(k=>localStorage.getItem(k),FR),corrupt);assert.equal((await snap()).storageOK,false);assert.deepEqual(await raw(),before);
 await p.evaluate(()=>MIMI_FR03.start("h1",0,false));await click("tab","learn");await click("fr05compare");assert.match(await p.locator("main").innerText(),/Hoàn thành đề luyện/);
 assert.equal(await p.evaluate(()=>Object.keys(MIMI_HSK_AUDIO_RELEASE.entries).length),0);assert.deepEqual(errors,[]);assert.deepEqual(http,[]);
 console.log("FR05_QA",JSON.stringify({device,inventory,comparisonUI:true,duplicateGuard:true,invalidNotRecorded:true,scopes:4,minutes:[5,10,20],rankingFixture:ranking,historyReload:true,historyClear:true,corruptPreserved:true,fiveStoresUnchanged:true,examGuard:true,commercialAudio:0,realDevice:false}));
 }finally{await b.close()}
}
(async()=>{for(const [e,d] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]])await run(e,d)})().catch(e=>{console.error(e);process.exitCode=1});
