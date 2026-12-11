"use strict";
const fs=require("fs"),vm=require("vm"),crypto=require("crypto"),assert=require("node:assert/strict"),{chromium,webkit,devices}=require("playwright");
const ctx=vm.createContext({});
vm.runInContext(fs.readFileSync("audio/preview/registry-02g4c.js","utf8"),ctx);
const entries=vm.runInContext("MIMI_AUDIO_PREVIEW.entries",ctx);
const files=new Map();
for(const [id,rs] of Object.entries(entries))for(const r of rs){
 assert.equal(r.learningPreview,true);assert.equal(r.commercialApproved,false);assert.equal(r.independentReview,false);
 assert.match(r.path,/^audio\/preview\/[a-zA-Z0-9_/-]+\.mp3$/);
 if(!files.has(r.path))files.set(r.path,crypto.createHash("sha256").update(fs.readFileSync(r.path)).digest("hex"));
 assert.equal(files.get(r.path),r.sha256,"Audio checksum "+id);
}
console.log("UPDATE08_AUDIO_FILES",JSON.stringify({registryTargets:Object.keys(entries).length,uniqueFiles:files.size,checksumVerified:files.size,independentApproval:false}));
const URL="http://127.0.0.1:8765/",KEY="mimi_web02_preview_v1";
async function run(engine,device){
 const b=await engine.launch({headless:true});
 try{
 const p=await b.newPage({...devices[device]});
 const errors=[],blocked=[],failed=[];
 p.on("pageerror",e=>errors.push(e.message));p.on("request",r=>{if(/melo-reviewed|vault-encrypted/.test(r.url()))blocked.push(r.url())});
 p.on("response",r=>{if(r.status()>=400&&r.url().startsWith(URL))failed.push(r.status()+" "+r.url())});
 await p.goto(URL);
 await p.locator('#nav [data-act="tab"][data-val="profile"]').click();
 await p.locator('[data-act="personal06settings"]').click();
 await p.locator('[data-act="choose"]').click();
 await p.locator('[data-act="teststart"]').click();
 for(const answer of ["xin chào","ba","giới thiệu","bản thân"]){
  const btn=p.locator('[data-act="testanswer"]');const i=await btn.evaluateAll((nodes,c)=>nodes.findIndex(x=>x.dataset.val===c),answer);assert(i>=0);await btn.nth(i).click();
 }
 assert.match(await p.locator("main").innerText(),/Đúng 4\/4 câu/);
 await p.locator('[data-act="route"][data-val="h1"]').click();
 const inventory=await p.evaluate(()=>{
  const report={routes:{},cards:0,units:0,pronAligned:0,pronFallback:0,eligible:0,registered:0,commercial:Object.keys(MIMI_HSK_AUDIO_RELEASE.entries).length};
  for(const [k,d] of Object.entries(DATA)){
   const topics=TOPICS[k],u=UNITS[k];let cursor=0;
   if(topics.length!==u.length)throw Error("topic count "+k);
   for(let j=0;j<topics.length;j++){const t=topics[j],x=u[j];if(t.start!==cursor||t.end<=t.start||!x[2][x[3]])throw Error("unit structure "+k+j);cursor=t.end}
   if(cursor!==d.items.length)throw Error("topic coverage "+k);
   for(const w of d.items){if(w.length<7||w.some(x=>typeof x!=="string"))throw Error("card structure");const a=MIMI_PRON.rows(w);if(a.aligned)report.pronAligned++;else report.pronFallback++;}
   report.routes[k]={cards:d.items.length,units:u.length};report.cards+=d.items.length;report.units+=u.length;
  }
  for(const [id,rs] of Object.entries(MIMI_AUDIO_PREVIEW.entries)){report.registered++;if(rs.some(r=>MIMI_BUILTIN_AUDIO.preview(id,r.id)))report.eligible++;}
  return report;
 });
 assert.equal(inventory.cards,424);assert.equal(inventory.units,140);assert.equal(inventory.pronAligned+inventory.pronFallback,424);assert.equal(inventory.commercial,0);
 // Exercise first card, wrong/correct selection, final-unit boundary and reload on every route.
 for(const k of ["h1","h2","office"]){
  if(k!=="h1"){await p.locator('[data-act="choose"]').click();await p.locator('[data-act="route"][data-val="'+k+'"]').click();}
  await p.locator('[data-act="lesson"]').click();
  assert.equal(await p.locator(".word .han").innerText(),await p.evaluate(k=>DATA[k].items[0][0],k));
  await p.locator('[data-act="lesson04stage"][data-val="1"]').click();await p.locator('[data-act="lesson04stage"][data-val="2"]').click();
  let correct=await p.evaluate(k=>DATA[k].items[state.pos[k]][2],k);
  let opts=p.locator('[data-act="answer"]');let wrong=await opts.evaluateAll((n,c)=>n.findIndex(x=>x.dataset.val!==c),correct);assert(wrong>=0);await opts.nth(wrong).click();
  assert.equal(await p.locator('[data-act="next"]').isDisabled(),true);
  let right=await opts.evaluateAll((n,c)=>n.findIndex(x=>x.dataset.val===c),correct);await opts.nth(right).click();await p.locator('[data-act="next"]').click();
  // Explicit seeded boundary fixture, not a claim all cards were clicked.
  await p.evaluate(k=>{state.pos[k]=DATA[k].items.length-1;change("lesson")},k);
  await p.locator('[data-act="lesson04stage"][data-val="1"]').click();await p.locator('[data-act="lesson04stage"][data-val="2"]').click();
  correct=await p.evaluate(k=>DATA[k].items[state.pos[k]][2],k);opts=p.locator('[data-act="answer"]');right=await opts.evaluateAll((n,c)=>n.findIndex(x=>x.dataset.val===c),correct);await opts.nth(right).click();
  await p.locator('[data-act="next"]').click();
  const ans=await p.evaluate(k=>String(UNITS[k][unitIndex][3]),k);
  await p.locator('[data-act="unitanswer"][data-val="'+ans+'"]').click();await p.locator('[data-act="unitnext"]').click();
  assert.equal(await p.evaluate(k=>state.done[k],k),true);
  const before=await p.evaluate(k=>localStorage.getItem(k),KEY);
  p.once("dialog",d=>d.dismiss());await p.locator('[data-act="restart"]').click();
  assert.equal(await p.evaluate(k=>localStorage.getItem(k),KEY),before);
  await p.reload();assert.equal(await p.evaluate(k=>state.done[k],k),true);
 }
 // Actual existing preview audio, separate from diagnostic beep.
 await p.locator('#nav [data-act="tab"][data-val="search"]').click();await p.locator("#query").fill("再见");
 const preview=p.locator('[data-mp3-action="preview"]').first();await preview.click();
 const status=p.locator(".mp3-panel").filter({has:p.locator(".mp3-status")});
 let playback="HOLD";
 try{await p.waitForFunction(()=>[...document.querySelectorAll(".mp3-status")].some(x=>/Đang phát bản thu học thử|Đã phát xong/.test(x.textContent)),{},{timeout:15000});playback="PREVIEW_PLAYED"}catch(e){playback="HOLD"}
 assert.deepEqual(errors,[]);assert.deepEqual(blocked,[]);assert.deepEqual(failed,[]);
 console.log("UPDATE08_QA",JSON.stringify({device,inventory,survey:"4/4",routeStartAndCompletionBoundary:3,restartCancelPreserved:true,progressReload:true,previewPlayback:playback,voiceDReleased:0,realDevice:false}));
 }finally{await b.close()}
}
(async()=>{for(const [e,d] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]])await run(e,d)})().catch(e=>{console.error(e);process.exitCode=1});
