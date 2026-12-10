"""Publish only the explicitly selected, rights-documented native learning-preview batch.
Reuses pinned, byte-verified source acquisition; never touches commercial registry.
"""
import hashlib,json,pathlib,re,shutil,sys
root=pathlib.Path(sys.argv[1])
plan=json.loads(pathlib.Path("audio/preview/qa-02g3-shtooka-plan.json").read_text())
stage=json.loads((root/"manifest.json").read_text())
assert plan["stage"]=="learning-preview-only"
assert plan["sourceCommit"]==stage["sourceCommit"]=="f759a0f18f27690742957619e1248ed91e9b3f2c"
assert len(plan["dualAsrTechnicalPassIds"])==228 and len(set(plan["dualAsrTechnicalPassIds"]))==228
assert len(plan["selected"])==176 and len(stage["records"])==276
assert plan["qcReportSha256"]=="f8fc97364833a8461a4b8a9c900274c25b0b7b704fef1ef694f8d5da88a33f71"
assert hashlib.sha1(("blob "+str(pathlib.Path("audio/release.js").stat().st_size)+"\0").encode()+pathlib.Path("audio/release.js").read_bytes()).hexdigest()=="571c1e11516a57ab6ebb01f5d8f360eaf41a5746"
old=pathlib.Path("audio/preview/registry.js").read_text()
m=re.search(r"Object\.freeze\(([\s\S]*)\);\s*$",old); assert m
registry=json.loads(m.group(1));assert len(registry["entries"])==15 and sum(map(len,registry["entries"].values()))==16
byid={r["id"]:r for r in stage["records"]};assert len(byid)==276
out=pathlib.Path("audio/preview/shtooka");out.mkdir(exist_ok=False)
for t in plan["selected"]:
    k=t["id"];assert re.fullmatch(r"h[12]-[0-9]{3}-word",k) and k not in registry["entries"] and k in plan["dualAsrTechnicalPassIds"]
    r=byid[k];assert all(t[x]==r[x] for x in ("id","text","pinyin","sourcePath","sourceCommit"))
    assert r["license"]=="CC-BY-SA-3.0-US" and r["speaker"]=="Yue Tan"
    f=root/r["file"];data=f.read_bytes()
    assert hashlib.sha256(data).hexdigest()==r["sha256"] and hashlib.sha1(("blob "+str(len(data))+"\0").encode()+data).hexdigest()==r["sourceBlob"]
    dest=out/(k+".mp3");assert not dest.exists();shutil.copyfile(f,dest)
    registry["entries"][k]=[{"id":"YT-"+k,"text":r["text"],"pinyin":r["pinyin"],"path":dest.as_posix(),"sha256":r["sha256"],"source":"Shtooka / audio-cmn","sourcePath":r["sourcePath"],"sourceBlob":r["sourceBlob"],"sourceCommit":r["sourceCommit"],"license":"CC-BY-SA-3.0-US","speaker":"Yue Tan","automaticPassed":True,"learningPreview":True,"independentReview":False,"commercialApproved":False,"readingScreen":t["readingScreen"]}]
assert len(registry["entries"])==191 and sum(map(len,registry["entries"].values()))==192
pathlib.Path("audio/preview/registry-02g3.js").write_text("/* Learning preview only, not commercial Gate B approval. */\nconst MIMI_AUDIO_PREVIEW=Object.freeze("+json.dumps(registry,ensure_ascii=False,indent=2)+");\n",encoding="utf-8")
shutil.copyfile(root/"Shtooka-original-notice.txt",out/"ORIGINAL-NOTICE.txt")
shutil.copyfile(root/"audio-cmn-README.md",out/"UPSTREAM-README.md")
(out/"NOTICE.md").write_text("""# Shtooka / audio-cmn learning-preview recordings

Recording copyright (c) 2009 Yue Tan, University of Caen, Shtooka project.
License: Creative Commons Attribution-ShareAlike 3.0 United States
(https://creativecommons.org/licenses/by-sa/3.0/us/).
Original notice is included in ORIGINAL-NOTICE.txt and archived at
https://fsi-languages.yojik.eu/audiocollections/detailled/cmn-caen-tan/readme.txt .
Original collection: https://swac-collections.org ; recording software https://shtooka.net/soft/shtooka_recorder/ .
MP3 compression / file renaming: Hugo Lopez, audio-cmn, pinned
https://github.com/hugolpz/audio-cmn/tree/f759a0f18f27690742957619e1248ed91e9b3f2c .
MIMI copies the source MP3 bytes unchanged, changing only paths to curriculum IDs.
The recordings retain the original CC BY-SA 3.0 US license, including redistribution and share-alike obligations; no additional restrictions.
No endorsement is implied. See registry-02g3.js for per-recording source path and SHA256.
Selection: source spelling and immutable blob, both ASR models exact, technical pass,
dictionary screen, with known neutral-tone lexical variants explicitly identified.
The source MP3 has no embedded Pinyin, and acoustic tones have not been independently certified.
Learning preview only; commercial Gate B unchanged.
""",encoding="utf-8")
print("PUBLISH_CANDIDATE",len(plan["selected"]),"TOTAL",len(registry["entries"]),"FILES",sum(map(len,registry["entries"].values())),flush=True)
