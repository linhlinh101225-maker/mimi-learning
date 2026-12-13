const assert=require("node:assert/strict"),fs=require("node:fs"),{createHash}=require("node:crypto"),{chromium,webkit,devices}=require("playwright");
const bytes=fs.readFileSync("audio/preview/fr08a-native/h1-007-word.mp3"),hash=createHash("sha256").update(bytes).digest("hex");
(async()=>{for(const [engine,device] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]]){
 const b=await engine.launch();try{
 const p=await b.newPage({...devices[device]});let tamper=false;
 await p.route("https://www.googleapis.com/drive/v3/files/**",async route=>{
   const req=route.request(),headers={"access-control-allow-origin":"*","access-control-allow-headers":"authorization","access-control-allow-methods":"GET, OPTIONS"};
   if(req.method()==="OPTIONS"){await route.fulfill({status:204,headers});return;}
   assert.equal(req.method(),"GET");assert.equal(req.headers().authorization,"Bearer qa-fake-token");
   if(req.url().includes("fields="))await route.fulfill({status:200,headers,contentType:"application/json",body:JSON.stringify({id:"qa_test_file_12345",mimeType:"audio/mpeg",size:String(bytes.length),ownedByMe:true,shared:false,trashed:false,capabilities:{canDownload:true}})});
   else {const body=Buffer.from(bytes);if(tamper)body[0]^=255;await route.fulfill({status:200,headers,contentType:"audio/mpeg",body});}
 });
 await p.goto("http://127.0.0.1:8765/qa/fr08b5-private-audio.html");
 await p.evaluate(async ({hash,size})=>{
   const {mountInlineQA}=await import("/qa/fr08b5-inline-audio.mjs");
   const host=document.createElement("div");host.id="qa-fixture";document.body.replaceChildren(host);
   const picker={ViewId:{DOCS:"DOCS"},Action:{PICKED:"picked",CANCEL:"cancel"},Response:{DOCUMENTS:"docs"},Document:{ID:"id"},DocsView:class{setMimeTypes(t){if(t!=="audio/mpeg")throw Error("MIME");return this;}},
   PickerBuilder:class{addView(){return this;}setOAuthToken(t){if(t!=="qa-fake-token")throw Error("token");return this;}setDeveloperKey(){return this;}setAppId(){return this;}setOrigin(){return this;}setCallback(c){this.cb=c;return this;}build(){const cb=this.cb;return {setVisible:v=>{if(v)cb({action:"picked",docs:[{id:"qa_test_file_12345"}]});}};}}};
   const qa=mountInlineQA({host,targets:[{targetId:"h1-007-word",text:"好",pinyin:"hǎo",size,sha256:hash}],origin:"https://qa.example",getPicker:()=>picker,
   consent:(_client,t,done,isCurrent)=>{if(!isCurrent())throw Error("stale");t.session({access_token:"qa-fake-token",scope:t.scope,expires_in:120});done(null,"qa-fake-token",120);}});
   let refused=false;try{qa.setConfig({clientId:"bad",developerKey:"bad",appId:"0"});}catch{refused=true;}if(!refused)throw Error("invalid config accepted");
   qa.setConfig({clientId:"123456789-test.apps.googleusercontent.com",developerKey:"qa_browser_key_not_a_real_key_12345",appId:"123456789"});window.qa=qa;
 },{hash,size:bytes.length});
 const h=p.locator("#qa-fixture");
 await h.getByRole("button",{name:"Kết nối Google",exact:true}).click();
 await h.getByRole("button",{name:"Chọn MP3 từ Drive"}).click();
 await h.getByRole("button",{name:"Phát MP3",exact:true}).click();
 await p.waitForFunction(()=>{const a=document.querySelector("#qa-fixture audio");return !a.hidden&&a.src.startsWith("blob:")&&a.readyState>=2;},null,{timeout:15000});
 await p.waitForFunction(()=>{const a=document.querySelector("#qa-fixture audio");return a.currentTime>0||a.ended;},null,{timeout:10000});
 await h.getByRole("button",{name:"Ngắt kết nối"}).click();
 assert.equal(await h.locator("audio").getAttribute("src"),null);
 assert.equal(await h.getByRole("button",{name:"Phát MP3",exact:true}).isDisabled(),true);
 tamper=true;await h.getByRole("button",{name:"Kết nối Google",exact:true}).click();
 await h.getByRole("button",{name:"Chọn MP3 từ Drive"}).click();
 await h.getByRole("button",{name:"Phát MP3",exact:true}).click();
 await h.getByRole("status").filter({hasText:"Tệp không khớp"}).waitFor({timeout:10000});
 assert.equal(await h.locator("audio").getAttribute("src"),null);
 console.log("FR08B5_INLINE_PASS",device,"public reference MP3; simulated Picker, OAuth and Drive; checksum mismatch blocked");
 }finally{await b.close();}
}})().catch(e=>{console.error(e);process.exitCode=1});
