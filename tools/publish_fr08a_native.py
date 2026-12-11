"""Publish exactly the previously verified native recording to QA, not Gate B."""
import hashlib,json,pathlib,re,shutil,sys
root=pathlib.Path(sys.argv[1])
r=json.loads((root/"manifest.json").read_text())["records"][0]
id="h1-007-word"
expected="998a8ff7a36d0aa341858a919a7cbf90b38f0152a889df04c4ed0047a6bdd3bb"
assert r["id"]==id and r["text"]=="好" and r["pinyin"]=="hǎo"
assert r["sourceSha256"]=="d490fdc48559f2f374622cf1caecfccae38d5968ace53391db5866d589a4fcc3"
assert r["sourceSha1"]=="ba2ae7e4ab2df9b653c95f3ac5442aa3688a1a5b"
assert r["sha256"]==expected and hashlib.sha256((root/r["file"]).read_bytes()).hexdigest()==expected
assert r["license"]=="CC-BY-2.0-FR" and r["sourceTitle"]=="File:Zh-hǎo.ogg" and r["artist"]=="Wei Gao, Vion Nicolas" and r["credit"]=="The Shtooka Project"
assert r["commercialApproved"] is False and r["independentReview"] is False
path=pathlib.Path("audio/preview/registry-02g4c.js")
reg=json.loads(re.search(r"Object\.freeze\(([\s\S]*)\);\s*$",path.read_text()).group(1))
assert id not in reg["entries"] and len(reg["entries"])==231
old=json.loads(json.dumps(reg["entries"]))
out=pathlib.Path("audio/preview/fr08a-native");out.mkdir(exist_ok=False)
dest=out/(id+".mp3");shutil.copyfile(root/r["file"],dest)
entry={**r,"id":"FR08A-"+id,"path":dest.as_posix(),"automaticPassed":True,"learningPreview":True,"toneCertified":False,"readingScreen":"explicit_source_reading_dual_asr","evidenceRun":48831540232,"evidenceJob":150146970559}
entry.pop("file")
reg["entries"][id]=[entry]
assert {k:v for k,v in reg["entries"].items() if k!=id}==old
path.write_text("/* Learning preview only; commercial Gate B unchanged. */\nconst MIMI_AUDIO_PREVIEW=Object.freeze("+json.dumps(reg,ensure_ascii=False,indent=2)+");\n",encoding="utf-8")
(out/"NOTICE.md").write_text("# FR-08A native learning preview\n\n"+r["sourceTitle"]+" — "+r["artist"]+"; "+r["credit"]+"\n\nSource: "+r["sourcePage"]+"\n\nLicense: "+r["license"]+" "+r["licenseUrl"]+"\n\nModification: "+r["modification"]+".\n\nSource explicitly identifies the target reading. Technical and dual ASR screen passed in run 48831540232, job 150146970559; no independent tone certification or commercial approval.\n",encoding="utf-8")
(out/"evidence.json").write_text(json.dumps({"stage":"learning-preview","entry":entry,"qc":{"sourceRun":48831540232,"sourceJob":150146970559,"technicalPassed":True,"exactVotes":2,"asr":{"paraformer":"好","sensevoice":"好"},"screenPassed":True,"toneCertified":False,"commercialApproved":False,"sha256":expected}},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
player=pathlib.Path("web-update03-mp3.js");js=player.read_text()
def replace_once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
old_rule="return aishell||shtooka||phrase||native||rc3?r:null;"
rule='''const fr08a=id==="h1-007-word"&&t.kind==="word"&&t.text==="好"&&t.pinyin==="hǎo"&&r.id==="FR08A-h1-007-word"&&r.source==="Shtooka Project / Wikimedia Commons"&&r.license==="CC-BY-2.0-FR"&&r.licenseUrl==="https://creativecommons.org/licenses/by/2.0/fr/deed.en"&&r.artist==="Wei Gao, Vion Nicolas"&&r.credit==="The Shtooka Project"&&r.sourceTitle==="File:Zh-hǎo.ogg"&&r.sourcePage==="https://commons.wikimedia.org/wiki/File:Zh-h%C7%8Eo.ogg"&&r.sourceSha256==="d490fdc48559f2f374622cf1caecfccae38d5968ace53391db5866d589a4fcc3"&&r.sha256==="998a8ff7a36d0aa341858a919a7cbf90b38f0152a889df04c4ed0047a6bdd3bb"&&r.path==="audio/preview/fr08a-native/h1-007-word.mp3"&&r.readingScreen==="explicit_source_reading_dual_asr"&&r.toneCertified===false;
  return aishell||shtooka||phrase||native||rc3||fr08a?r:null;'''
js=replace_once(js,old_rule,rule)
js=replace_once(js,'r.source==="AISHELL-3"?"AISHELL-3 (Apache 2.0)"','r.source==="Shtooka Project / Wikimedia Commons"?"Wei Gao, Vion Nicolas / Shtooka (CC BY 2.0 FR)":r.source==="AISHELL-3"?"AISHELL-3 (Apache 2.0)"')
js=replace_once(js,'Ghi nguồn Commons RC3</a>.','Ghi nguồn Commons RC3</a> · <a href="audio/preview/fr08a-native/NOTICE.md">Ghi nguồn FR-08A</a>.')
player.write_text(js,encoding="utf-8")
index=pathlib.Path("index.html");s=index.read_text()
s=replace_once(s,"audio/preview/registry-02g4c.js?v=rc3-batch1","audio/preview/registry-02g4c.js?v=fr08a-native1")
s=replace_once(s,"web-update03-mp3.js?v=update03a","web-update03-mp3.js?v=fr08a-native1")
index.write_text(s,encoding="utf-8")
print("FR08A_NATIVE_PREVIEW_ADDED",id,expected,"registered",len(reg["entries"]),flush=True)
