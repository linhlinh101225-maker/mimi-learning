"""02G native source staging; no public speech, no release approval."""
import hashlib,json,pathlib,subprocess,urllib.request,sys
root=pathlib.Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=False)
d=json.loads(pathlib.Path("audio/qa-02g-native-source-index.json").read_text())
base="https://raw.githubusercontent.com/fbngrm/mandarin-sentence-audio/431c2d31d96db79999366f3d2ae82603c7b80005/"
def fetch(path):
    with urllib.request.urlopen(base+path,timeout=45) as r:
        return r.read(2_000_001)
def gitsha(b): return hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
index=fetch("data/word-audio.json")
assert gitsha(index)==d["indexBlob"]
up=json.loads(index)["words"]
lic=fetch("licenses/AISHELL3-Apache-2.0.txt")
assert gitsha(lic)=="d645695673349e3947e8e5ae42332d0ac3164cd7"
(root/"AISHELL3-Apache-2.0.txt").write_bytes(lic)
notice=fetch("NOTICE.md")
assert gitsha(notice)=="23918fa7d024497b442f3dc143da3474f67e96ee"
(root/"NOTICE.md").write_bytes(notice)
records=[]
for t in d["matches"]:
    for x in t["recordings"]:
        assert any(a["id"]==x["id"] and a["pinyin"]==x["pinyin"] and a["audio"]==x["path"] and a["bytes"]==x["bytes"] for a in up[t["text"]])
        b=fetch(x["path"])
        assert len(b)==x["bytes"],x["id"]
        p=root/(x["id"]+".mp3")
        p.write_bytes(b)
        probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(p)]))
        assert any(s["codec_name"]=="mp3" for s in probe["streams"])
        assert float(probe["format"]["duration"])>.08
        subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(p),"-f","null","-"],check=True)
        rec={**x,"route":t["route"],"index":t["index"],"text":t["text"],"expectedPinyin":t["pinyin"],"sha256":hashlib.sha256(b).hexdigest(),"duration":float(probe["format"]["duration"]),"sourceReview":"professional corpus annotation; not clip-specific MIMI approval","pronunciationPassed":None,"rightsCleared":False}
        records.append(rec)
        print("SOURCE_CHECK",x["id"],len(b),rec["sha256"],flush=True)
assert len(records)==24
(root/"native-source-report.json").write_text(json.dumps({"status":"candidate only","sourceCommit":"431c2d31d96db79999366f3d2ae82603c7b80005","records":records,"released":0},ensure_ascii=False,indent=2))
print("SOURCE_RESULT",len(records),"of 24",flush=True)
