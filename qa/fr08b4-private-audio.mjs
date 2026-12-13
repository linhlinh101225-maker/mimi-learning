// QA-only transport. No private IDs, keys, tokens, or production registration.
const SCOPE="https://www.googleapis.com/auth/drive.file";
const ROOT="https://www.googleapis.com/drive/v3/files/";
const MAX_BYTES=2*1024*1024;
const fail=message=>new Error(message);
export function createPrivateAudio({fetcher=globalThis.fetch.bind(globalThis),subtle=globalThis.crypto.subtle,createURL=blob=>URL.createObjectURL(blob),revokeURL=url=>URL.revokeObjectURL(url),now=()=>Date.now()}={}){
  let token=null, expires=0, generation=0, pending=null, objectURL=null;
  const selected=new Map();
  function clearMedia(){generation++;pending?.abort();pending=null;if(objectURL){revokeURL(objectURL);objectURL=null;}}
  function logout(){clearMedia();token=null;expires=0;selected.clear();}
  function session(response){
    logout();
    if(!response||response.error||typeof response.access_token!=="string"||!response.access_token||!String(response.scope||"").split(/\s+/).includes(SCOPE)||String(response.scope).split(/\s+/).some(s=>s.startsWith("https://www.googleapis.com/auth/drive")&&s!==SCOPE))throw fail("OAuth scope unavailable");
    const seconds=Number(response.expires_in);
    if(!Number.isFinite(seconds)||seconds<=30||seconds>86400)throw fail("Invalid token lifetime");
    token=response.access_token;expires=now()+(seconds-30)*1000;
  }
  function requireSession(){if(!token||now()>=expires){logout();throw fail("Sign-in required");}return token;}
  // Invoke only with owner-selected Picker results and a privately supplied trusted hash manifest.
  // Never derive expected hashes from the downloaded bytes.
  function select({targetId,fileId,sha256,size}){
    requireSession();
    if(!/^[a-z0-9-]{1,80}$/.test(targetId)||!/^[A-Za-z0-9_-]{10,200}$/.test(fileId)||!/^[a-f0-9]{64}$/.test(sha256)||!Number.isInteger(size)||size<1||size>MAX_BYTES)throw fail("Invalid private QA binding");
    selected.set(targetId,Object.freeze({fileId,sha256,size}));
  }
  async function load(targetId){
    clearMedia();
    const access=requireSession(), binding=selected.get(targetId);
    if(!binding)throw fail("Choose an authorized audio file first");
    const current=generation, controller=new AbortController();pending=controller;
    const still=()=>{if(current!==generation||controller.signal.aborted||now()>=expires||!token)throw fail("Session or request ended");};
    const base=ROOT+encodeURIComponent(binding.fileId);
    const opts={method:"GET",headers:{Authorization:"Bearer "+access},credentials:"omit",cache:"no-store",redirect:"error",referrerPolicy:"no-referrer",signal:controller.signal};
    const request=async url=>{
      const r=await fetcher(url,opts);still();
      if(r.status===401){logout();throw fail("Sign-in required");}
      if(!r.ok)throw fail("Drive access unavailable");
      return r;
    };
    try{
      const meta=await (await request(base+"?fields=id,mimeType,size,ownedByMe,shared,trashed,capabilities(canDownload)")).json();still();
      if(meta.id!==binding.fileId||meta.mimeType!=="audio/mpeg"||Number(meta.size)!==binding.size||meta.ownedByMe!==true||meta.shared!==false||meta.trashed!==false||meta.capabilities?.canDownload!==true)throw fail("Private audio metadata rejected");
      const response=await request(base+"?alt=media");
      const type=(response.headers.get("content-type")||"").split(";")[0].trim().toLowerCase();
      if(!["audio/mpeg","application/octet-stream"].includes(type))throw fail("Unexpected audio content");
      const declared=response.headers.get("content-length");
      if(declared!==null&&Number(declared)!==binding.size)throw fail("Audio size mismatch");
      if(!response.body?.getReader)throw fail("Streaming body unavailable");
      const reader=response.body.getReader();const chunks=[];let count=0;
      try{for(;;){const {done,value}=await reader.read();still();if(done)break;count+=value.byteLength;if(count>binding.size||count>MAX_BYTES)throw fail("Audio size limit exceeded");chunks.push(value);}}
      finally{try{await reader.cancel();}catch{}}
      if(count!==binding.size)throw fail("Audio size mismatch");
      const bytes=new Uint8Array(count);let offset=0;for(const c of chunks){bytes.set(c,offset);offset+=c.byteLength;}
      const digest=Array.from(new Uint8Array(await subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");still();
      if(digest!==binding.sha256)throw fail("Audio checksum mismatch");
      objectURL=createURL(new Blob([bytes],{type:"audio/mpeg"}));return objectURL;
    }finally{if(pending===controller)pending=null;}
  }
  return Object.freeze({session,select,load,clearMedia,logout,scope:SCOPE});
}
// Optional OAuth adapter; requires an owner's real Web OAuth client ID and GIS script.
// No credentials are stored or logged. Picker integration and consent must be verified separately.
export function requestFileConsent(clientId,transport,done,isCurrent=()=>true){
  if(!/^[0-9]+-[A-Za-z0-9_-]+\.apps\.googleusercontent\.com$/.test(clientId)||!globalThis.google?.accounts?.oauth2?.initTokenClient)throw fail("OAuth client not configured");
  const client=google.accounts.oauth2.initTokenClient({client_id:clientId,scope:SCOPE,include_granted_scopes:false,callback:r=>{if(!isCurrent())return;try{transport.session(r);done(null,r.access_token,r.expires_in);}catch(e){done(e);}},error_callback:()=>{if(isCurrent())done(fail("Google consent unavailable"));}});
  client.requestAccessToken({prompt:"consent"});
}
