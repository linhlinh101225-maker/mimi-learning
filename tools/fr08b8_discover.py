"""Read-only source discovery: exact Tatoeba text + explicitly redistributable audio license.
No audio is published or considered approved. All results remain candidate HOLD."""
import bz2, csv, hashlib, io, json, pathlib, re, unicodedata, urllib.request
from collections import Counter
ROOT="https://downloads.tatoeba.org/exports/per_language/cmn/"
def download(name):
    req=urllib.request.Request(ROOT+name,headers={"User-Agent":"MIMI curriculum candidate audit/1.0"})
    with urllib.request.urlopen(req,timeout=60) as f:
        b=f.read(20_000_001)
        if len(b)>20_000_000: raise ValueError("Export too large")
        return b, f.headers.get("Last-Modified")
def parse(name):
    b,date=download(name)
    raw=bz2.decompress(b)
    return list(csv.reader(io.StringIO(raw.decode("utf-8")),delimiter="\t")),{"sha256":hashlib.sha256(b).hexdigest(),"lastModified":date,"url":ROOT+name}
def norm(s): return unicodedata.normalize("NFC",s).strip()
index=pathlib.Path("index.html").read_text()
def extract(a,b): return json.loads(index.split("const "+a+"=",1)[1].split(";\nconst "+b+"=",1)[0])
data,extra,units=extract("DATA","EXTRA"),extract("EXTRA","UNITS"),extract("UNITS","BASE")
registry=json.loads(pathlib.Path("audio/preview/registry-02g4c.js").read_text().split("Object.freeze(",1)[1].rsplit(");",1)[0])["entries"]
targets=[]
for route,d in data.items():
    cards=d["items"]+[w for _,items in extra[route] for w in items]
    for i,w in enumerate(cards,1):
        for kind,text,py in [("word",w[0],w[1]),("example",w[5],None)]:
            targets.append(dict(id=f"{route}-{i:03d}-{kind}",text=text,pinyin=py))
    for i,u in enumerate(units[route],1):
        targets.append(dict(id=f"unit-{route}-{i:03d}",text=u[2][u[3]],pinyin=None))
targets+=json.loads(pathlib.Path("audio/fr08b8-office-targets.json").read_text())["targets"]
assert len(targets)==1233 and len({x["id"] for x in targets})==1233
sentences,smeta=parse("cmn_sentences.tsv.bz2")
audio,ameta=parse("cmn_sentences_with_audio.tsv.bz2")
index={}
for row in sentences:
    if len(row)==3 and row[1]=="cmn" and row[0].isdigit(): text=row[2]
    elif len(row)==2 and row[0].isdigit(): text=row[1]
    else: continue
    index.setdefault(norm(text),[]).append(row[0])
allowed={"CC0","CC0 1.0","CC BY 2.0","CC BY 2.0 FR","CC BY 3.0","CC BY 4.0","CC BY-SA 2.0","CC BY-SA 3.0","CC BY-SA 4.0","CC-BY","CC-BY-SA","CC-BY 2.0","CC-BY 2.0 FR","CC-BY 3.0","CC-BY 4.0","CC-BY-SA 3.0","CC-BY-SA 4.0"}
# Bare CC-BY/CC-BY-SA may be a version-unspecified label: HOLD until source page confirms version.
byid={}
print('FR08B8_EXPORT_DIAGNOSTICS',json.dumps({'sentenceWidths':dict(Counter(len(r) for r in sentences)), 'audioWidths':dict(Counter(len(r) for r in audio)), 'indexedSentences':sum(len(v) for v in index.values()), 'licenseLabels':dict(Counter(r[3].strip() for r in audio if len(r)>=4))},ensure_ascii=False))
for row in audio:
    if len(row) not in (4,5): continue
    sid,aid,user,lic=row[:4]
    credit=row[4] if len(row)==5 else ""
    if not sid.isdigit() or not aid.isdigit() or not user or lic.strip().upper() not in allowed: continue
    byid.setdefault(sid,[]).append(dict(sentenceId=sid,audioId=aid,author=user,licenseLabel=lic,attributionUrl=credit,sourcePage="https://tatoeba.org/en/sentences/show/"+sid))
matches=[]
for t in targets:
    if t["id"] in registry or t["id"]=="office-supp-004": continue
    c=[r for sid in index.get(norm(t["text"]),[]) for r in byid.get(sid,[])]
    if c: matches.append(dict(targetId=t["id"],text=t["text"],pinyin=t.get("pinyin"),candidates=c,status="HOLD_SOURCE_PAGE_RIGHTS_READING_ASR_SIGNAL_INDEPENDENT_REVIEW"))
report=dict(scope="Exact text candidate discovery only; no downloadable audio acquired or approved",exports=[smeta,ameta],targetCount=len(targets),matchedTargets=len(matches),released=0,gateB="LOCKED",matches=matches)
pathlib.Path("fr08b8-tatoeba-discovery.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print("FR08B8_DISCOVERY",json.dumps(dict(targets=len(targets),sentenceRows=len(sentences),audioRows=len(audio),matchedTargets=len(matches),released=0,licenseLabels=sorted({r["licenseLabel"] for v in matches for r in v["candidates"]}))))
