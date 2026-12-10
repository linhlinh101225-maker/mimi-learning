"""02G.3 fetch pinned native source files, stage privately; no automatic publication."""
import concurrent.futures,hashlib,json,pathlib,re,sys,urllib.parse,urllib.request
B="f759a0f18f27690742957619e1248ed91e9b3f2c"
BASE="https://raw.githubusercontent.com/hugolpz/audio-cmn/"+B+"/"
def get(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"MIMI-audio-review/1.0"}),timeout=45) as r:return r.read(32_000_001)
        except Exception:
            if i==2:raise
def gitsha(b):return hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
root=pathlib.Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=False)
targets=json.loads(pathlib.Path("audio/qa-02g1-all-targets.json").read_text())["targets"]
assert len(targets)==988
tree=json.loads(get("https://api.github.com/repos/hugolpz/audio-cmn/git/trees/"+B+"?recursive=1"))
# Tree JSON may exceed the small-file limit; this path is checked separately below.
assert not tree["truncated"]
files={x["path"]:x for x in tree["tree"] if x["type"]=="blob"}
readme=get(BASE+"README.md");assert gitsha(readme)=="2096d98373707375a99adab8386306bd8461d96c"
(root/"audio-cmn-README.md").write_bytes(readme)
notice=get("https://fsi-languages.yojik.eu/audiocollections/detailled/cmn-caen-tan/readme.txt")
assert b"2009 Yue Tan" in notice and b"Share Alike 3.0 United States" in notice
(root/"Shtooka-original-notice.txt").write_bytes(notice)
items=[]
for t in targets:
    if t["kind"]!="word":continue
    p="64k/hsk/cmn-"+t["text"]+".mp3"
    if p in files:items.append((t,p,files[p]))
assert len(items)==276,len(items)
def one(item):
    t,p,x=item
    b=get(BASE+urllib.parse.quote(p,safe="/"));assert len(b)==x["size"] and gitsha(b)==x["sha"],p
    dest=t["id"]+".mp3";(root/dest).write_bytes(b)
    return {**t,"file":dest,"sourcePath":p,"sourceCommit":B,"sourceBlob":x["sha"],"sha256":hashlib.sha256(b).hexdigest(),"bytes":len(b),"license":"CC-BY-SA-3.0-US","speaker":"Yue Tan","source":"audio-cmn / Shtooka"}
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
    rows=list(ex.map(one,items))
(root/"manifest.json").write_text(json.dumps({"records":rows,"sourceCommit":B},ensure_ascii=False,indent=2))
print("STAGED",len(rows),flush=True)
