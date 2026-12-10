"""02G.1 full curriculum source discovery. Never publishes or approves recordings."""
import collections, concurrent.futures, hashlib, json, pathlib, re, subprocess, sys, unicodedata, urllib.request
A="431c2d31d96db79999366f3d2ae82603c7b80005"
B="f759a0f18f27690742957619e1248ed91e9b3f2c"
BASE="https://raw.githubusercontent.com/fbngrm/mandarin-sentence-audio/"+A+"/"
def get(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"MIMI-corpus-source-audit/1.0"}),timeout=45) as r:
                return r.read()
        except Exception:
            if attempt==2: raise
def gitsha(b): return hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
def normal(s):return unicodedata.normalize("NFC",s).strip().rstrip("。！？!?，；;.")
def py_norm(s):return re.sub(r"[\s'’-]+","",unicodedata.normalize("NFC",s.lower()))
def main():
    d=json.loads(pathlib.Path("audio/qa-02g1-all-targets.json").read_text())
    targets=d["targets"];assert len(targets)==988
    queries=collections.defaultdict(list)
    for t in targets:queries[normal(t["text"])].append(t)
    word_index=get(BASE+"data/word-audio.json");assert gitsha(word_index)=="b10cd90c93a4871b546ccc474a830a5cad9d86cd"
    words=json.loads(word_index)["words"]
    raw=get(BASE+"manifest.json");assert gitsha(raw)=="e7e7fd3682c518c7defa954de29c120d1b224c1c"
    manifest=json.loads(raw);shards=[(k,v) for k,v in manifest["files"].items() if k.startswith("data/aishell3/")]
    assert sum(v["records"] for k,v in shards)==88035
    def scan(item):
        k,v=item;b=get(BASE+k);assert hashlib.sha256(b).hexdigest()==v["sha256"],k
        rows=json.loads(b);assert len(rows)==v["records"],k
        hits=[]
        for r in rows:
            if normal(r["text"]) in queries:
                hits.append({k:r[k] for k in ("id","text","pinyin","audio","speaker","license")})
        return hits,len(rows)
    corpus=collections.defaultdict(list);n=0
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for i,(hits,count) in enumerate(ex.map(scan,shards),1):
            n+=count
            for r in hits:corpus[normal(r["text"])].append(r)
            if i%25==0 or i==len(shards):print("SHARD_PROGRESS",i,len(shards),n,flush=True)
    assert n==88035
    tree=json.loads(get("https://api.github.com/repos/hugolpz/audio-cmn/git/trees/"+B+"?recursive=1"))
    assert not tree["truncated"],"Truncated tree: do not claim coverage"
    files={x["path"]:x for x in tree["tree"] if x["type"]=="blob"}
    readme=get("https://raw.githubusercontent.com/hugolpz/audio-cmn/"+B+"/README.md")
    assert gitsha(readme)=="2096d98373707375a99adab8386306bd8461d96c"
    counts=collections.Counter();rows=[]
    for t in targets:
        hits=[]
        exact=corpus.get(normal(t["text"]),[])
        proven={r["id"] for r in words.get(t["text"],[]) if t["pinyin"] and any(py_norm(p)==py_norm(t["pinyin"]) for p in r["readings"])}
        for r in exact:
            hits.append({**r,"source":"AISHELL-3","readingStatus":"indexed_pinyin_match" if r["id"] in proven else "requires_context_or_reading_review"})
        if t["kind"]=="word":
            path="64k/hsk/cmn-"+t["text"]+".mp3"
            if path in files:
                x=files[path];hits.append({"source":"audio-cmn / Shtooka Yue Tan","path":path,"gitBlob":x["sha"],"bytes":x.get("size"),"license":"CC BY-SA; exact original version and attribution to verify","readingStatus":"filename_match_only"})
        counts[t["kind"]+"_total"]+=1
        if hits:counts[t["kind"]+"_matched"]+=1
        if exact:counts[t["kind"]+"_aishell"]+=1
        if any(h["source"].startswith("audio-cmn") for h in hits):counts[t["kind"]+"_shtooka"]+=1
        if proven:counts[t["kind"]+"_indexed_pinyin"]+=1
        rows.append({**t,"candidates":hits,"languageApproval":None,"rightsCleared":False})
        if hits:print("MATCH",json.dumps({"id":t["id"],"sources":[h["source"] for h in hits],"n":len(hits)},ensure_ascii=False),flush=True)
    report={"schema":1,"stage":"discovery only","sourceCommits":{"aishell3":A,"audio-cmn":B},"aishell3_scanned":n,"shards":len(shards),"audio_cmn_hsk_files":sum(k.startswith("64k/hsk/") and k.endswith(".mp3") for k in files),"counts":dict(counts),"targets":rows,"released":0}
    pathlib.Path(sys.argv[1]).write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print("DISCOVERY_RESULT",json.dumps({k:v for k,v in report.items() if k!="targets"},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
