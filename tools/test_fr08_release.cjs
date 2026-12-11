"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),{execFileSync}=require("node:child_process"),{chromium,webkit,devices}=require("playwright");
const BASE="9ace3a0faa1fe1d62773cb66b706fb8ef8ecc25d";
const previous=execFileSync("git",["show",BASE+":index.html"],{encoding:"utf8",maxBuffer:20*1024*1024}),current=fs.readFileSync("index.html","utf8");
const strip=x=>x.replace(/<title>.*?<\/title>/,"<title/>").replace(/<span class="flag">.*?<\/span>/,'<span class="flag"/>').replace(/^const notice=.*$/m,"const notice=;");
assert.equal(strip(current),strip(previous),"only version metadata and notice may change");
const allowed=new Set(["index.html","README.md","docs/fr08-personal-release.md","tools/test_fr08_release.cjs",".github/workflows/mimi-fr08-qa.yml"]);
const changed=execFileSync("git",["diff","--name-only",BASE,"HEAD"],{encoding:"utf8"}).trim().split("\n").filter(Boolean);assert(changed.every(x=>allowed.has(x)),changed.join(","));
assert.match(current,/noindex,nofollow/);assert.match(current,/V0\.12 · FR-08/);
const URL="http://127.0.0.1:8765/";
async function run(engine,device){
const b=await engine.launch({headless:true});try{
const p=await b.newPage({...devices[device]});const err=[],http=[];p.on("pageerror",e=>err.push(e.message));p.on("response",r=>{if(r.url().startsWith(URL)&&r.status()>=400)http.push(r.status())});await p.goto(URL);
assert.match(await p.title(),/V0\.12 FR-08/);assert.match(await p.locator("header .flag").innerText(),/V0\.12 · FR-08/);
await p.locator('[data-act="route"][data-val="h1"]').click();
await p.locator('summary').filter({hasText:"Phạm vi V0.12"}).click();
const text=await p.locator("details").filter({has:p.locator('summary').filter({hasText:"Phạm vi V0.12"})}).innerText();
for(const re of [/424 thẻ/,/140 bài tập/,/160 mẫu/,/164 lượt thoại/,/928 bản ghi/,/330 câu/,/100 chữ/,/105 hạng mục vẫn bảo lưu/,/220 tệp MP3/,/Gate B thương mại khóa/,/không phải khu vực đăng nhập riêng/])assert.match(text,re);
assert.equal(await p.evaluate(()=>Object.keys(MIMI_HSK_AUDIO_RELEASE.entries).length),0);
assert.deepEqual(err,[]);assert.deepEqual(http,[]);
console.log("FR08_QA",JSON.stringify({device,metadata:true,scopeNotice:true,applicationLogicByteIdentical:true,changed,commercialAudio:0,pageErrors:0,httpErrors:0,realDevice:false}));
}finally{await b.close()}}
(async()=>{for(const [e,d] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]])await run(e,d)})().catch(e=>{console.error(e);process.exitCode=1});
