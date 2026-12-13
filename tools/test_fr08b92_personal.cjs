const assert=require("node:assert/strict"),{chromium,webkit,devices}=require("playwright");
(async()=>{for(const [engine,device] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]]){
 const b=await engine.launch();try{const p=await b.newPage({...devices[device]});const external=[],errors=[];
 p.on("request",r=>{if(!r.url().startsWith("http://127.0.0.1:8765/")&&!r.url().startsWith("data:")&&!r.url().startsWith("blob:"))external.push(r.url())});p.on("pageerror",e=>errors.push(e.message));
 // Synthetic API events test routing only. Never evidence of audible or correct pronunciation.
 await p.addInitScript(()=>{
  const f={voices:[{lang:"en-US",localService:true},{lang:"zh-CN",localService:false}],spoken:[],cancelled:0,last:null};window.fixture=f;
  Object.defineProperty(window,"SpeechSynthesisUtterance",{configurable:true,value:function(text){this.text=text;}});
  Object.defineProperty(window,"speechSynthesis",{configurable:true,value:{getVoices:()=>f.voices,speak:u=>{f.spoken.push({text:u.text,lang:u.lang,local:u.voice.localService,rate:u.rate});f.last=u;u.onstart?.()},cancel:()=>{f.cancelled++}}});
 });
 await p.goto("http://127.0.0.1:8765/");await p.locator("#app").waitFor();
 const counts=await p.evaluate(()=>{
 const before=JSON.stringify(localStorage),fallback=new Set(),existing=new Set();let cards=0,exercises=0;
 function scan(){for(const x of app.querySelectorAll('[data-mp3-action="device"]'))fallback.add(x.dataset.id);for(const x of app.querySelectorAll('[data-mp3-action="preview"]'))existing.add(x.dataset.id);}
 for(const [route,d] of Object.entries(DATA)){
   for(let i=0;i<d.items.length;i++){state.route=route;state.pos[route]=i;screen="lesson";lesson04Stage=0;render(false);scan();cards++;}
   for(let j=0;j<TOPICS[route].length;j++){state.route=route;screen="unit";unitIndex=j;unitFeedback=true;render(false);scan();exercises++;}
 }
 let supplemental=0,missingSupplement=0;
 for(const t of MIMI_FR08B8_OFFICE){const html=MIMI_BUILTIN_AUDIO.officePanel(t.text,t.pinyin);if(!html)throw Error("unmapped "+t.id);supplemental++;if(html.includes('data-mp3-action="device"'))missingSupplement++;}
 if(JSON.stringify(localStorage)!==before)throw Error("progress mutation");
 if(Object.keys(MIMI_FR08B8_DIRECT.entries).length||Object.keys(MIMI_HSK_AUDIO_RELEASE.entries).length)throw Error("release registry changed");
 return {cards,exercises,preview:existing.size,missingMain:fallback.size,supplemental,missingSupplement};
 });
 assert.deepEqual(counts,{cards:424,exercises:140,preview:232,missingMain:756,supplemental:245,missingSupplement:244});
 await p.evaluate(()=>{change("office03");MIMI_OFFICE03.openLesson("OC-L001");MIMI_OFFICE03.action("mode","listen");render(false);});
 const first=p.locator('[data-mp3-action="device"]').first();
 await first.click();assert.equal(await p.evaluate(()=>fixture.spoken.length),0);
 await p.getByText("Thiết bị chưa cung cấp giọng Quan thoại cục bộ phù hợp. Không tự đổi sang giọng khác hoặc dịch vụ trực tuyến.").first().waitFor();
 await p.evaluate(()=>{fixture.voices.push({lang:"zh-CN",localService:true,name:"synthetic-local-fixture"});});
 await first.click();
 const spoken=await p.evaluate(()=>fixture.spoken.at(-1));
 assert.equal(spoken.text,"您好。");assert.equal(spoken.lang,"zh-CN");assert.equal(spoken.local,true);
 await p.evaluate(()=>{fixture.last.onend?.()});
 await p.getByText("Đã đọc xong bằng giọng thiết bị.").first().waitFor();
 await first.click();const cancelled=await p.evaluate(()=>fixture.cancelled);
 await p.evaluate(()=>{MIMI_OFFICE03.action("mode","silent");render(false);});
 assert.equal(await p.locator(".mp3-panel").count(),0);assert.ok(await p.evaluate(()=>fixture.cancelled)>cancelled);
 assert.deepEqual(external,[]);assert.deepEqual(errors,[]);
 console.log("FR08B92_PERSONAL_ROUTING_PASS",device,JSON.stringify(counts),"synthetic local speech API only; no real audible/quality claim");
 }finally{await b.close();}
}})().catch(e=>{console.error(e);process.exitCode=1});