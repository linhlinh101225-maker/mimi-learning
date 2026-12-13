const assert=require("node:assert/strict"),fs=require("node:fs"),{createHash}=require("node:crypto"),{chromium,webkit,devices}=require("playwright");
const registry=JSON.parse(fs.readFileSync("audio/preview/registry-02g4c.js","utf8").split("Object.freeze(")[1].split(");")[0]).entries;
let fileCount=0;const seen=new Map();for(const rows of Object.values(registry))for(const r of rows){if(!seen.has(r.path)){const b=fs.readFileSync(r.path);assert.equal(createHash("sha256").update(b).digest("hex"),r.sha256,r.path);seen.set(r.path,r.sha256);fileCount++;}else assert.equal(seen.get(r.path),r.sha256);}
console.log("FR08B8_EXISTING_BYTES_PASS",Object.keys(registry).length,fileCount);
(async()=>{for(const [engine,device] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]]){
const b=await engine.launch();try{const p=await b.newPage({...devices[device]});const external=[],errors=[];
p.on("request",r=>{if(!r.url().startsWith("http://127.0.0.1:8765/")&&!r.url().startsWith("data:")&&!r.url().startsWith("blob:"))external.push(r.url());});p.on("pageerror",e=>errors.push(e.message));
await p.goto("http://127.0.0.1:8765/?audioqa=1");await p.locator("#app").waitFor();
const result=await p.evaluate(()=>{
const before=JSON.stringify(localStorage),available=new Set();let cards=0,lessons=0,suppOccurrences=0,suppAvailable=0;
if(globalThis.MIMI_FR08B7)throw Error("Owner QA leaked");
if(Object.keys(MIMI_FR08B8_DIRECT.entries).length||Object.keys(MIMI_HSK_AUDIO_RELEASE.entries).length)throw Error("Unapproved release");
for(const [k,d] of Object.entries(DATA)){
for(let i=0;i<d.items.length;i++){state.route=k;state.pos[k]=i;screen="lesson";lesson04Stage=0;render(false);if(app.querySelector(".word .han")?.textContent!==d.items[i][0])throw Error("card mismatch");for(const x of app.querySelectorAll('[data-mp3-action="preview"]'))available.add(x.dataset.id);cards++;}
for(let j=0;j<TOPICS[k].length;j++){state.route=k;screen="unit";unitIndex=j;unitFeedback=true;render(false);for(const x of app.querySelectorAll('[data-mp3-action="preview"]'))available.add(x.dataset.id);lessons++;}
}
for(const l of MIMI_OFFICE03_DATA.lessons)for(const list of [l.core,l.dialogue]){const c=MIMI_BUILTIN_AUDIO.officeCoverage(list);suppOccurrences+=c.total;suppAvailable+=c.available;}
if(JSON.stringify(localStorage)!==before)throw Error("Rendering modified progress");
return {cards,lessons,preview:available.size,suppOccurrences,suppAvailable,suppTargets:MIMI_FR08B8_OFFICE.length};
});assert.equal(result.cards,424);assert.equal(result.lessons,140);assert.equal(result.preview,232);assert.equal(result.suppTargets,245);assert.equal(result.suppOccurrences,324);assert.equal(result.suppAvailable,2);
await p.evaluate(()=>{change("office03");MIMI_OFFICE03.openLesson("OC-L001");MIMI_OFFICE03.action("mode","listen");MIMI_OFFICE03.action("step",1);MIMI_OFFICE03.action("step",1);MIMI_OFFICE03.action("step",1);render(false);});
await p.getByText("MP3 trực tiếp: 1/4 câu trong phần này.",{exact:true}).waitFor();
assert.equal(await p.locator("[data-fr08b7-target]").count(),0);
const button=p.locator('[data-mp3-action="preview"][data-id="office-004-word"]').first();await button.click();
await p.waitForFunction(()=>Array.from(document.querySelectorAll(".mp3-status")).some(n=>n.textContent==="Đã phát xong."||n.textContent.startsWith("Đang phát bản thu")),null,{timeout:15000});
await p.evaluate(()=>{MIMI_OFFICE03.action("mode","silent");render(false);});
assert.equal(await p.locator(".mp3-panel").count(),0);assert.deepEqual(external,[]);assert.deepEqual(errors,[]);
console.log("FR08B8_DIRECT_PASS",device,JSON.stringify(result),"real existing MP3, no Google/network auth, unchanged gates");
}finally{await b.close();}}})().catch(e=>{console.error(e);process.exitCode=1});