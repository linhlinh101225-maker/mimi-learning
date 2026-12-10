"""FA-001..005: exact native recordings from declared licensed corpora.
No existing recordings or commercial registry changed. Stage only.
"""
import bz2,collections,concurrent.futures,hashlib,json,pathlib,re,sys,unicodedata,urllib.request,urllib.parse
root=pathlib.Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=False)
def get(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"MIMI-licensed-audio-audit/1.0"}),timeout=45) as r:return r.read(32_000_001)
        except Exception:
            if attempt==2:raise
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(s):return unicodedata.normalize("NFC",s).strip().rstrip("。！？!?，；;.")
targets=json.loads(pathlib.Path("audio/qa-02g1-all-targets.json").read_text())["targets"];assert len(targets)==988
reg=json.loads(re.search(r"Object\.freeze\(([\s\S]*)\);\s*$",pathlib.Path("audio/preview/registry-02g3.js").read_text()).group(1))["entries"];assert len(reg)==191
# Exact sentences only. No guessing word readings, no script conversion or segmentation.
wanted=collections.defaultdict(list)
for t in targets:
    if t["id"] not in reg and t["kind"]!="word":wanted[norm(t["text"])].append(t)
base="https://downloads.tatoeba.org/exports/per_language/cmn/"
data={k:get(base+"cmn_"+k+".tsv.bz2") for k in ("sentences","sentences_with_audio","user_languages")}
for k,b in data.items():(root/(k+".tsv.bz2")).write_bytes(b)
sent={}
for line in bz2.decompress(data["sentences"]).decode("utf-8").splitlines():
    x=line.split("\t",2)
    assert len(x)==3
    if x[1]=="cmn" and norm(x[2]) in wanted:sent[x[0]]=x[2]
native=set()
for line in bz2.decompress(data["user_languages"]).decode("utf-8").splitlines():
    x=line.split("\t")
    if len(x)>=3 and x[0]=="cmn" and x[1]=="5":native.add(x[2])
print("TATOEBA_METADATA",len(sent),len(native),flush=True)
# Explicit standard CC licences only; no NC/ND, no empty licenses.
licenses={"CC0":"CC0-1.0","CC0 1.0":"CC0-1.0","CC BY 4.0":"CC-BY-4.0","CC BY-SA 4.0":"CC-BY-SA-4.0","CC BY 3.0":"CC-BY-3.0","CC BY-SA 3.0":"CC-BY-SA-3.0","CC BY 2.0":"CC-BY-2.0","CC BY-SA 2.0":"CC-BY-SA-2.0","CC-BY":"CC-BY-2.0","CC-BY 4.0":"CC-BY-4.0","CC-BY-SA 4.0":"CC-BY-SA-4.0"}
# Do not infer version for unversioned label.
licenses.pop("CC-BY",None)
def canonical(v):
    if v in licenses:return licenses[v]
    m=re.fullmatch(r"https?://creativecommons\.org/(?:licenses/(by|by-sa)/(2\.0|3\.0|4\.0)(?:/([a-z]{2}))?|publicdomain/zero/(1\.0))/?",v)
    if not m:return None
    if m[4]:return "CC0-1.0"
    return "CC-"+m[1].upper()+"-"+m[2]+("-"+m[3].upper() if m[3] else "")
records=[];observed=collections.Counter();seen=set()
for line in bz2.decompress(data["sentences_with_audio"]).decode("utf-8").splitlines():
    x=line.split("\t");assert len(x)>=4
    sid,aid,author,lic=x[:4];attr=x[4] if len(x)>4 else ""
    if sid not in sent:continue
    observed[lic]+=1
    license=canonical(lic)
    if not license or not author or author not in native or not aid.isdigit():continue
    if aid in seen:continue
    seen.add(aid)
    records.append({"source":"Tatoeba","id":"TB-"+aid,"file":"TB-"+aid+".mp3","sourceUrl":"https://tatoeba.org/audio/download/"+aid,"sentenceId":sid,"speaker":author,"attributionUrl":attr or "https://tatoeba.org/en/user/profile/"+urllib.parse.quote(author),"license":license,"originalLicense":lic,"nativeSelfReported":True,"sourceText":sent[sid],"targets":wanted[norm(sent[sid])]})
print("TATOEBA_LICENSES",json.dumps(dict(observed),ensure_ascii=False),flush=True)
# The four AISHELL-3 matches already verified by full corpus transcript scan.
A="431c2d31d96db79999366f3d2ae82603c7b80005"
ab="https://raw.githubusercontent.com/fbngrm/mandarin-sentence-audio/"+A+"/"
for rid in ["SSB11100240","SSB10560003","SSB04700050","SSB12040392"]:
    sp=rid[:7];shard=json.loads(get(ab+"data/aishell3/"+sp+".json"))
    row=next(x for x in shard if x["id"]==rid);assert row["license"]=="Apache-2.0" and norm(row["text"]) in wanted
    records.append({"source":"AISHELL-3","id":rid,"file":rid+".mp3","sourceUrl":ab+row["audio"],"sourcePath":row["audio"],"sourceCommit":A,"license":"Apache-2.0","speaker":sp,"sourceText":row["text"],"sourcePinyin":row["pinyin"],"targets":wanted[norm(row["text"])]})
def fetch(r):
    try:
        b=get(r["sourceUrl"]);assert 512<len(b)<2_000_000
        # Decoder and ASR run after staging. No automatic publication.
        (root/r["file"]).write_bytes(b);return {**r,"sha256":sha(b),"bytes":len(b)}
    except Exception as e:
        return {**r,"error":str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:rows=list(ex.map(fetch,records))
report={"stage":"candidate-only","snapshotSha256":{k:sha(b) for k,b in data.items()},"observedMatchedTatoebaLicenses":dict(observed),"records":rows,"targetCount":len(targets),"uncoveredSentenceTargets":sum(len(v) for v in wanted.values())}
(root/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print("FA_STAGE",json.dumps({"records":len(rows),"downloaded":sum("sha256" in r for r in rows),"targets":len({t["id"] for r in rows if "sha256" in r for t in r["targets"]}),"sources":dict(collections.Counter(r["source"] for r in rows if "sha256" in r))}),flush=True)
