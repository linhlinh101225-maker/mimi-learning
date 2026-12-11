"use strict";
const {chromium,webkit,devices}=require("playwright");
const assert=require("node:assert/strict");
const KEY="mimi_web02_preview_v1";
const url="http://127.0.0.1:8765/";
async function check(engine,device){
 const browser=await engine.launch({headless:true});
 try{
  const ctx=await browser.newContext({...devices[device]});
  const page=await ctx.newPage();
  const errors=[],newAudioRequests=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.on("request",r=>{if(r.url().includes("/audio/melo-reviewed/"))newAudioRequests.push(r.url())});
  await page.goto(url);
  await page.locator('[data-act="route"][data-val="h1"]').click();
  await page.locator('[data-act="lesson"]').click();
  assert.equal(await page.locator(".han").innerText(),"爸爸");
  assert.equal(await page.getByRole("button",{name:"🔊 Giọng D",exact:true}).count(),0);
  assert.equal(await page.locator('[data-act="next"]').isDisabled(),true);
  const meaning=await page.locator(".meaning").innerText();
  const options=page.locator('[data-act="answer"]');
  let wrong=null;
  for(let i=0;i<await options.count();i++){
    if(await options.nth(i).getAttribute("data-val")!==meaning){wrong=options.nth(i);break}
  }
  assert(wrong);await wrong.click();
  const state=()=>page.evaluate(k=>JSON.parse(localStorage.getItem(k)),KEY);
  assert.equal((await state()).miss["h1:0"],1);
  // Exercise the original real MP3 diagnostic, not a synthetic language sample.
  const test=page.locator('[data-mp3-action="test"]');
  const diagnosticStatus=page.locator(".mp3-status");
  await test.click();
  let audioResult="HOLD";
  try{
    await page.waitForFunction(()=>Array.from(document.querySelectorAll(".mp3-status")).some(n=>/Đang phát tiếng bíp MP3|File MP3 đã phát xong/.test(n.textContent)),{},{timeout:12000});
    audioResult="DIAGNOSTIC_MP3_PLAYED";
  }catch(e){audioResult=(await diagnosticStatus.innerText()).slice(0,200)}
  await page.locator('[data-act="home"]').first().click();
  await page.locator('[data-act="choose"]').click();
  await page.locator('[data-act="route"][data-val="h2"]').click();
  await page.locator('[data-act="choose"]').click();
  await page.locator('[data-act="route"][data-val="office"]').click();
  await page.reload();
  const retained=await state();
  assert.equal(retained.route,"office");assert.equal(retained.miss["h1:0"],1);
  await page.locator('[data-act="choose"]').click();
  await page.locator('[data-act="route"][data-val="h1"]').click();
  await page.locator('[data-act="lesson"]').click();
  assert.equal(await page.locator(".han").innerText(),"爸爸");
  assert.equal(newAudioRequests.length,0);
  assert.deepEqual(errors,[]);
  console.log("M05_QC007",JSON.stringify({device,engine:engine.name(),emulated:true,progressPreserved:true,routeSwitch:true,lockedD:true,diagnosticPlayback:audioResult,realDPlaybackTested:false}));
  await ctx.close();
 }finally{await browser.close()}
}
(async()=>{
 const results=await Promise.allSettled([check(chromium,"Pixel 5"),check(webkit,"iPhone 12")]);
 for(const r of results)if(r.status==="rejected"){console.error(r.reason);process.exitCode=1}
})().catch(e=>{console.error(e);process.exitCode=1});
