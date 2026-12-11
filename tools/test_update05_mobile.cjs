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
  await page.evaluate(({KEY,legacy})=>localStorage.setItem(KEY,JSON.stringify(legacy)),{KEY,legacy});await page.reload();
  const old=await page.evaluate(k=>localStorage.getItem(k),KEY);
  await page.locator('#nav [data-act="tab"][data-val="review"]').click();
  assert.equal(await page.locator("h1").innerText(),"Ôn luyện ngắt quãng");
  assert.match(await page.locator("section").first().innerText(),/4 thẻ đến hạn/);
  await page.locator("#review05scope").selectOption("h1");
  assert.match(await page.locator("section").first().innerText(),/2 thẻ đến hạn/);
  const record=()=>page.evaluate(()=>({key:review05Key,word:DATA[review05Key.split(":")[0]].items[Number(review05Key.split(":")[1])],record:MIMI_RETENTION05.get(review05Key)}));
  let a=await record();const wrongChoices=page.locator('[data-act="review05answer"]');const wrongIndex=await wrongChoices.evaluateAll((nodes,c)=>nodes.findIndex(n=>n.dataset.val!==c),a.word[2]);assert(wrongIndex>=0);
  await wrongChoices.nth(wrongIndex).click();
  assert.match(await page.locator('p.answer[role="status"]').innerText(),/Chưa đúng/);
  assert.equal((await record()).record.level,0);assert.equal((await record()).record.wrong,1);
  await page.locator('[data-act="review05next"]').click();
  let b=await record();assert.notEqual(a.key,b.key);
  const correct=page.locator('[data-act="review05answer"]');const index=await correct.evaluateAll((nodes,c)=>nodes.findIndex(n=>n.dataset.val===c),b.word[2]);assert(index>=0);await correct.nth(index).click();
  assert.match(await page.locator('p.answer[role="status"]').innerText(),/Đúng!/);
  const result=await record();assert.equal(result.record.level,1);assert.equal(result.record.correct,1);assert.equal(result.record.due-result.record.last,86400000);
  await page.locator('[data-act="review05next"]').click();assert.match(await page.locator("main").innerText(),/Đã hết lượt ôn này/);
  assert.equal(await page.evaluate(k=>localStorage.getItem(k),KEY),old);
  await page.reload();await page.locator('#nav [data-act="tab"][data-val="review"]').click();assert.equal(await page.evaluate(k=>MIMI_RETENTION05.get(k).level,b.key),1);
  await page.locator('#nav [data-act="tab"][data-val="learn"]').click();await page.locator('[data-act="lesson"]').click();
  await page.locator('[data-act="lesson04stage"][data-val="1"]').click();await page.locator('[data-act="lesson04stage"][data-val="2"]').click();
  const w=await page.evaluate(()=>DATA.h1.items[state.pos.h1]);const choices=page.locator('[data-act="answer"]');const ix=await choices.evaluateAll((nodes,c)=>nodes.findIndex(n=>n.dataset.val===c),w[2]);assert(ix>=0);await choices.nth(ix).click();await page.locator('[data-act="next"]').click();
  assert(await page.evaluate(()=>MIMI_RETENTION05.get("h1:2")!==null));
  assert.deepEqual(errors,[]);assert.deepEqual(blocked,[]);
  console.log("UPDATE05_QA",JSON.stringify({device,migrated:4,reviewWrong:true,reviewCorrect:true,intervalDays:1,persistence:true,legacyProgressUnchangedDuringReview:true,lessonIntegration:true,gateBLocked:true,realDevice:false}));
 }finally{await browser.close()}
}
(async()=>{for(const [e,d] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]])await run(e,d)})().catch(e=>{console.error(e);process.exitCode=1});
