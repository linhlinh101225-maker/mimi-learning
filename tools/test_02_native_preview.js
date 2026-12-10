// Verify actual player eligibility and preservation of prior preview entries.
const fs=require("fs"),vm=require("vm"),cp=require("child_process"),assert=require("assert"),crypto=require("crypto");
const regPath="audio/preview/registry-02g4c.js",playerPath="web-update02g4-mp3.js";
const targets=JSON.parse(fs.readFileSync("audio/qa-02g1-all-targets.json","utf8")).targets;
const data={},units={};
for(const t of targets){
  data[t.route]??={items:[]};units[t.route]??=[];
  if(t.kind==="unit"){const i=Number(t.id.split("-").at(-1))-1;units[t.route][i]=[null,null,[t.text],0];continue;}
  const i=Number(t.id.split("-")[1])-1;
  const w=data[t.route].items[i]??=Array(6).fill(null);
  if(t.kind==="word"){w[0]=t.text;w[1]=t.pinyin;}else w[5]=t.text;
}
function load(reg,player){const ctx=vm.createContext({data,units});vm.runInContext(reg+"\n"+player+"\nMIMI_BUILTIN_AUDIO.init(data,units);",ctx);return {ctx,entries:vm.runInContext("MIMI_AUDIO_PREVIEW.entries",ctx),api:vm.runInContext("MIMI_BUILTIN_AUDIO",ctx)};}
const old=load(cp.execFileSync("git",["show","HEAD:"+regPath],{encoding:"utf8"}),cp.execFileSync("git",["show","HEAD:"+playerPath],{encoding:"utf8"}));
const now=load(fs.readFileSync(regPath,"utf8"),fs.readFileSync(playerPath,"utf8"));
let oldPlayable=0,added=0;
for(const [id,rs] of Object.entries(old.entries)){
 assert.equal(JSON.stringify(now.entries[id]),JSON.stringify(rs));
 for(const r of rs){assert.equal(!!now.api.preview(id,r.id),!!old.api.preview(id,r.id));}
 if(rs.some(r=>old.api.preview(id,r.id)))oldPlayable++;
}
for(const [id,rs] of Object.entries(now.entries)){
 if(old.entries[id])continue;
 assert.equal(rs.length,1);const r=rs[0];assert(now.api.preview(id,r.id));assert.equal(crypto.createHash("sha256").update(fs.readFileSync(r.path)).digest("hex"),r.sha256);
 r.commercialApproved=true;assert.equal(now.api.preview(id,r.id),null);r.commercialApproved=false;
 r.automaticPassed=false;assert.equal(now.api.preview(id,r.id),null);r.automaticPassed=true;
 const p=r.path;r.path="wrong.mp3";assert.equal(now.api.preview(id,r.id),null);r.path=p;
 added++;
}
assert.equal(Object.keys(now.entries).length,Object.keys(old.entries).length+added);
console.log("NATIVE_PLAYER_QA",JSON.stringify({oldRegistry:Object.keys(old.entries).length,oldPlayable,added,playable:oldPlayable+added}));
