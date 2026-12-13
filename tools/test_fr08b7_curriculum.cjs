const assert=require("node:assert/strict"),{chromium,webkit,devices}=require("playwright");
const report=require("../audio/fr08b7-coverage-audit.json");
const base="http://127.0.0.1:8765/";
(async()=>{for(const [engine,device] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]]){
 const b=await engine.launch();try{
 const p=await b.newPage({...devices[device]});const errors=[];p.on("pageerror",e=>errors.push(e.message));
 await p.goto(base);await p.locator("#app").waitFor();
 const result=await p.evaluate(()=>{
  const before=JSON.stringify(localStorage),counts={},preview=new Set();let cards=0,lessons=0,exercises=0;
  if(globalThis.MIMI_FR08B7)throw Error("QA unexpectedly enabled");
  for(const [k,d] of Object.entries(DATA)){
   counts[k]={lessons:TOPICS[k].length,cards:d.items.length,targets:2*d.items.length+UNITS[k].length,preview:0};
   for(let i=0;i<d.items.length;i++){
    state.route=k;state.pos[k]=i;screen="lesson";lesson04Stage=0;render(false);
    if(app.querySelector(".word .han")?.textContent!==d.items[i][0])throw Error("card mismatch");
    if(app.querySelector("[data-fr08b7-target]"))throw Error("QA leaked into ordinary lesson");
    for(const btn of app.querySelectorAll('[data-mp3-action="preview"]'))preview.add(btn.dataset.id);
    lesson04Stage=1;render(false);if(app.querySelector(".lesson04-example")?.textContent!==d.items[i][5])throw Error("example mismatch");
    cards++;
   }
   for(let j=0;j<TOPICS[k].length;j++){
    state.route=k;unitIndex=j;unitFeedback=true;screen="unit";render(false);
    if(app.querySelector("h1")?.textContent!==TOPICS[k][j].title)throw Error("unit title mismatch");
    for(const btn of app.querySelectorAll('[data-mp3-action="preview"]'))preview.add(btn.dataset.id);
    exercises++;lessons++;
   }
  }
  for(const [k,c] of Object.entries(counts))c.preview=[...preview].filter(id=>id.startsWith(k+"-")||id.startsWith("unit-"+k+"-")).length;
  if(Object.keys(MIMI_HSK_AUDIO_RELEASE.entries).length!==0)throw Error("Gate B opened");
  if(JSON.stringify(localStorage)!==before)throw Error("render changed stored progress");
  return {cards,lessons,exercises,preview:preview.size,counts};
 });
 assert.equal(result.cards,424);assert.equal(result.lessons,140);assert.equal(result.exercises,140);assert.equal(result.preview,232);
 for(const k of ["h1","h2","office"])for(const field of ["lessons","cards","targets","preview"])assert.equal(result.counts[k][field],report.byRoute[k][field]);
 console.log("FR08B7_CURRICULUM_PASS",device,JSON.stringify(result),"stored progress and Gate B unchanged");
 await p.goto(base+"?audioqa=1");await p.waitForFunction(()=>!!globalThis.MIMI_FR08B7);
 await p.evaluate(()=>{change("office03");MIMI_OFFICE03.openLesson("OC-L002");MIMI_OFFICE03.action("mode","silent");render(false);});
 assert.equal(await p.locator("[data-fr08b7-target]").count(),0);
 await p.evaluate(()=>{MIMI_OFFICE03.action("mode","listen");render(false);});
 const open=p.locator('[data-fr08b7-target="office-supp-007"] [data-fr08b7-open]').first();
 await open.click();await p.locator('[data-fr08b7-panel]').waitFor();
 const panel=p.locator('[data-fr08b7-panel]');assert.ok(await panel.getByText("收到。 · Shōudào.",{exact:true}).isVisible());assert.equal(await panel.getByText("今天下午三点开会。 · Jīntiān xiàwǔ sān diǎn kāihuì.",{exact:true}).isVisible(),false);
 await p.evaluate(()=>{MIMI_OFFICE03.action("section","dialogue");render(false);});
 await p.waitForFunction(()=>!document.querySelector("[data-fr08b7-panel]"));
 await p.locator('[data-fr08b7-target="office-supp-011"] [data-fr08b7-open]').first().click();
 assert.ok(await p.locator('[data-fr08b7-panel]').getByText("今天下午三点开会。 · Jīntiān xiàwǔ sān diǎn kāihuì.",{exact:true}).isVisible());
 await p.evaluate(()=>{MIMI_OFFICE03.openLesson("OC-L005");MIMI_OFFICE03.action("step",1);render(false);});
 await p.waitForFunction(()=>!document.querySelector("[data-fr08b7-panel]"));
 await p.locator('[data-fr08b7-target="office-supp-019"] [data-fr08b7-open]').first().click();
 assert.ok(await p.locator('[data-fr08b7-panel]').getByText("好的，谢谢您。 · Hǎo de, xièxie nín.",{exact:true}).isVisible());
 await p.evaluate(()=>{MIMI_OFFICE03.action("mode","silent");render(false);});
 await p.waitForFunction(()=>!document.querySelector("[data-fr08b7-panel]"));
 assert.equal(await p.locator("[data-fr08b7-target]").count(),0);
 assert.deepEqual(errors,[]);
 console.log("FR08B7_INLINE_PASS",device,"three exact QA markers, correct target focus, silent-mode exclusion, navigation cleanup; no live OAuth/private audio test");
 }finally{await b.close();}
}})().catch(e=>{console.error(e);process.exitCode=1});