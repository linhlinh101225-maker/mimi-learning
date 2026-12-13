const assert=require("node:assert/strict"),fs=require("node:fs"),{createHash}=require("node:crypto"),{chromium,webkit,devices}=require("playwright");
const bytes=fs.readFileSync("audio/preview/fr08a-native/h1-007-word.mp3"),hash=createHash("sha256").update(bytes).digest("hex");
(async()=>{for(const [engine,device] of [[chromium,"Pixel 5"],[webkit,"iPhone 12"]]){
 const b=await engine.launch();try{
 const p=await b.newPage({...devices[device]});
 await p.route("https://www.googleapis.com/drive/v3/files/**",async route=>{
  const req=route.request(),u=req.url();assert.equal(req.headers().authorization,"Bearer qa-fake-token");
  const headers={"access-control-allow-origin":"*","access-control-allow-headers":"authorization","access-control-allow-methods":"GET, OPTIONS"};
  if(req.method()==="OPTIONS"){await route.fulfill({status:204,headers});return;}
  assert.equal(req.method(),"GET");
  if(u.includes("fields="))await route.fulfill({status:200,headers,contentType:"application/json",body:JSON.stringify({id:"qa_test_file_12345",mimeType:"audio/mpeg",size:String(bytes.length),ownedByMe:true,shared:false,trashed:false,capabilities:{canDownload:true}})});
  else await route.fulfill({status:200,headers,contentType:"audio/mpeg",body:bytes});
 });
 await p.goto("http://127.0.0.1:8765/qa/fr08b4-private-audio.mjs");
 await p.goto("http://127.0.0.1:8765/");
 await p.evaluate(async ({hash,size})=>{
  const {createPrivateAudio}=await import("/qa/fr08b4-private-audio.mjs");
  const x=createPrivateAudio();
  x.session({access_token:"qa-fake-token",scope:x.scope,expires_in:120});
  x.select({targetId:"h1-007-word",fileId:"qa_test_file_12345",sha256:hash,size});
  const a=document.createElement("audio"),button=document.createElement("button"),status=document.createElement("output");
  a.id="fr08b4-test-audio";button.id="fr08b4-test-play";button.textContent="QA play";status.id="fr08b4-test-status";
  button.onclick=async()=>{try{a.src=await x.load("h1-007-word");await a.play();status.textContent="playing";}catch(e){status.textContent="error: "+e.message;}};
  a.onended=()=>{status.textContent="ended";x.clearMedia();};
  const panel=document.createElement("section");panel.setAttribute("aria-label","QA audio playback");panel.style.cssText="position:fixed;top:12px;left:12px;right:12px;z-index:2147483647;background:white;color:black;padding:16px;display:grid;gap:8px";panel.append(a,button,status);document.body.append(panel);
 },{hash,size:bytes.length});
 await p.locator("#fr08b4-test-play").click();
 await p.waitForFunction(()=>["playing","ended"].includes(document.querySelector("#fr08b4-test-status")?.textContent),{},{timeout:15000});
 console.log("FR08B4_BROWSER_PASS",device,"actual public MP3, simulated Drive/OAuth, not real private access");
 }finally{await b.close();}
}})().catch(e=>{console.error(e);process.exitCode=1});
