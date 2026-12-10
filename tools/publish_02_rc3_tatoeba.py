"""Tatoeba complete sentence preview only. Never changes commercial release."""
import hashlib,json,pathlib,re,sys,shutil
root=pathlib.Path(sys.argv[1])
def load(p):return json.loads(p.read_text(encoding="utf-8"))
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
m=load(root/"manifest.json");qc=load(root/"pilot-qc.json")
require(m["stage"]=="candidate-only" and qc["stage"]=="diagnostic-only","stage")
targets={t["id"]:t for t in load(pathlib.Path("audio/qa-02g1-all-targets.json"))["targets"]}
require(len(targets)==988,"inventory changed")
p=pathlib.Path("audio/preview/registry-02g4c.js")
reg=json.loads(re.search(r"Object\.freeze\(([\s\S]*)\);\s*$",p.read_text()).group(1));entries=reg["entries"];before=len(entries)
rows={r["id"]:r for r in m["records"]}
require(len(rows)==len(m["records"])==len(qc["records"]),"QC completeness")
licenses={"CC-BY-4.0":"licenses/by/4.0","CC-BY-SA-4.0":"licenses/by-sa/4.0","CC-BY-3.0":"licenses/by/3.0","CC-BY-SA-3.0":"licenses/by-sa/3.0","CC-BY-2.0-FR":"licenses/by/2.0/fr","CC0-1.0":"publicdomain/zero/1.0"}
out=pathlib.Path("audio/preview/tatoeba-rc3");selected=[]
for q in qc["records"]:
    if not (q["screenPassed"] is True and q["technicalPassed"] is True and q["exactVotes"]==2):continue
    id=q["id"];r=rows[id];t=targets[id]
    require(id not in entries and t["kind"] in ("example","unit"),"target")
    require(r["text"]==q["text"]==t["text"] and r["pinyin"]==q["pinyin"]==t["pinyin"] and r["sourceText"]==t["text"].strip(),"exact text")
    require(r["nativeLevelSelfReported"] is True and r["independentReview"] is False and r["commercialApproved"] is False,"review flags")
    require(r["licenseUrl"]=="https://creativecommons.org/"+licenses[r["license"]]+"/","license")
    require(r["sentenceId"].isdigit() and r["audioId"].isdigit() and r["sourcePage"]=="https://tatoeba.org/en/sentences/show/"+r["sentenceId"] and r["sourceUrl"]=="https://tatoeba.org/audio/download/"+r["audioId"],"source")
    require(r["artist"].strip() and r["sentenceAuthor"].strip() and r["attributionUrl"].startswith(("https://","http://")),"attribution")
    require(re.fullmatch(r"[a-f0-9]{64}",r["sourceSha256"]) and re.fullmatch(r"[a-f0-9]{40}",r["sourceSha1"]),"source hashes")
    f=root/r["file"];require(f.name==id+".mp3" and sha(f)==r["sha256"]==q["sha256"],"MP3 hash")
    out.mkdir(exist_ok=True);dest=out/(id+".mp3");require(not dest.exists(),"existing file")
    shutil.copyfile(f,dest)
    entry={k:r[k] for k in ("text","pinyin","sha256","sourceText","sourcePage","sourceUrl","sourceSha256","sourceSha1","license","licenseUrl","artist","sentenceAuthor","attributionUrl","sentenceId","audioId","nativeLevelSelfReported","modification","independentReview","commercialApproved")}
    entry.update({"id":"TT3-"+id,"path":dest.as_posix(),"source":"Tatoeba RC3","readingScreen":"whole_phrase_dual_asr","automaticPassed":True,"learningPreview":True,"toneCertified":False})
    entries[id]=[entry];selected.append({"entry":entry,"qc":q})
if not selected:print("TATOEBA_PREVIEW_ADDED 0",flush=True);sys.exit(0)
require(len(entries)==before+len(selected),"coverage")
p.write_text("/* Learning preview only; commercial Gate B unchanged. */\nconst MIMI_AUDIO_PREVIEW=Object.freeze("+json.dumps(reg,ensure_ascii=False,indent=2)+");\n",encoding="utf-8")
(out/"evidence-rc3-batch2.json").write_text(json.dumps({"stage":"learning-preview-only","before":before,"after":len(entries),"exports":m["exports"],"selected":selected},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
notice=["# Tatoeba RC3 learning preview","","Source: https://tatoeba.org/en/downloads . Sentence text CC BY 2.0 FR (https://creativecommons.org/licenses/by/2.0/fr/); each audio retains its own license. MP3 conversion only. Speaker language level is self-reported, not independent certification. Source hashes computed at download; no upstream per-file digest supplied.",""]
for x in selected:
    e=x["entry"];notice.extend([e["id"]+" — "+e["text"],"Sentence author: "+e["sentenceAuthor"],"Audio creator: "+e["artist"],"Attribution: "+e["attributionUrl"],"Source: "+e["sourcePage"],"Audio: "+e["sourceUrl"],"License: "+e["license"]+" "+e["licenseUrl"],"Modification: "+e["modification"],""])
(out/"NOTICE.md").write_text("\n".join(notice),encoding="utf-8")
with pathlib.Path("audio/preview/README.md").open("a",encoding="utf-8") as f:f.write("\n## RC3 Batch 02 — Tatoeba\n\nAdded "+str(len(selected))+" exact complete utterances with dual ASR and technical pass. See tatoeba-rc3/NOTICE.md and evidence-rc3-batch2.json. No independent or commercial approval. Coverage "+str(len(entries))+"/988.\n")
player=pathlib.Path("web-update02g4-mp3.js");js=player.read_text(encoding="utf-8")
old="  return aishell||shtooka||phrase||native||rc3?r:null;"
new='''  const tt3=(t.kind==="example"||t.kind==="unit")&&r.source==="Tatoeba RC3"&&["CC-BY-4.0","CC-BY-SA-4.0","CC-BY-3.0","CC-BY-SA-3.0","CC-BY-2.0-FR","CC0-1.0"].includes(r.license)&&r.id==="TT3-"+id&&r.path==="audio/preview/tatoeba-rc3/"+id+".mp3"&&r.readingScreen==="whole_phrase_dual_asr"&&r.toneCertified===false&&r.nativeLevelSelfReported===true&&r.sourceText===t.text.trim()&&/^[a-f0-9]{64}$/.test(r.sourceSha256||"")&&/^[a-f0-9]{40}$/.test(r.sourceSha1||"")&&typeof r.artist==="string"&&r.artist.trim()&&typeof r.sentenceAuthor==="string"&&r.sentenceAuthor.trim()&&/^\\d+$/.test(r.sentenceId||"")&&/^\\d+$/.test(r.audioId||"")&&r.sourcePage==="https://tatoeba.org/en/sentences/show/"+r.sentenceId&&r.sourceUrl==="https://tatoeba.org/audio/download/"+r.audioId&&typeof r.licenseUrl==="string"&&r.licenseUrl.startsWith("https://creativecommons.org/");
  return aishell||shtooka||phrase||native||rc3||tt3?r:null;'''
require(js.count(old)==1,"player changed");js=js.replace(old,new)
old='r.source==="Wikimedia Commons RC3"?"Wikimedia Commons ("+r.license+")":'
require(js.count(old)==1,"label changed");js=js.replace(old,old+'r.source==="Tatoeba RC3"?"Tatoeba ("+r.license+")":')
old='Ghi nguồn Commons RC3</a>.</p>'
require(js.count(old)==1,"notice changed");js=js.replace(old,'Ghi nguồn Commons RC3</a> · <a href="audio/preview/tatoeba-rc3/NOTICE.md">Ghi nguồn Tatoeba</a>.</p>')
player.write_text(js,encoding="utf-8")
index=pathlib.Path("index.html");html=index.read_text(encoding="utf-8")
for old in ("audio/preview/registry-02g4c.js?v=rc3-batch1","web-update02g4-mp3.js?v=rc3-batch1"):
    require(html.count(old)==1,"index changed");html=html.replace(old,old.replace("rc3-batch1","rc3-batch2"))
index.write_text(html,encoding="utf-8")
print("TATOEBA_PREVIEW_ADDED",len(selected),"TOTAL",len(entries),flush=True)
