"""Native-source discovery and bounded screening for missing MIMI words.
No candidate publication. Preserve source licence and exact target identity."""
import collections, hashlib, json, pathlib, re, subprocess, sys, time, unicodedata, urllib.parse, urllib.request
from pypinyin import pinyin, Style
root=pathlib.Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=False)
api="https://commons.wikimedia.org/w/api.php"
def get(url,limit=8_000_000):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"MIMI-Audio-Research/1.0 (https://github.com/linhlinh101225-maker/mimi-learning)"}),timeout=45) as r:
                b=r.read(limit+1);assert len(b)<=limit;return b
        except Exception:
            if i==2:raise
            time.sleep(2**i)
def query(**kw):
    return json.loads(get(api+"?"+urllib.parse.urlencode({"action":"query","format":"json","formatversion":2,**kw})))
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(s):return "".join(c for c in unicodedata.normalize("NFC",s).lower() if c.isalpha())
targets=json.loads(pathlib.Path("audio/qa-02g1-all-targets.json").read_text())["targets"]
reg=json.loads(re.search(r"Object\.freeze\(([\s\S]*)\);\s*$",pathlib.Path("audio/preview/registry-02g4c.js").read_text()).group(1))["entries"]
assert len(targets)==988 and len(reg)==209
wanted=collections.defaultdict(list)
for t in targets:
    s=t["text"]
    if t["id"] in reg or t["kind"]!="word" or not t.get("pinyin") or not re.fullmatch(r"[\u3400-\u9fff]{1,8}",s):continue
    readings=pinyin(s,style=Style.TONE,heteronym=True)
    if len(s)==1 and len(readings[0])!=1:continue
    if norm("".join(x[0] for x in readings))!=norm(t["pinyin"]):continue
    wanted[s].append(t)
files=collections.defaultdict(list);cont={}
while True:
    q=query(list="categorymembers",cmtitle="Category:Lingua Libre pronunciation-cmn",cmtype="file",cmlimit=500,**cont)
    for row in q["query"]["categorymembers"]:
        m=re.fullmatch(r"File:LL-Q9192 \(cmn\)-(.+)-([^-]+)\.wav",row["title"])
        if m and m[2] in wanted:files[m[2]].append((m[1],row["title"]))
    cont=q.get("continue",{})
    if not cont:break
    time.sleep(.25)
print("NATIVE_DISCOVERY",json.dumps({"matchedTexts":len(files),"matchedTargets":sum(len(wanted[s]) for s in files),"files":sum(map(len,files.values()))},ensure_ascii=False),flush=True)
allowed={"CC0":"CC0-1.0","CC BY 4.0":"CC-BY-4.0","CC BY-SA 4.0":"CC-BY-SA-4.0","CC BY 3.0":"CC-BY-3.0","CC BY-SA 3.0":"CC-BY-SA-3.0"}
rows=[];held=[]
for s in sorted(files,key=lambda s:(-len(wanted[s]),s)):
    if len(rows)>=24:break
    t=wanted[s][0]
    for speaker,title in sorted(files[s],key=lambda v:(v[0]!="CanonNi",v[0],v[1])):
        try:
            page=query(titles=title,prop="imageinfo",iiprop="url|sha1|size|mime|extmetadata",iiextmetadatalanguage="en")["query"]["pages"][0]
            ii=page["imageinfo"][0];meta=ii["extmetadata"]
            val=lambda k:meta.get(k,{}).get("value","")
            lic=allowed.get(val("LicenseShortName"));url=val("LicenseUrl")
            if not lic or not url.startswith(("https://creativecommons.org/","http://creativecommons.org/")) or not val("Artist") or val("Restrictions"):continue
            if not ii["url"].startswith("https://upload.wikimedia.org/") or ii["size"]>2_000_000:continue
            b=get(ii["url"],2_000_000);assert len(b)==ii["size"]
            assert hashlib.sha1(b).hexdigest()==ii["sha1"]
            src=root/(t["id"]+".wav");src.write_bytes(b)
            dst=root/(t["id"]+".mp3")
            subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(src),"-ac","1","-ar","24000","-b:a","64k",str(dst)],check=True)
            src.unlink()
            row={"id":t["id"],"text":t["text"],"pinyin":t["pinyin"],"file":dst.name,"sha256":sha(dst.read_bytes()),"sourceSha256":sha(b),"sourceSha1":ii["sha1"],"sourceTitle":title,"sourceUrl":ii["url"],"sourcePage":ii["descriptionurl"],"license":lic,"licenseUrl":url,"artist":val("Artist"),"credit":val("Credit"),"speakerLabel":speaker,"otherExactTargets":[x["id"] for x in wanted[s][1:]],"dictionaryScreen":"exact expected pinyin; not acoustic tone review","modification":"mono 24kHz 64kbps MP3 conversion only","independentReview":False,"commercialApproved":False}
            rows.append(row);print("NATIVE_STAGED",json.dumps({k:row[k] for k in ("id","sourceTitle","sourcePage","license","sha256")},ensure_ascii=False),flush=True);break
        except Exception as e:
            held.append({"id":t["id"],"title":title,"error":str(e)[:300]})
            for ext in (".wav",".mp3"):(root/(t["id"]+ext)).unlink(missing_ok=True)
        finally:time.sleep(.3)
(root/"manifest.json").write_text(json.dumps({"stage":"candidate-only","records":rows,"held":held,"matchedTexts":len(files),"matchedTargets":sum(len(wanted[s]) for s in files)},ensure_ascii=False,indent=2))
print("NATIVE_COUNT",len(rows),flush=True)
