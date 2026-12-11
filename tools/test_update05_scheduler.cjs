"use strict";
const fs=require("fs"),vm=require("vm"),assert=require("node:assert/strict");
const store=new Map(),localStorage={getItem:k=>store.get(k)||null,setItem:(k,v)=>store.set(k,v)};
const c=vm.createContext({localStorage,Date});vm.runInContext(fs.readFileSync("web-update05-retention.js","utf8"),c);const m=vm.runInContext("MIMI_RETENTION05",c);
const d={h1:{items:[1,2,3]},h2:{items:[1,2]},office:{items:[1,2]}},legacy={pos:{h1:1,h2:0,office:0},done:{h1:false,h2:false,office:false},miss:{"h2:0":2}};
const old=JSON.stringify(legacy),t=1000000000,D=m.DAY;
m.load(d,legacy,t);assert.equal(m.stats("all",t).tracked,2);assert.equal(m.due("h2",t).length,1);
m.encounter("h1:1",t);assert.equal(m.get("h1:1").due,t+D);assert.equal(m.get("h1:1").correct,0);
let now=t;for(const [idx,days] of [1,3,7,14,30,30].entries()){m.recall("h1:0",true,now);assert.equal(m.get("h1:0").due,now+days*D);assert.equal(m.get("h1:0").level,Math.min(5,idx+1));now+=days*D}
m.lapse("h1:0",now);assert.equal(m.get("h1:0").level,0);assert.equal(m.get("h1:0").due,now);assert.equal(m.stats("h1",now).weak,1);
m.recall("h1:0",true,now);assert.equal(m.get("h1:0").due,now+D);m.load(d,legacy,now);assert.equal(m.get("h1:0").correct,7);assert.equal(m.get("h1:0").wrong,1);
assert.equal(JSON.stringify(legacy),old);m.encounter("invalid",t);assert.equal(m.get("invalid"),null);
console.log("UPDATE05_SCHEDULER",JSON.stringify({migration:true,intervals:[1,3,7,14,30],lapse:true,persistence:true,legacyUnchanged:true,scope:true}));
