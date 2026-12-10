"""Publish only rights-documented, complete source recordings passing both ASRs.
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
def text_norm(s):return s.strip().rstrip("。！？!?")
registry_path=pathlib.Path("audio/preview/registry-02g4c.js")
reg=json.loads(re.search(r"Object\.freeze\(([\s\S]*)\);\s*$",registry_path.read_text()).group(1))
entries=reg["entries"];before=len(entries)
rows={r["id"]:r for r in manifest["records"]}
require(len(rows)==len(manifest["records"])==len(qc["records"]),"incomplete QC")
licenses={"CC-BY-2.0-FR":"/licenses/by/2.0/fr","CC-BY-SA-3.0-US":"/licenses/by-sa/3.0/us"}
plan=load(pathlib.Path("audio/qa-02-rc3-batch2b-plan.json"))
require(plan["sourceRun"]==48574493981 and len(plan["files"])==11,"plan")
allowed_sources={(x["id"],x["title"],{"CC BY 2.0 fr":"CC-BY-2.0-FR","CC BY-SA 3.0 us":"CC-BY-SA-3.0-US"}[x["licenseLabel"]]) for x in plan["files"]}
out=pathlib.Path("audio/preview/commons-rc3")
selected=[]
for q in qc["records"]:
    if not (q["screenPassed"] is True and q["technicalPassed"] is True and q["exactVotes"]==2):continue
    id=q["id"];r=rows[id];t=targets[id]
    require(id not in entries and re.fullmatch(r"(?:(h1|h2|office)-[0-9]{3}-(word|example)|unit-(h1|h2|office)-[0-9]{3})",id),"invalid target")
    require(r["sourceText"]==text_norm(t["text"]),"source text mismatch")
    require(t["kind"]=="word" and r["sourceType"]=="commons-pinyin" and (id,r["sourceTitle"],r["license"]) in allowed_sources,"unplanned source")
    if r["sourceType"]=="lingua-libre":
        m=re.fullmatch(r"File:LL-Q9192 \(cmn\)-(.+)-([^-]+)\.wav",r["sourceTitle"])
        require(m and text_norm(m[2])==r["sourceText"],"source title mismatch")
    else:
        require(r["sourceType"]=="commons-pinyin" and t["kind"]=="word" and re.fullmatch(r"File:Zh[- ].+\.(ogg|oga|wav|mp3|flac|opus)",r["sourceTitle"],re.I),"invalid source type")
        require(re.search(r"\bMandarin\b|普通话|國語|国語",r["sourceDescription"],re.I) and re.search(r"(?<![\u3400-\u9fff])"+re.escape(r["sourceText"])+r"(?![\u3400-\u9fff])",r["sourceDescription"]),"source transcript evidence missing")
        require(re.search(r"\bown work\b|\bself.recorded\b|自己录制|自行錄製",r["credit"]+" "+r["sourceDescription"],re.I),"source origin missing")
    require(r["text"]==q["text"]==t["text"] and r["pinyin"]==q["pinyin"]==t["pinyin"],"target mismatch")
    require(r["dictionaryScreen"]==("exact expected pinyin; not acoustic tone review" if t["kind"]=="word" else "complete source transcript; not acoustic tone review"),"missing lexical screen")
    require(r["independentReview"] is False and r["commercialApproved"] is False,"invalid approval")
    u=urllib.parse.urlparse(r["licenseUrl"]);prefix=licenses[r["license"]]
    require(u.scheme in ("http","https") and u.hostname=="creativecommons.org" and (u.path.rstrip("/")==prefix or u.path.startswith(prefix+"/deed") or u.path.startswith(prefix+"/legalcode")),"license mismatch")
    require(r["artist"].strip() and r["sourcePage"].startswith("https://commons.wikimedia.org/wiki/File:") and r["sourceUrl"].startswith("https://upload.wikimedia.org/"),"missing attribution")
    require(re.fullmatch(r"[a-f0-9]{64}",r["sourceSha256"]) and re.fullmatch(r"[a-f0-9]{40}",r["sourceSha1"]),"missing source hashes")
    f=root/r["file"];require(f.name==id+".mp3" and sha(f)==r["sha256"]==q["sha256"],"MP3 hash mismatch")
    out.mkdir(exist_ok=True);dest=out/(id+".mp3");require(not dest.exists(),"existing file")
    shutil.copyfile(f,dest)
    entry={"id":"WC3-"+id,"text":t["text"],"pinyin":t["pinyin"],"path":dest.as_posix(),"sha256":r["sha256"],"source":"Wikimedia Commons RC3","sourceType":r["sourceType"],"sourceText":r["sourceText"],"sourceDescription":r["sourceDescription"],"sourceTitle":r["sourceTitle"],"sourcePage":r["sourcePage"],"sourceUrl":r["sourceUrl"],"sourceSha256":r["sourceSha256"],"sourceSha1":r["sourceSha1"],"license":r["license"],"licenseUrl":r["licenseUrl"],"artist":r["artist"],"credit":r["credit"],"speakerLabel":r["speakerLabel"],"modification":r["modification"],"readingScreen":"exact_pinyin_dual_asr" if t["kind"]=="word" else "whole_phrase_dual_asr","automaticPassed":True,"learningPreview":True,"independentReview":False,"commercialApproved":False,"toneCertified":False}
    entries[id]=[entry];selected.append({"entry":entry,"qc":q})
if not selected:
    print("NATIVE_PREVIEW_ADDED 0",flush=True);sys.exit(0)
require(len(entries)==before+len(selected),"coverage mismatch")
registry_path.write_text("/* Learning preview only; commercial Gate B unchanged. */\nconst MIMI_AUDIO_PREVIEW=Object.freeze("+json.dumps(reg,ensure_ascii=False,indent=2)+");\n",encoding="utf-8")
require(not (out/"evidence-rc3-batch2b.json").exists(),"batch evidence already exists")
(out/"evidence-rc3-batch2b.json").write_text(json.dumps({"stage":"learning-preview-only","sourceDiscoveryRun":48574493981,"before":before,"after":len(entries),"selected":selected},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
notice=["","## RC3 Batch 02B — ported CC license additions","","CC BY 2.0 FR and CC BY-SA 3.0 US retained per file. No independent or commercial approval.",""]
for x in selected:
    e=x["entry"];notice.extend([e["id"]+" — "+e["text"],"Creator: "+e["artist"],"Credit: "+e["credit"],"Source: "+e["sourcePage"],"License: "+e["license"]+" "+e["licenseUrl"],"Modification: "+e["modification"],""])
with (out/"NOTICE.md").open("a",encoding="utf-8") as f:f.write("\n"+"\n".join(notice))
readme=pathlib.Path("audio/preview/README.md")
with readme.open("a",encoding="utf-8") as f:f.write("\n## 02 RC3 Commons batch 2B\n\nAdded "+str(len(selected))+" exact native word recordings, technical and dual ASR pass, dictionary Pinyin match, individual source license and attribution retained in commons-rc3/NOTICE.md and evidence-rc3-batch2b.json. No independent acoustic tone or commercial approval. Coverage "+str(len(entries))+"/988. Gate B unchanged.\n")
player=pathlib.Path("web-update02g4-mp3.js");js=player.read_text(encoding="utf-8")
old='const rc3=r.source==="Wikimedia Commons RC3"&&nativeLicenses.includes(r.license)&&'
new='''const rc3License=nativeLicenses.includes(r.license)||(r.sourceType==="commons-pinyin"&&t.kind==="word"&&((r.license==="CC-BY-2.0-FR"&&/^https?:\\/\\/creativecommons\\.org\\/licenses\\/by\\/2\\.0\\/fr(?:\\/?|\\/deed[^/]*\\/?|\\/legalcode\\/?)$/.test(r.licenseUrl||""))||(r.license==="CC-BY-SA-3.0-US"&&/^https?:\\/\\/creativecommons\\.org\\/licenses\\/by-sa\\/3\\.0\\/us(?:\\/?|\\/deed[^/]*\\/?|\\/legalcode\\/?)$/.test(r.licenseUrl||""))));
  const rc3=r.source==="Wikimedia Commons RC3"&&rc3License&&'''
require(js.count(old)==1,"player changed");js=js.replace(old,new)
player.write_text(js,encoding="utf-8")
index=pathlib.Path("index.html");html=index.read_text(encoding="utf-8")
old="audio/preview/registry-02g4c.js?v=rc3-batch1"
require(html.count(old)==1,"index changed")
index.write_text(html.replace(old,"audio/preview/registry-02g4c.js?v=rc3-batch2b").replace("web-update02g4-mp3.js?v=rc3-batch1","web-update02g4-mp3.js?v=rc3-batch2b"),encoding="utf-8")
print("NATIVE_PREVIEW_ADDED",len(selected),"TOTAL",len(entries),flush=True)
