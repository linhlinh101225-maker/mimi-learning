const assert=require("node:assert/strict"),fs=require("node:fs"),{createHash}=require("node:crypto"),{chromium,webkit,devices}=require("playwright");
const bytes=fs.readFileSync("audio/preview/fr08a-native/h1-007-word.mp3"),hash=createHash("sha256").update(bytes).digest("hex");
(async()=>{for(const [engine,device] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]]){
 const b=await engine.launch();try{
 const p=await b.newPage({...devices[device]});let granted=false,picks=0;
 const t={targetId:"qa-word",text:"好",pinyin:"hǎo",name:"qa-reference.mp3",size:bytes.length,sha256:hash};
 const f={id:"mock_file_12345",name:t.name,size:String(bytes.length),sha256Checksum:hash,mimeType:"audio/mpeg",ownedByMe:true,shared:false,trashed:false,capabilities:{canDownload:true}};
 let metadataHits=0,mediaHits=0;
 await p.route(u=>u.origin==="https://www.googleapis.com"&&(u.pathname==="/drive/v3/files"||u.pathname.startsWith("/drive/v3/files/")),async route=>{
 const req=route.request(),url=new URL(req.url()),headers={"access-control-allow-origin":"*","access-control-allow-headers":"authorization","access-control-allow-methods":"GET, OPTIONS"};
 if(req.method()==="OPTIONS"){await route.fulfill({status:204,headers});return;}assert.equal(req.headers().authorization,"Bearer qa-fake-token");
 if(url.pathname.endsWith("/files"))await route.fulfill({status:200,headers,contentType:"application/json",body:JSON.stringify({files:granted?[f]:[]})});
 else if(url.searchParams.has("fields")){metadataHits++;await route.fulfill({status:200,headers,contentType:"application/json",body:JSON.stringify(f)});}
 else {assert.equal(url.searchParams.get("alt"),"media");mediaHits++;await route.fulfill({status:200,headers,contentType:"audio/mpeg",body:bytes});}
 });
 await p.exposeFunction("qaGrant",()=>{granted=true;picks++;});
 await p.goto("http://127.0.0.1:8765/qa/fr08b6-private-audio.html");
 await p.evaluate(async t=>{
 const {mountBatch}=await import("/qa/fr08b6-player.mjs");const host=document.createElement("div");host.id="fixture";document.body.replaceChildren(host);
 const picker={Feature:{MULTISELECT_ENABLED:"multi"},ViewId:{DOCS:"docs"},DocsView:class{setMimeTypes(){return this;}},Action:{PICKED:"picked",CANCEL:"cancel"},Response:{DOCUMENTS:"docs"},PickerBuilder:class{addView(){return this;}enableFeature(){return this;}setOAuthToken(){return this;}setDeveloperKey(){return this;}setAppId(){return this;}setOrigin(){return this;}setCallback(f){this.cb=f;return this;}build(){const cb=this.cb;return {setVisible:async v=>{if(v){await window.qaGrant();cb({action:"picked",docs:[{}]});}}};}}};
 const qa=mountBatch({host,targets:[t],origin:"https://qa.example",picker:()=>picker,consent:(_c,transport,done)=>{transport.session({access_token:"qa-fake-token",scope:transport.scope,expires_in:120});done(null,"qa-fake-token",120);}});
 qa.setConfig({clientId:"123456789-test.apps.googleusercontent.com",developerKey:"qa_browser_key_not_real_123456789",appId:"123456789"});
 },t);
 const h=p.locator("#fixture"), status=h.getByRole("status");
 await h.getByRole("button",{name:"Kết nối Google",exact:true}).click();await status.filter({hasText:"0/1 MP3"}).waitFor();
 await h.getByRole("button",{name:"Cấp quyền cho các MP3"}).click();await status.filter({hasText:"1/1 MP3"}).waitFor();
 async function play(){try{await h.getByRole("button",{name:"Nghe kiểm thử"}).click();await p.waitForFunction(()=>{const a=document.querySelector("#fixture audio");return a.src.startsWith("blob:")&&a.readyState>=2;},null,{timeout:15000});await p.waitForFunction(()=>{const a=document.querySelector("#fixture audio");return a.currentTime>0||a.ended;},null,{timeout:10000});}catch(e){console.error("FR08B6_BROWSER_DIAGNOSTIC",device,await status.textContent(),{metadataHits,mediaHits});throw e;}}
 await play();await h.getByRole("button",{name:"Ngắt kết nối"}).click();assert.equal(await h.locator("audio").getAttribute("src"),null);
 await h.getByRole("button",{name:"Kết nối Google",exact:true}).click();await status.filter({hasText:"1/1 MP3"}).waitFor();await play();assert.equal(picks,1);assert.equal(metadataHits,2);assert.equal(mediaHits,2);
 console.log("FR08B6_BROWSER_PASS",device,"public reference MP3; simulated Drive/Pickers; reconnect without repeated selection");
 }finally{await b.close();}
}})().catch(e=>{console.error(e);process.exitCode=1});