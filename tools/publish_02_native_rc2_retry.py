"""Publish only rights-documented, exact native word recordings passing both ASRs.
Existing producer-authorized learning preview; no independent or commercial approval."""
import hashlib,json,pathlib,re,sys,urllib.parse,shutil
root=pathlib.Path(sys.argv[1])
def load(p):return json.loads(p.read_text(encoding="utf-8"))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
manifest=load(root/"manifest.json");qc=load(root/"pilot-qc.json")
require(manifest["stage"]=="candidate-only" and qc["stage"]=="diagnostic-only","wrong stage")
targets={t["id"]:t for t in load(pathlib.Path("audio/qa-02g1-all-targets.json"))["targets"]}
require(len(targets)==988,"inventory changed")
plan=load(pathlib.Path("audio/qa-02-native-rc2-retry-plan.json"))
require(plan["sourceRun"]==48557527560 and len(plan["files"])==9,"unexpected retry plan")
allowed_sources={(r["id"],r["title"]) for r in plan["files"]}
registry_path=pathlib.Path("audio/preview/registry-02g4c.js")
reg=json.loads(re.search(r"Object\.freeze\(([\s\S]*)\);\s*$",registry_path.read_text()).group(1))
entries=reg["entries"];before=len(entries)
rows={r["id"]:r for r in manifest["records"]}
require(len(rows)==len(manifest["records"])==len(qc["records"]),"incomplete QC")
licenses={"CC0-1.0":"/publicdomain/zero/1.0","CC-BY-4.0":"/licenses/by/4.0","CC-BY-SA-4.0":"/licenses/by-sa/4.0","CC-BY-3.0":"/licenses/by/3.0","CC-BY-SA-3.0":"/licenses/by-sa/3.0"}
out=pathlib.Path("audio/preview/lingua-libre")
selected=[]
for q in qc["records"]:
    if not (q["screenPassed"] is True and q["technicalPassed"] is True and q["exactVotes"]==2):continue
    id=q["id"];r=rows[id];t=targets[id]
    require(id not in entries and t["kind"]=="word" and re.fullmatch(r"(h1|h2|office)-[0-9]{3}-word",id),"invalid target")
    require((id,r["sourceTitle"]) in allowed_sources,"unplanned source")
    require(r["text"]==q["text"]==t["text"] and r["pinyin"]==q["pinyin"]==t["pinyin"],"target mismatch")
    require(r["dictionaryScreen"]=="exact expected pinyin; not acoustic tone review","missing lexical screen")
    require(r["independentReview"] is False and r["commercialApproved"] is False,"invalid approval")
    u=urllib.parse.urlparse(r["licenseUrl"]);prefix=licenses[r["license"]]
    require(u.scheme in ("http","https") and u.hostname=="creativecommons.org" and (u.path.rstrip("/")==prefix or u.path.startswith(prefix+"/deed") or u.path.startswith(prefix+"/legalcode")),"license mismatch")
    require(r["artist"].strip() and r["sourcePage"].startswith("https://commons.wikimedia.org/wiki/File:") and r["sourceUrl"].startswith("https://upload.wikimedia.org/"),"missing attribution")
    require(re.fullmatch(r"[a-f0-9]{64}",r["sourceSha256"]) and re.fullmatch(r"[a-f0-9]{40}",r["sourceSha1"]),"missing source hashes")
    f=root/r["file"];require(f.name==id+".mp3" and sha(f)==r["sha256"]==q["sha256"],"MP3 hash mismatch")
    out.mkdir(exist_ok=True);dest=out/(id+".mp3");require(not dest.exists(),"existing file")
    shutil.copyfile(f,dest)
    entry={"id":"LL-"+id,"text":t["text"],"pinyin":t["pinyin"],"path":dest.as_posix(),"sha256":r["sha256"],"source":"Lingua Libre / Wikimedia Commons","sourceTitle":r["sourceTitle"],"sourcePage":r["sourcePage"],"sourceUrl":r["sourceUrl"],"sourceSha256":r["sourceSha256"],"sourceSha1":r["sourceSha1"],"license":r["license"],"licenseUrl":r["licenseUrl"],"artist":r["artist"],"credit":r["credit"],"speakerLabel":r["speakerLabel"],"modification":r["modification"],"readingScreen":"exact_pinyin_dual_asr","automaticPassed":True,"learningPreview":True,"independentReview":False,"commercialApproved":False,"toneCertified":False}
    entries[id]=[entry];selected.append({"entry":entry,"qc":q})
if not selected:
    print("NATIVE_PREVIEW_ADDED 0",flush=True);sys.exit(0)
require(len(entries)==before+len(selected),"coverage mismatch")
registry_path.write_text("/* Learning preview only; commercial Gate B unchanged. */\nconst MIMI_AUDIO_PREVIEW=Object.freeze("+json.dumps(reg,ensure_ascii=False,indent=2)+");\n",encoding="utf-8")
require(not (out/"evidence-rc2-retry.json").exists(),"retry evidence already exists")
(out/"evidence-rc2-retry.json").write_text(json.dumps({"stage":"learning-preview-only","sourceDiscoveryRun":plan["sourceRun"],"before":before,"after":len(entries),"selected":selected},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
notice=["","## RC2 alternate recording additions",""]
for x in selected:
    e=x["entry"];notice.extend([e["id"]+" — "+e["text"],"Creator: "+e["artist"],"Credit: "+e["credit"],"Source: "+e["sourcePage"],"License: "+e["license"]+" "+e["licenseUrl"],"Modification: "+e["modification"],""])
with (out/"NOTICE.md").open("a",encoding="utf-8") as f:f.write("\n"+"\n".join(notice))
readme=pathlib.Path("audio/preview/README.md")
with readme.open("a",encoding="utf-8") as f:f.write("\n## 02 RC2 alternate native recordings\n\nAdded "+str(len(selected))+" exact native word recordings, technical and dual ASR pass, dictionary Pinyin match, individual source license and attribution retained in lingua-libre/NOTICE.md and evidence-rc2-retry.json. No independent acoustic tone or commercial approval. Coverage "+str(len(entries))+"/988. Gate B unchanged.\n")
index=pathlib.Path("index.html");html=index.read_text(encoding="utf-8")
old="audio/preview/registry-02g4c.js?v=rc2-native"
require(html.count(old)==1,"index changed")
index.write_text(html.replace(old,"audio/preview/registry-02g4c.js?v=rc2-native-retry"),encoding="utf-8")
print("NATIVE_PREVIEW_ADDED",len(selected),"TOTAL",len(entries),flush=True)
