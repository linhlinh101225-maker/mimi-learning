"use strict";
const {chromium,webkit,devices}=require("playwright"),assert=require("node:assert/strict");
const KEYS=["mimi_web02_preview_v1","mimi_retention05_v1","mimi_personal06_v1"],FR="mimi_fr02_learning_v1",URL="http://127.0.0.1:8765/";
async function run(engine,device){
 const b=await engine.launch({headless:true});
 try{
 const p=await b.newPage({...devices[device]});const errors=[],httpErrors=[];
 p.on("pageerror",e=>errors.push(e.message));p.on("response",r=>{if(r.url().startsWith(URL)&&r.status()>=400)httpErrors.push(r.url())});
 const click=async(a,v)=>p.locator('[data-act="'+a+'"]'+(v===undefined?"":'[data-val="'+v+'"]')).first().click();
 const raw=()=>p.evaluate(keys=>keys.map(k=>localStorage.getItem(k)),KEYS);
 const snap=()=>p.evaluate(()=>MIMI_LEARN02.snapshot());
 await p.goto(URL);await click("route","h1");
 // Known fixture: third web card, a nontrivial Han-only example. No claim of learning completion.
 await p.evaluate(()=>{state.pos.h1=2;save()});await p.reload();await click("lesson");
 const before=await raw();
 assert.equal(await p.locator(".word .py").count(),1);await click("fr02hide");assert.equal(await p.locator(".word .py").count(),0);await click("fr02hide");assert.equal(await p.locator(".word .py").count(),1);
 await click("fr02pin","h1:2");assert.equal((await snap()).book["h1:2"],true);
 for(let i=0;i<3;i++)await click("fr02speak","h1:2");assert.equal((await snap()).spoken["h1:2"],3);assert.equal((await snap()).today,3);
 await click("fr02practice","h1:2");
 const q=await p.evaluate(()=>MIMI_LEARN02.sentence(DATA.h1.items[2]));assert(q);
 assert.equal(await p.locator("[data-act=fr02check]").count(),0);
 for(let j=0;j<q.tokens.length;j++)await click("fr02token",String(j));
 await click("fr02check");assert.match(await p.locator('[role="status"]').innerText(),/Chưa khớp/);
 assert.equal((await snap()).today,4);assert.equal(await p.locator("[data-act=fr02check]").count(),0);
 await click("fr02clear");const used=new Set();for(const c of q.answer){const j=q.tokens.findIndex((x,j)=>x===c&&!used.has(j));assert(j>=0);used.add(j);await click("fr02token",String(j))}
 await click("fr02check");assert.match(await p.locator('[role="status"]').innerText(),/Đúng thứ tự/);assert.equal((await snap()).today,5);
 await click("fr02back");assert.equal(await p.locator(".word .han").innerText(),await p.evaluate(()=>DATA.h1.items[2][0]));
 await click("tab","profile");await click("fr02book");assert.match(await p.locator("main").innerText(),/1 thẻ đã lưu/);await click("fr02practice","h1:2");await click("fr02back");assert.match(await p.locator("main h1").innerText(),/Sổ tay/);
 await click("tab","profile");await click("fr02settings");await p.locator("#fr02goal").selectOption("20");await p.locator("#fr02mode").selectOption("silent");assert.equal((await snap()).mode,"silent");
 await click("tab","search");await p.locator("#query").fill("再见");assert.equal(await p.locator('[data-mp3-action="preview"]').count(),0);assert.match(await p.locator("main").innerText(),/Office Mode/);
 await click("tab","profile");await click("fr02settings");await p.locator("#fr02mode").selectOption("standard");
 await click("tab","search");await p.locator("#query").fill("再见");assert(await p.locator('[data-mp3-action="preview"]').count()>0);
 await click("tab","review");await click("fr02free");assert.equal(await p.evaluate(()=>fr02FreeList().length),424);
 for(const [k,n] of [["h1",182],["h2",121],["office",121]]){await p.locator("#fr02scope").selectOption(k);assert.equal(await p.evaluate(()=>fr02FreeList().length),n);const w=await p.evaluate(()=>fr02FreeList()[0].w);const opts=p.locator('[data-act="fr02freeanswer"]');const index=await opts.evaluateAll((ns,c)=>ns.findIndex(x=>x.dataset.val===c),w[2]);assert(index>=0);await opts.nth(index).click();assert.match(await p.locator('[role="status"]').innerText(),/Đúng/);assert.equal(await opts.count(),0);await click("fr02freenext")}
 assert.equal((await snap()).today,8);assert.deepEqual(await raw(),before);
 await p.reload();const persisted=await snap();assert.equal(persisted.goal,20);assert.equal(persisted.spoken["h1:2"],3);assert.equal(persisted.book["h1:2"],true);assert.equal(persisted.today,8);assert.deepEqual(await raw(),before);
 await click("tab","profile");await click("fr02book");await click("fr02pin","h1:2");assert.equal((await snap()).book["h1:2"],undefined);
 // Validate every available source card for safe sentence construction; not pedagogy certification.
 const inventory=await p.evaluate(()=>{let cards=0,puzzles=0,excluded=0;for(const d of Object.values(DATA))for(const w of d.items){cards++;const q=MIMI_LEARN02.sentence(w);if(!q){excluded++;continue}if(q.answer!==[...w[5]].filter(x=>/\p{Script=Han}/u.test(x)).join("")||q.tokens.slice().sort().join("")!==[...q.answer].sort().join("")||q.tokens.join("")===q.answer)throw Error("Bad puzzle "+w[0]);puzzles++}return {cards,puzzles,excluded}});
 assert.equal(inventory.cards,424);
 const corrupt='{"book":[]}';await p.evaluate(([k,v])=>localStorage.setItem(k,v),[FR,corrupt]);await p.reload();await click("lesson");await click("fr02speak","h1:2");assert.equal(await p.evaluate(k=>localStorage.getItem(k),FR),corrupt);assert.equal((await snap()).storageOK,false);
 assert.deepEqual(await raw(),before);assert.deepEqual(errors,[]);assert.deepEqual(httpErrors,[]);assert.equal(await p.evaluate(()=>Object.keys(MIMI_HSK_AUDIO_RELEASE.entries).length),0);
 console.log("FR02_QA",JSON.stringify({device,inventory,hideShow:true,bookPersisted:true,speakingSelfReport:3,sentenceWrongCorrect:true,activityCount:8,freeReviewAllRoutes:true,silentAndStandard:true,legacyStoresUnchanged:true,corruptStorePreserved:true,commercialAudio:0,realDevice:false}));
 }finally{await b.close()}
}
(async()=>{for(const [e,d] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]])await run(e,d)})().catch(e=>{console.error(e);process.exitCode=1});
