// Owner-only pilot, not a learning or commercial release. Read only within drive.file.
export const PILOT=Object.freeze([
{targetId:"office-supp-007",text:"收到。",pinyin:"Shōudào.",name:"FR08B3-QA-office-supp-007-Da-nhan-duoc.mp3",size:7533,sha256:"787c7801f6d8876ea5790014b2a09d42eca56f4b35f47011d0913abcdcc2ae3f"},
{targetId:"office-supp-011",text:"今天下午三点开会。",pinyin:"Jīntiān xiàwǔ sān diǎn kāihuì.",name:"FR08B3-QA-office-supp-011-Hop-luc-3-gio-chieu.mp3",size:19341,sha256:"dff4fa06980627dd97c4eca4e637fee3d3de9c8b98abeb8cf98c60e1c2b53beb"},
{targetId:"office-supp-019",text:"好的，谢谢您。",pinyin:"Hǎo de, xièxie nín.",name:"FR08B3-QA-office-supp-019-Cam-on.mp3",size:16749,sha256:"1952c389ccb15ad673f8bbd3c3dc0d4ce35c14d466acfc0b22bfa59ae004646a"}
].map(Object.freeze));
export function matchFiles(targets,files){
 const matched=new Map();
 for(const t of targets){
   const candidates=files.filter(f=>f.name===t.name&&f.mimeType==="audio/mpeg"&&f.ownedByMe===true&&f.shared===false&&f.trashed===false&&f.capabilities?.canDownload===true&&Number(f.size)===t.size&&f.sha256Checksum===t.sha256&&/^[A-Za-z0-9_-]{10,200}$/.test(f.id||""));
   if(candidates.length===1)matched.set(t.targetId,{targetId:t.targetId,fileId:candidates[0].id,sha256:t.sha256,size:t.size});
 }
 return matched;
}
export async function discover({token,targets=PILOT,fetcher=globalThis.fetch.bind(globalThis),signal}){
 if(!token||!targets.length||targets.length>50||targets.some(t=>!/^[A-Za-z0-9-]+\.mp3$/.test(t.name)))throw Error("Invalid discovery request");
 const query="trashed = false and 'me' in owners and mimeType = 'audio/mpeg' and ("+targets.map(t=>"name = '"+t.name+"'").join(" or ")+")";
 const files=[];let pageToken;
 for(let i=0;i<10;i++){
  const params=new URLSearchParams({q:query,spaces:"drive",pageSize:"100",fields:"nextPageToken,incompleteSearch,files(id,name,size,mimeType,ownedByMe,shared,trashed,sha256Checksum,capabilities(canDownload))"});
  if(pageToken)params.set("pageToken",pageToken);
  const r=await fetcher("https://www.googleapis.com/drive/v3/files?"+params,{method:"GET",headers:{Authorization:"Bearer "+token},credentials:"omit",cache:"no-store",redirect:"error",referrerPolicy:"no-referrer",signal});
  if(!r.ok)throw Error("Discovery failed");
  const data=await r.json();if(data.incompleteSearch||!Array.isArray(data.files))throw Error("Incomplete discovery");
  files.push(...data.files);pageToken=data.nextPageToken;if(!pageToken)return matchFiles(targets,files);
 }
 throw Error("Too many discovery pages");
}
export function openBatchPicker({picker,token,config,onPicked,onCancel}){
 if(!token||!picker?.Feature?.MULTISELECT_ENABLED)throw Error("Picker not ready");
 const view=new picker.DocsView(picker.ViewId.DOCS).setMimeTypes("audio/mpeg");
 const instance=new picker.PickerBuilder().addView(view).enableFeature(picker.Feature.MULTISELECT_ENABLED)
 .setOAuthToken(token).setDeveloperKey(config.developerKey).setAppId(config.appId).setOrigin(config.origin)
 .setCallback(data=>{
  if(data.action===picker.Action.CANCEL){onCancel();return;}
  if(data.action!==picker.Action.PICKED)return;
  const docs=data[picker.Response.DOCUMENTS];
  if(!Array.isArray(docs)||!docs.length){onCancel();return;}
  onPicked(); // Re-discover only allowed, exact matches; never trust Picker filenames or IDs.
 }).build();
 instance.setVisible(true);return instance;
}
