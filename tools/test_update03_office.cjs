"use strict";
const {chromium,webkit,devices}=require("playwright"),assert=require("node:assert/strict");
async function run(engine,device){
 const b=await engine.launch({headless:true});
 try{
 const p=await b.newPage({...devices[device]});const errors=[],blocked=[];
 p.on("pageerror",e=>errors.push(e.message));p.on("request",r=>{if(/melo-reviewed|vault-encrypted/.test(r.url()))blocked.push(r.url())});
 await p.goto("http://127.0.0.1:8765/");
 await p.locator('[data-act="route"][data-val="h1"]').click();
 const key="mimi_web02_preview_v1";const before=await p.evaluate(k=>localStorage.getItem(k),key);
 await p.locator('[data-act="office03"]').click();
 assert.equal(await p.locator('h1').innerText(),"Gia sư công sở Mimi");
 const counts=await p.evaluate(()=>({lessons:MIMI_OFFICE03_DATA.lessons.length,phrases:MIMI_OFFICE03_DATA.lessons.reduce((n,l)=>n+l.core.length,0),dialogue:MIMI_OFFICE03_DATA.lessons.reduce((n,l)=>n+l.dialogue.length,0),scenarios:MIMI_OFFICE03_DATA.scenarios.length,turns:MIMI_OFFICE03_DATA.scenarios.reduce((n,l)=>n+l.turns.length,0),cards:Object.values(DATA).reduce((n,l)=>n+l.items.length,0),units:Object.values(UNITS).reduce((n,l)=>n+l.length,0)}));
 assert.deepEqual(counts,{lessons:40,phrases:160,dialogue:164,scenarios:20,turns:40,cards:424,units:140});
 assert.equal(await p.locator(".mp3-panel").count(),0);
 await p.locator('[data-office03="step"][data-value="1"]').click();
 assert.equal(await p.locator(".han").first().innerText(),"早上好。");
 await p.locator('[data-office03="section"][data-value="dialogue"]').click();
 assert.equal(await p.locator(".han").first().innerText(),"早上好，小李。");
 await p.locator("#office03lesson").selectOption("39");
 const all=await p.evaluate(()=>MIMI_OFFICE03_DATA.scenarios.every(z=>z.turns.every(q=>MIMI_OFFICE03.boss(q.boss)?.zh&&MIMI_OFFICE03.core(q.good)?.zh&&(!q.alt||MIMI_OFFICE03.core(q.alt)?.zh)&&(q.bads||[]).every(r=>MIMI_OFFICE03.core(r)?.zh))));
 assert.equal(all,true);
 let completed=0;
 for(let i=0;i<20;i++){
  await p.locator("#office03scenario").selectOption(String(i));
  for(let j=0;j<2;j++){
   const choices=await p.evaluate(({i,j})=>{const q=MIMI_OFFICE03_DATA.scenarios[i].turns[j];return MIMI_OFFICE03.options(q).map(x=>x.route)}, {i,j});
   if(j===0&&choices.includes("wrong")){await p.locator('[data-office03="answer"][data-value="'+choices.indexOf("wrong")+'"]').click();assert.match(await p.locator('[role="status"]').last().innerText(),/chưa khớp mục tiêu/)}
   await p.locator('[data-office03="answer"][data-value="'+choices.indexOf("main")+'"]').click();
  }
  assert.match(await p.locator('[role="status"]').last().innerText(),/Đã hoàn thành 2 lượt/);completed++;
 }
 const coverage=await p.evaluate(()=>{let all=MIMI_OFFICE03_DATA.lessons.flatMap(l=>[...l.core,...l.dialogue]);return {total:all.length,available:all.filter(x=>MIMI_BUILTIN_AUDIO.exactOffice(x.zh,x.py)).length}});
 await p.locator('[data-office03="mode"][data-value="listen"]').click();
 assert.equal(await p.evaluate(k=>localStorage.getItem(k),key),before);
 await p.locator('[data-act="tab"][data-val="learn"]').click();await p.locator('[data-act="lesson"]').click();
 assert.equal(await p.locator(".han").first().innerText(),"爸爸");
 assert.deepEqual(errors,[]);assert.deepEqual(blocked,[]);
 console.log("UPDATE03_QA",JSON.stringify({device,counts,completedScenarios:completed,progressUnchanged:true,coverage,voiceDReleased:0,realDevice:false}));
 }finally{await b.close()}
}
(async()=>{for(const [e,d] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]])await run(e,d)})().catch(e=>{console.error(e);process.exitCode=1});
