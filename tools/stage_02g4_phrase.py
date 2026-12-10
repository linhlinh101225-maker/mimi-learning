"""Find full utterances in the pinned Shtooka lexicon, ignoring terminal punctuation only.
Only stage new targets; do not release or infer an acoustic reading from a filename.
"""
import collections,concurrent.futures,hashlib,json,pathlib,re,sys,unicodedata,urllib.request,urllib.parse
B="f759a0f18f27690742957619e1248ed91e9b3f2c";BASE="https://raw.githubusercontent.com/hugolpz/audio-cmn/"+B+"/"
root=pathlib.Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=False)
def get(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"MIMI-audio-review/1.0"}),timeout=45) as r:return r.read(32_000_001)
        except Exception:
            if i==2:raise
def gitsha(b):return hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
targets=json.loads(pathlib.Path("audio/qa-02g1-all-targets.json").read_text())["targets"]
reg=json.loads(re.search(r"Object\.freeze\(([\s\S]*)\);\s*$",pathlib.Path("audio/preview/registry-02g4.js").read_text()).group(1))["entries"]
assert len(targets)==988 and len(reg)==198
tree=json.loads(get("https://api.github.com/repos/hugolpz/audio-cmn/git/trees/"+B+"?recursive=1"));assert not tree["truncated"]
files={x["path"]:x for x in tree["tree"] if x["type"]=="blob"}
notice=get("https://fsi-languages.yojik.eu/audiocollections/detailled/cmn-caen-tan/readme.txt");assert b"2009 Yue Tan" in notice and b"Share Alike 3.0 United States" in notice
(root/"Shtooka-original-notice.txt").write_bytes(notice)
def normalized(s):return unicodedata.normalize("NFC",s).strip().rstrip("。！!")
wanted=collections.defaultdict(list)
for t in targets:
    if t["id"] in reg:continue
    # HSK isolated words already audited; no bypass of held decisions.
    if t["kind"]=="word" and t["route"] in ("h1","h2"):continue
    # Only whole declarative/exclamatory phrase matches; avoid treating a word recording as a question.
    s=normalized(t["text"])
    if len(s)<2 or not re.fullmatch(r"[\u3400-\u9fff]+",s):continue
    p="64k/hsk/cmn-"+s+".mp3"
    if p in files:wanted[p].append(t)
def fetch(item):
    p,ts=item;x=files[p];b=get(BASE+urllib.parse.quote(p,safe="/"))
    assert len(b)==x["size"] and gitsha(b)==x["sha"]
    name="YT-"+x["sha"][:20]+".mp3";(root/name).write_bytes(b)
    return {"id":name[:-4],"file":name,"sha256":hashlib.sha256(b).hexdigest(),"sourceBlob":x["sha"],"sourcePath":p,"sourceText":p.removeprefix("64k/hsk/cmn-").removesuffix(".mp3"),"sourceCommit":B,"license":"CC-BY-SA-3.0-US","speaker":"Yue Tan","source":"Shtooka / audio-cmn","targets":ts}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:rows=list(ex.map(fetch,wanted.items()))
(root/"manifest.json").write_text(json.dumps({"stage":"candidate-only","records":rows},ensure_ascii=False,indent=2))
print("PHRASE_STAGE",json.dumps({"files":len(rows),"targets":sum(len(r["targets"]) for r in rows),"by_route":dict(collections.Counter(t["route"] for r in rows for t in r["targets"])),"by_kind":dict(collections.Counter(t["kind"] for r in rows for t in r["targets"]))},ensure_ascii=False),flush=True)
for r in rows:print("PHRASE_MATCH",r["id"],r["sourcePath"],",".join(t["id"] for t in r["targets"]),flush=True)
