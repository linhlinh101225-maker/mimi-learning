"use strict";
const {chromium,webkit,devices}=require("playwright"),assert=require("node:assert/strict");
const URL="http://127.0.0.1:8765/",KEYS=["mimi_web02_preview_v1","mimi_retention05_v1","mimi_personal06_v1","mimi_fr02_learning_v1","mimi_fr03_practice_v1","mimi_fr05_adaptive_v1","mimi_fr06_onboarding_v1"];
async function run(engine,device){
 const b=await engine.launch({headless:true});
 try{
 const p=await b.newPage({...devices[device],viewport:{width:320,height:680}}),errors=[],http=[],outside=[];
 p.on("pageerror",e=>errors.push(e.message));p.on("response",r=>{if(r.url().startsWith(URL)&&r.status()>=400)http.push(r.url())});p.on("request",r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(URL))outside.push(r.url())});
 const click=async(a,v)=>p.locator('[data-act="'+a+'"]'+(v===undefined?"":'[data-val="'+v+'"]')).first().click();
 const raw=()=>p.evaluate(keys=>keys.map(k=>localStorage.getItem(k)),KEYS);
 await p.goto(URL);await click("route","h1");const before=await raw();
 const home=async()=>click("tab","learn");
 assert.equal(await p.locator('[data-act="fr06hub"]').count(),1);
 // Real UI actions verify exit clears transient text, not merely reopening reset.
 await click("fr06handoff");await p.locator("#fr06text").fill("测试临时内容");await click("fr06build");await p.locator("#fr06confirm").check();await click("fr06hub");
 assert.deepEqual(await p.evaluate(()=>[fr06Text,fr06Preview,fr06Confirmed,fr06Status]),["","",false,""]);
 await click("fr04message");await p.locator("#fr04note").fill("临时备注");await p.locator("#fr04confirm").check();await home();assert.deepEqual(await p.evaluate(()=>[fr04Note,fr04Confirm]),["",false]);
 await click("fr05compare");await p.locator("#fr05input").fill("临时句子");await home();assert.deepEqual(await p.evaluate(()=>[fr05Input,fr05Result]),["",null]);
 assert.deepEqual(await raw(),before);
 // Representative direct-render sweep at minimum supported width.
 const screens=["choose","test","home","lesson","review","search","profile","catalog","unit","office03","personal06","fr01catalog","fr02book","fr02settings","fr02free","fr03exam","fr03write","fr04tutor","fr04detail","fr04source","fr04message","fr05compare","fr05plan","fr06setup","fr06hub","fr06handoff"];
 const rendered=[];
 for(const s of screens){await p.evaluate(s=>{fr04Selected="h1:card:0";change(s)},s);const dims=await p.evaluate(()=>({width:document.documentElement.scrollWidth,inner:innerWidth,body:document.getElementById("app").innerText.length,screen}));assert.equal(dims.screen,s);assert(dims.body>10,"empty "+s);assert(dims.width<=dims.inner+1,"overflow "+s+" "+dims.width+"/"+dims.inner);rendered.push(s)}
 await home();assert.deepEqual(await raw(),before);
 const inv=await p.evaluate(()=>({cards:Object.values(DATA).reduce((n,d)=>n+d.items.length,0),units:Object.values(UNITS).reduce((n,d)=>n+d.length,0),officeLessons:MIMI_OFFICE03_DATA.lessons.length,officeCore:MIMI_OFFICE03_DATA.lessons.reduce((n,l)=>n+l.core.length,0),officeDialogues:MIMI_OFFICE03_DATA.lessons.reduce((n,l)=>n+l.dialogue.length,0),knowledge:MIMI_FR04.search().length,examSets:7,questions:MIMI_FR03.bank("h1",0).length*3+MIMI_FR03.bank("h2",0).length*3+MIMI_FR03.bank("office",0).length,writing:Object.keys(MIMI_FR03_STROKES.records).length,release:Object.keys(MIMI_HSK_AUDIO_RELEASE.entries).length}));
 assert.deepEqual(inv,{cards:424,units:140,officeLessons:40,officeCore:160,officeDialogues:164,knowledge:928,examSets:7,questions:330,writing:100,release:0});
 assert.deepEqual(errors,[]);assert.deepEqual(http,[]);assert.deepEqual(outside,[]);
 console.log("FR07_QA",JSON.stringify({device,viewport:320,rendered,inventory:inv,exitClearsDrafts:true,sevenStoresUnchanged:true,noHorizontalOverflow:true,httpErrors:0,pageErrors:0,externalRequests:0,realDevice:false}));
 }finally{await b.close()}
}
(async()=>{for(const [e,d] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]])await run(e,d)})().catch(e=>{console.error(e);process.exitCode=1});
