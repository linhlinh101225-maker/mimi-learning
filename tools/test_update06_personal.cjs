"use strict";
const {chromium,webkit,devices}=require("playwright"),assert=require("node:assert/strict");
const KEY="mimi_web02_preview_v1",RKEY="mimi_retention05_v1";
async function run(engine,device){
 const browser=await engine.launch({headless:true});
 try{
  const page=await browser.newPage({...devices[device]});const errors=[],blocked=[];
  page.on("pageerror",e=>errors.push(e.message));page.on("request",r=>{if(/melo-reviewed|vault-encrypted/.test(r.url()))blocked.push(r.url())});
  await page.goto("http://127.0.0.1:8765/");
  const legacy={route:"h1",pos:{h1:2,h2:1,office:0},done:{h1:false,h2:false,office:false},miss:{"office:0":2},unitPass:{"h1:0":true},webVersion:8};
  const retention={schema:1,records:{"h1:0":{due:1,level:0,correct:0,wrong:1,last:1}}};
  await page.evaluate(({KEY,RKEY,legacy,retention})=>{localStorage.setItem(KEY,JSON.stringify(legacy));localStorage.setItem(RKEY,JSON.stringify(retention))},{KEY,RKEY,legacy,retention});await page.reload();
  const old=await page.evaluate(({KEY,RKEY})=>[localStorage.getItem(KEY),localStorage.getItem(RKEY)],{KEY,RKEY});
  const checks=await page.evaluate(()=>{
   const m=MIMI_PERSONAL06,s=MIMI_OFFICE03_DATA.scenarios;
   const a=m.recommend("h1",false,{due:12},s),b=m.recommend("h1",false,{due:1},s),c=m.recommend("h1",true,{due:0},s);
   return {busy:a.action,light:b.action,done:c.action,quota:a.quota,invalid:m.configure("goal","999")};
  });
  assert.deepEqual(checks,{busy:"review",light:"lesson",done:"office",quota:10,invalid:false});
  await page.locator('button[data-act="personal06settings"]').click();
  await page.locator("#personal06goal").selectOption("5");await page.locator("#personal06focus").selectOption("review");
  await page.locator('button[data-act="personal06review"]').click();
  assert.equal(await page.locator("#review05scope").inputValue(),"h1");
  assert.match(await page.locator("section").first().innerText(),/2 thẻ đến hạn/);
  await page.locator('#nav [data-act="tab"][data-val="learn"]').click();
  await page.locator('button[data-act="personal06settings"]').click();
  await page.locator("#personal06focus").selectOption("office");
  await page.locator('button[data-act="personal06scenario"][data-val="S01"]').first().click();
  assert.equal(await page.locator("#office03scenario").inputValue(),"0");
  let alt=0,completed=0;
  // Explore original main/alternate branches without editing or inventing corpus content.
  for(let i=0;i<20;i++){
   await page.locator("#office03scenario").selectOption(String(i));
   for(let j=0;j<2;j++){
    const choices=await page.evaluate(({i,j})=>MIMI_OFFICE03.options(MIMI_OFFICE03_DATA.scenarios[i].turns[j]).map(x=>x.route),{i,j});
    if(j===0&&choices.includes("wrong")){
     await page.locator('[data-office03="answer"][data-value="'+choices.indexOf("wrong")+'"]').click();
     assert.match(await page.locator('p.notice[role="status"]').innerText(),/chưa khớp mục tiêu/);
    }
    const selected=j===0&&choices.includes("alternate")?"alternate":"main";
    await page.locator('[data-office03="answer"][data-value="'+choices.indexOf(selected)+'"]').click();
    if(selected==="alternate"){
     const text=await page.evaluate(i=>MIMI_OFFICE03.boss(MIMI_OFFICE03_DATA.scenarios[i].turns[1].alternateBoss).zh,i);
     assert(await page.locator(".han").evaluateAll((nodes,text)=>nodes.some(n=>n.textContent===text),text));alt++;
    }
   }
   assert.match(await page.locator('p[role="status"]').last().innerText(),/Đã hoàn thành 2 lượt/);completed++;
  }
  const snap=await page.evaluate(()=>MIMI_PERSONAL06.snapshot());
  assert.equal(Object.values(snap.tutor).filter(x=>x.completed===1).length,20);
  assert.equal(Object.values(snap.tutor).reduce((n,x)=>n+x.right,0),40);
  assert.equal(alt,5);
  assert.deepEqual(await page.evaluate(({KEY,RKEY})=>[localStorage.getItem(KEY),localStorage.getItem(RKEY)],{KEY,RKEY}),old);
  await page.reload();await page.locator('#nav [data-act="tab"][data-val="profile"]').click();await page.locator('[data-act="personal06settings"]').click();
  assert.equal(await page.locator("#personal06goal").inputValue(),"5");assert.equal(await page.locator("#personal06focus").inputValue(),"office");
  assert.deepEqual(await page.evaluate(()=>MIMI_PERSONAL06.snapshot()),snap);
  assert.deepEqual(errors,[]);assert.deepEqual(blocked,[]);
  console.log("UPDATE06_QA",JSON.stringify({device,preferences:true,recommendations:true,scope:true,completed,alternateBranches:alt,correctSelections:40,legacyAndRetentionUnchanged:true,persistence:true,gateBLocked:true,realDevice:false}));
 }finally{await browser.close()}
}
(async()=>{for(const [e,d] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]])await run(e,d)})().catch(e=>{console.error(e);process.exitCode=1});
