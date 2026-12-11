"use strict";
const {chromium,webkit,devices}=require("playwright"),assert=require("node:assert/strict");
const URL="http://127.0.0.1:8765/",KEYS=["mimi_web02_preview_v1","mimi_retention05_v1","mimi_personal06_v1","mimi_fr02_learning_v1"],FR="mimi_fr03_practice_v1";
async function run(engine,device){
 const b=await engine.launch({headless:true});
 try{
 const p=await b.newPage({...devices[device]});const errors=[],http=[];p.on("pageerror",e=>errors.push(e.message));p.on("response",r=>{if(r.url().startsWith(URL)&&r.status()>=400)http.push(r.url())});p.on("dialog",d=>d.accept());
 const click=async(a,v)=>p.locator('[data-act="'+a+'"]'+(v===undefined?"":'[data-val="'+v+'"]')).first().click();
 const snapshot=()=>p.evaluate(()=>MIMI_FR03.snapshot());
 const raw=()=>p.evaluate(keys=>keys.map(k=>localStorage.getItem(k)),KEYS);
 await p.goto(URL);await click("route","h1");const before=await raw();
 const inventory=await p.evaluate(()=>{let total=0,sets=0,strokes=0;for(const [k,n,c] of [["h1",40,3],["h2",60,3],["office",30,1]])for(let i=0;i<c;i++){const q=MIMI_FR03.bank(k,i);if(q.length!==n||q.some(x=>x.opts.length!==4||new Set(x.opts).size!==4||!x.opts.includes(x.answer)))throw Error("bank "+k);total+=q.length;sets++}for(const [c,d] of Object.entries(MIMI_FR03_STROKES.records)){const m=MIMI_FR03.medians(c);if(!d.strokes.length||d.strokes.length!==m.length||!MIMI_FR03.assess(c,m).ok||MIMI_FR03.assess(c,[]).ok)throw Error("stroke "+c);strokes+=m.length}return {sets,total,characters:Object.keys(MIMI_FR03_STROKES.records).length,strokes,license:MIMI_FR03_STROKES.license.startsWith("ARPHIC PUBLIC LICENSE")}});
 assert.equal(inventory.total,330);assert.equal(inventory.sets,7);assert.equal(inventory.characters,100);assert.equal(inventory.license,true);
 await click("tab","review");await click("fr03exam");await click("fr03start");
 let q=await p.evaluate(()=>MIMI_FR03.bank("h1",0)[0]);await click("fr03answer",String(q.opts.indexOf(q.answer)));await click("fr03move","1");
 await p.reload();await click("tab","review");await click("fr03exam");assert.equal((await snapshot()).active.index,1);assert.equal((await snapshot()).active.answers[0],q.answer);
 await p.locator("#fr03jump").selectOption("0");await click("fr03submit");assert.match(await p.locator("main h2").first().innerText(),/1\/40/);assert.equal((await snapshot()).results.length,1);
 await click("fr03exam");await p.locator("#fr03route").selectOption("h2");await p.locator("#fr03paper").selectOption("2");await p.locator("#fr03timed").selectOption("1");await click("fr03start");assert.equal((await snapshot()).active.answers.length,60);
 // Force deadline in isolated QA fixture, not actual elapsed time.
 await p.evaluate(()=>MIMI_FR03.expire(Date.now()+61*60000));await click("tab","review");await click("fr03exam");assert.equal((await snapshot()).results.at(-1).reason,"timeout");
 await p.locator("#fr03route").selectOption("office");await p.locator("#fr03timed").selectOption("0");await click("fr03start");assert.equal((await snapshot()).active.answers.length,30);await click("fr03submit");
 await click("fr03exam");await click("fr03write");assert.equal(await p.locator("#fr03char option").count(),100);await click("fr03step");assert.match(await p.locator("#fr03writeStatus").innerText(),/Nét 1\//);await click("fr03trace","0");assert.match(await p.locator("main").innerText(),/Ẩn mẫu/);await click("fr03check");assert.match(await p.locator("#fr03writeStatus").innerText(),/ít nhất một nét/);
 // Actual pointer drawing then mark, duplicate guard and clear.
 await click("fr03trace","1");const box=await p.locator("#fr03canvas").boundingBox();await p.mouse.move(box.x+box.width*.3,box.y+box.height*.3);await p.mouse.down();await p.mouse.move(box.x+box.width*.5,box.y+box.height*.5,{steps:6});await p.mouse.up();await click("fr03mark");assert.match(await p.locator("#fr03writeStatus").innerText(),/Đã ghi nhận/);await click("fr03mark");assert.match(await p.locator("#fr03writeStatus").innerText(),/lượt mới/);await click("fr03check");assert.match(await p.locator("#fr03writeStatus").innerText(),/mẫu có/);
 // Exact median fixture: tests geometry, not real handwriting proficiency.
 await p.evaluate(()=>{fr03Lines=MIMI_FR03.medians(fr03Char);fr03Passed=false;fr03Draw()});await click("fr03check");assert.match(await p.locator("#fr03writeStatus").innerText(),/khớp tương đối/);await click("fr03check");const c=await p.locator("#fr03char").inputValue();assert.equal((await snapshot()).writing[c].pass,1);await click("fr03clear");assert.equal(await p.evaluate(()=>fr03Lines.length),0);
 await p.reload();assert.equal((await snapshot()).writing[c].self,1);assert.equal((await snapshot()).writing[c].pass,1);assert.equal((await snapshot()).results.length,3);
 assert.deepEqual(await raw(),before);assert.equal(await p.evaluate(()=>Object.keys(MIMI_HSK_AUDIO_RELEASE.entries).length),0);assert.deepEqual(errors,[]);assert.deepEqual(http,[]);
 const corrupt='{"writing":[]}';await p.evaluate(([k,v])=>localStorage.setItem(k,v),[FR,corrupt]);await p.reload();await click("tab","review");await click("fr03exam");await click("fr03start");assert.equal(await p.evaluate(k=>localStorage.getItem(k),FR),corrupt);assert.equal((await snapshot()).storageOK,false);assert.deepEqual(await raw(),before);
 console.log("FR03_QA",JSON.stringify({device,inventory,answerResume:true,submitScore:true,timeoutFixture:true,writingPointer:true,medianFixture:true,historyReload:true,legacyStoresUnchanged:true,corruptPreserved:true,commercialAudio:0,realDevice:false}));
 }finally{await b.close()}
}
(async()=>{for(const [e,d] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]])await run(e,d)})().catch(e=>{console.error(e);process.exitCode=1});
