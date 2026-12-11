"use strict";
const assert=require("node:assert/strict");
const {chromium,webkit,devices}=require("playwright");
const url="http://127.0.0.1:8765/";
const KEY="mimi_web02_preview_v1";
async function test(engine,device){
 const browser=await engine.launch({headless:true});
 try{
  const p=await browser.newPage({...devices[device]});
  const errors=[],blocked=[];p.on("pageerror",e=>errors.push(e.message));p.on("request",r=>{if(/melo-reviewed|vault-encrypted/.test(r.url()))blocked.push(r.url())});
  await p.goto(url);
  await p.locator('[data-act="route"][data-val="h1"]').click();
  await p.locator('[data-act="lesson"]').click();
  assert.match(await p.locator(".lesson04-steps .active").innerText(),/Học từ/);
  assert.equal(await p.locator(".word .han").innerText(),"爸爸");
  const before=await p.evaluate(k=>localStorage.getItem(k),KEY);
  await p.locator('[data-act="lesson04stage"][data-val="1"]').click();
  assert.match(await p.locator(".lesson04-steps .active").innerText(),/Vận dụng/);
  assert.equal(await p.locator(".lesson04-example").innerText(),"爸爸！");
  await p.locator('[data-act="lesson04stage"][data-val="2"]').click();
  assert.match(await p.locator(".lesson04-steps .active").innerText(),/Ghi nhớ/);
  assert.equal(await p.locator('[data-act="next"]').isDisabled(),true);
  assert.equal(await p.evaluate(k=>localStorage.getItem(k),KEY),before);
  await p.locator('[data-act="answer"]').filter({hasText:"bố"}).click();
  assert.equal(await p.locator('[data-act="next"]').isDisabled(),false);
  await p.locator('[data-act="next"]').click();
  assert.equal(await p.locator(".word .han").innerText(),"妈妈");
  assert.match(await p.locator(".lesson04-steps .active").innerText(),/Học từ/);
  await p.reload();
  await p.locator('[data-act="lesson"]').click();
  assert.equal(await p.locator(".word .han").innerText(),"妈妈");
  // Exercise all 424 existing cards in every stage; use in-page state only and restore afterwards.
  const sweep=await p.evaluate(()=>{
   const original=JSON.stringify(state),saved=localStorage.getItem(KEY),screen0=screen,stage0=lesson04Stage,feedback0=feedback;
   let cards=0,units=0,stages=0,unitLast=0;
   try{
    for(const [k,d] of Object.entries(DATA)){
     state.route=k;
     for(let i=0;i<d.items.length;i++){
      state.pos[k]=i;feedback=null;
      for(let j=0;j<3;j++){lesson04Stage=j;const html=lesson();if(!html.includes('lesson04-steps')||!html.includes(E(d.items[i][0]))&&j!==1)throw Error("stage content "+k+"/"+i+"/"+j);if(j===2&&(!html.includes('data-act="next" disabled')||!html.includes(E(d.items[i][2]))))throw Error("answer guard");stages++}
      cards++;
     }
     for(let j=0;j<TOPICS[k].length;j++){
      state.pos[k]=TOPICS[k][j].end-1;lesson04Stage=2;feedback="ok";if(!lesson().includes("Bài tập cuối bài"))throw Error("unit entry");unitLast++;
      units++;
     }
    }
   }finally{state=JSON.parse(original);screen=screen0;lesson04Stage=stage0;feedback=feedback0;render(false)}
   return {cards,units,stages,unitLast,storageUnchanged:localStorage.getItem(KEY)===saved};
  });
  assert.deepEqual(sweep,{cards:424,units:140,stages:1272,unitLast:140,storageUnchanged:true});
  // Correct answer at the end of the first unit, and actual unit transition.
  await p.evaluate(()=>{state.pos.h1=TOPICS.h1[0].end-1;change("lesson");});
  await p.locator('[data-act="lesson04stage"][data-val="1"]').click();
  await p.locator('[data-act="lesson04stage"][data-val="2"]').click();
  const correct=await p.evaluate(()=>DATA.h1.items[state.pos.h1][2]);
  await p.locator('[data-act="answer"]').filter({hasText:correct}).first().click();
  await p.locator('[data-act="next"]').click();
  const answer=await p.evaluate(()=>String(UNITS.h1[0][3]));
  await p.locator('[data-act="unitanswer"][data-val="'+answer+'"]').click();
  await p.locator('[data-act="unitnext"]').click();
  assert.equal(await p.evaluate(()=>state.unitPass["h1:0"]),true);
  assert.equal(await p.evaluate(()=>state.pos.h1),await p.evaluate(()=>TOPICS.h1[0].end));
  await p.locator('[data-act="home"]').first().click();
  await p.locator('[data-act="office03"]').click();
  assert.equal(await p.locator('h1').innerText(),"Gia sư công sở Mimi");
  assert.deepEqual(errors,[]);assert.deepEqual(blocked,[]);
  console.log("UPDATE04_QA",JSON.stringify({device,...sweep,unitFlow:true,retainedProgress:true,office03:true,gateBLocked:true,realDevice:false}));
 }finally{await browser.close()}
}
(async()=>{for(const [engine,device] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]])await test(engine,device)})().catch(e=>{console.error(e);process.exitCode=1});
