"use strict";
const {chromium,webkit,devices}=require("playwright"),assert=require("node:assert/strict");
const URL="http://127.0.0.1:8765/",KEYS=["mimi_web02_preview_v1","mimi_retention05_v1","mimi_personal06_v1","mimi_fr02_learning_v1","mimi_fr03_practice_v1"];
async function run(engine,device){
 const b=await engine.launch({headless:true});
 try{
 const p=await b.newPage({...devices[device]});const errors=[],http=[];p.on("pageerror",e=>errors.push(e.message));p.on("response",r=>{if(r.url().startsWith(URL)&&r.status()>=400)http.push(r.url())});
 const click=async(a,v)=>p.locator('[data-act="'+a+'"]'+(v===undefined?"":'[data-val="'+v+'"]')).first().click();
 const raw=()=>p.evaluate(keys=>keys.map(k=>localStorage.getItem(k)),KEYS);
 await p.goto(URL);await click("route","h1");const before=await raw();
 const inventory=await p.evaluate(()=>{const rows=MIMI_FR04.search();const counts={};for(const r of rows){counts[r.kind]=(counts[r.kind]||0)+1;if(!r.source||MIMI_FR04.get(r.id)!==r)throw Error("source "+r.id)}if(new Set(rows.map(r=>r.id)).size!==rows.length)throw Error("duplicate");let variants=0;for(const [i,g] of MIMI_FR04.groups.entries())for(const [j,v] of g.variants.entries()){const a=MIMI_FR04.compose(i,j,false,false);if(JSON.stringify(a.map(x=>x.zh))!==JSON.stringify(v.refs.map(([l,c])=>MIMI_OFFICE03_DATA.lessons[l-1].core[c-1].zh)))throw Error("message refs");variants++}return {total:rows.length,counts,groups:MIMI_FR04.groups.length,variants}});
 assert.equal(inventory.total,928);assert.deepEqual(inventory.counts,{card:424,unit:140,officeLesson:40,core:160,dialogue:164});assert.equal(inventory.groups,12);assert.equal(inventory.variants,36);
 assert(await p.evaluate(()=>MIMI_FR04.norm("lǜ")===MIMI_FR04.norm("lv")&&MIMI_FR04.norm("lü")!==MIMI_FR04.norm("lu")&&MIMI_FR04.norm("Cảm ơn")==="cam on"));
 await click("fr04enter");assert.equal(await p.locator('[data-act="fr04detail"]').count(),16);await click("fr04page","1");assert.match(await p.locator("#fr04matches").innerText(),/Trang 2\//);
 await p.locator("#fr04query").fill("爸爸");assert(await p.locator('[data-act="fr04detail"]').count()>0);await click("fr04detail","h1:card:0");assert.match(await p.locator("main").innerText(),/Nguồn:/);await click("fr04source","h1:card:0");assert.match(await p.locator("main").innerText(),/không đánh dấu hoàn thành/);assert.deepEqual(await raw(),before);
 await click("fr04detail","h1:card:0");await click("fr04tutor");await p.locator("#fr04query").fill("zzznomatchzzzz");assert.match(await p.locator("#fr04matches").innerText(),/Không tìm thấy/);
 await p.locator("#fr04query").fill("");await p.locator("#fr04route").selectOption("office");await p.locator("#fr04kind").selectOption("core");assert.match(await p.locator("#fr04matches").innerText(),/160 bản ghi/);await click("fr04detail","OC-L001:core:0");await click("fr04original","OC-L001");assert.equal(await p.locator("#office03lesson").inputValue(),"0");
 await click("tab","learn");await click("lesson");await click("fr04context","h1:0");assert.match(await p.locator("main").innerText(),/Đang tra trong bài học/);assert(await p.evaluate(()=>MIMI_FR04.search("",fr04Route,fr04Kind,fr04Context).every(r=>r.route==="h1"&&r.lesson===0)));await click("fr04back");assert.equal(await p.locator(".word .han").innerText(),"爸爸");
 await click("tab","learn");await click("fr04message");assert.equal(await p.locator("#fr04group option").count(),12);
 for(let i=0;i<12;i++){await p.locator("#fr04group").selectOption(String(i));assert.equal(await p.locator("#fr04variant option").count(),3);for(let j=0;j<3;j++){await p.locator("#fr04variant").selectOption(String(j));assert.equal(await p.locator("#fr04preview").inputValue(),await p.evaluate(()=>fr04MessageText()));assert(await p.locator("#fr04copy").isDisabled())}}
 await p.locator("#fr04greet").check();await p.locator("#fr04thanks").check();await p.locator("#fr04confirm").check();assert(await p.locator("#fr04copy").isEnabled());await p.locator("#fr04note").fill("测试");assert(await p.locator("#fr04copy").isDisabled());assert.match(await p.locator("#fr04preview").inputValue(),/测试$/);
 // Stub clipboard deliberately to verify confirmation and exact outgoing content; real OS clipboard untested.
 await p.evaluate(()=>{Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async t=>{window.__fr04Copied=t}}})});await p.locator("#fr04confirm").check();await click("fr04copy");await p.waitForFunction(()=>typeof window.__fr04Copied==="string");assert.equal(await p.evaluate(()=>window.__fr04Copied),await p.locator("#fr04preview").inputValue());
 await p.evaluate(()=>Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async()=>{throw Error("denied")}}}));await click("fr04copy");await p.waitForFunction(()=>document.getElementById("fr04copystatus").textContent.includes("Không thể"));
 await click("fr04clear");assert.equal(await p.locator("#fr04note").inputValue(),"");assert(await p.locator("#fr04copy").isDisabled());assert.deepEqual(await raw(),before);
 await click("tab","review");await click("fr03exam");await click("fr03start");await click("tab","learn");await click("fr04enter");assert.match(await p.locator("main").innerText(),/Hoàn thành đề luyện/);await p.evaluate(()=>MIMI_FR03.finish());await click("tab","learn");await click("office03");
 await p.locator("#fr04typed").fill("abc");await p.locator('[data-office03="typed"]').click();assert.match(await p.locator('[role="status"]').innerText(),/Nhập chữ Hán/);
 await p.locator("#fr04typed").fill("这句话不存在");await p.locator('[data-office03="typed"]').click();assert.match(await p.locator('[role="status"]').innerText(),/Không kết luận/);
 const good=await p.evaluate(()=>MIMI_OFFICE03.core(MIMI_OFFICE03_DATA.scenarios[0].turns[0].good).zh);
 await p.locator("#fr04typed").fill(good);await p.locator('[data-office03="typed"]').click();assert.match(await p.locator("main").innerText(),/Lượt 2\/2/);
 assert.equal(await p.evaluate(()=>Object.keys(MIMI_HSK_AUDIO_RELEASE.entries).length),0);assert.deepEqual(errors,[]);assert.deepEqual(http,[]);
 console.log("FR04_QA",JSON.stringify({device,inventory,normalizedSearch:true,filters:true,sourceNavigation:true,context:true,messageVariantsUI:36,copyGuard:true,clipboardFixture:true,examGuard:true,typedMatched:true,readOnlyToolsPreservedFiveStores:true,commercialAudio:0,realDevice:false}));
 }finally{await b.close()}
}
(async()=>{for(const [e,d] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]])await run(e,d)})().catch(e=>{console.error(e);process.exitCode=1});
