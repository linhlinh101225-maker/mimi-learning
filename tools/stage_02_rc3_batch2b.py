"""Native-source discovery and bounded screening for missing MIMI words.
No candidate publication. Preserve source licence and exact target identity."""
import collections, hashlib, json, pathlib, re, subprocess, sys, time, unicodedata, urllib.parse, urllib.request, urllib.error, html, shutil
from pypinyin import pinyin, Style
for exe in ("ffmpeg","ffprobe"):
    if not shutil.which(exe):raise RuntimeError("Missing required executable: "+exe)
root=pathlib.Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=False)
api="https://commons.wikimedia.org/w/api.php"
class RateLimited(Exception):pass
last_request=0.0
def get(url,limit=8_000_000):
    global last_request
    time.sleep(max(0,5-(time.monotonic()-last_request)))
    last_request=time.monotonic()
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"MIMI-Audio-Research/1.0 (https://github.com/linhlinh101225-maker/mimi-learning)"}),timeout=45) as r:
            b=r.read(limit+1)
            if len(b)>limit:raise ValueError("response_too_large")
            return b
    except urllib.error.HTTPError as e:
        if e.code==429:raise RateLimited("HTTP 429; stopping this run; Retry-After="+str(e.headers.get("Retry-After","unspecified"))) from e
        raise
def query(**kw):
    return json.loads(get(api+"?"+urllib.parse.urlencode({"action":"query","format":"json","formatversion":2,**kw})))
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(s):return "".join(c for c in unicodedata.normalize("NFC",s).lower() if c.isalpha())
targets=json.loads(pathlib.Path("audio/qa-02g1-all-targets.json").read_text())["targets"]
reg=json.loads(re.search(r"Object\.freeze\(([\s\S]*)\);\s*$",pathlib.Path("audio/preview/registry-02g4c.js").read_text()).group(1))["entries"]
assert len(targets)==988 and set(reg).issubset({t["id"] for t in targets})
# Match complete utterances, ignoring only terminal sentence punctuation.
def text_norm(s):return unicodedata.normalize("NFC",s).strip().rstrip("。！？!?")
wanted=collections.defaultdict(list);by_py=collections.defaultdict(list)
for t in targets:
    s=text_norm(t["text"])
    if t["id"] in reg or not re.fullmatch(r"[\u3400-\u9fff，、；：？！，。]{1,60}",s):continue
    if t["kind"]=="word":
        if not t.get("pinyin"):continue
        readings=pinyin(s,style=Style.TONE,heteronym=True)
        if len(s)==1 and len(readings[0])!=1:continue
        if norm("".join(x[0] for x in readings))!=norm(t["pinyin"]):continue
        by_py[norm(t["pinyin"])].append(s)
    wanted[s].append(t)
plan=json.loads(pathlib.Path("audio/qa-02-rc3-batch2b-plan.json").read_text())
assert plan["sourceRun"]==48574493981 and len(plan["files"])==11
target_map={t["id"]:t for t in targets}
files=collections.defaultdict(list);planned={}
# Restrict to known Batch 01 held words; no category rescan.
for row in plan["files"]:
    t=target_map[row["id"]];s=text_norm(t["text"])
    if t["id"] in reg:continue
    if t["kind"]!="word" or t not in wanted.get(s,[]):
        print("RIGHTS_RECHECK_HELD",t["id"],"dictionary_or_kind",flush=True);continue
    m=re.fullmatch(r"File:Zh[- ](.+)\.(ogg|oga|wav|mp3|flac|opus)",row["title"],re.I)
    if not m or norm(m[1])!=norm(t["pinyin"]):
        print("RIGHTS_RECHECK_HELD",t["id"],"pinyin_filename_mismatch",flush=True);continue
    files[s].append(("",row["title"],"commons-pinyin"))
    planned[s]=row
    wanted[s]=[t]
print("RIGHTS_RECHECK_DISCOVERY",json.dumps({"planned":len(plan["files"]),"eligibleDictionaryTargets":len(files)},ensure_ascii=False),flush=True)
metadata={};limited=False
titles=sorted({title for v in files.values() for _,title,_ in v})
try:
    for i in range(0,len(titles),10):
        q=query(titles="|".join(titles[i:i+10]),prop="imageinfo",iiprop="url|sha1|size|mime|extmetadata",iiextmetadatalanguage="en")
        for page in q["query"]["pages"]:metadata[page["title"]]=page
except RateLimited as e:
    limited=True;print("NATIVE_RATE_LIMIT",str(e),flush=True)
print("NATIVE_DISCOVERY",json.dumps({"matchedTexts":len(files),"matchedTargets":sum(len(wanted[s]) for s in files),"files":sum(map(len,files.values()))},ensure_ascii=False),flush=True)
allowed={"CC BY 2.0 fr":"CC-BY-2.0-FR","CC BY-SA 3.0 us":"CC-BY-SA-3.0-US"}
license_paths={"CC-BY-2.0-FR":"/licenses/by/2.0/fr","CC-BY-SA-3.0-US":"/licenses/by-sa/3.0/us"}
def text_value(v):
    return html.unescape(re.sub(r"<[^>]*>","",str(v))).strip()
def check_license(meta):
    val=lambda k:text_value(meta.get(k,{}).get("value",""))
    name=val("LicenseShortName");url=val("LicenseUrl");u=urllib.parse.urlparse(url)
    lic=allowed.get(name)
    if not lic:raise ValueError("license_label:"+name)
    if u.scheme not in ("https","http") or u.hostname!="creativecommons.org":raise ValueError("license_host")
    prefix=license_paths[lic]
    if not (u.path.rstrip("/")==prefix or u.path.startswith(prefix+"/deed") or u.path.startswith(prefix+"/legalcode")):raise ValueError("license_path")
    if not val("Artist"):raise ValueError("missing_artist")
    if val("Restrictions").lower() not in ("","false","none"):raise ValueError("restrictions:"+val("Restrictions"))
    return lic,url
def verify_sha1(data,expected):
    actual=hashlib.sha1(data).hexdigest()
    expected=expected.strip().lower()
    if re.fullmatch(r"[0-9a-f]{40}",expected):ok=actual==expected
    elif re.fullmatch(r"[0-9a-z]{1,31}",expected):ok=int(actual,16)==int(expected,36)
    else:ok=False
    if not ok:raise ValueError("source_sha1_mismatch")
    return actual
assert verify_sha1(b"abc","a9993e364706816aba3e25717850c26c9cd0d89d")=="a9993e364706816aba3e25717850c26c9cd0d89d"
rows=[];held=[]
for s in files:
    if limited or len(rows)>=48:break
    t=sorted(wanted[s],key=lambda x:(x["route"]!="office",x["kind"]=="word",x["id"]))[0]
    for speaker,title,source_type in sorted(files[s],key=lambda v:(v[2]!="lingua-libre",v[0]!="CanonNi",v[1])):
        try:
            page=metadata[title]
            ii=page["imageinfo"][0];meta=ii["extmetadata"]
            val=lambda k:text_value(meta.get(k,{}).get("value",""))
            lic,url=check_license(meta)
            if val("LicenseShortName")!=planned[s]["licenseLabel"]:raise ValueError("license_changed_since_batch1")
            desc=val("ImageDescription");credit=val("Credit")
            if re.search(r"\b(?:synthetic|speech synthesis|text.to.speech|computer.generated|google translate|tts|AI.generated)\b",desc+" "+credit,re.I):raise ValueError("synthetic_or_uncertain_origin")
            if source_type=="commons-pinyin":
                if t["kind"]!="word":raise ValueError("pinyin_file_not_sentence")
                if not re.search(r"\bMandarin\b|普通话|國語|国語",desc,re.I):raise ValueError("missing_explicit_mandarin")
                if not re.search(r"(?<![\u3400-\u9fff])"+re.escape(s)+r"(?![\u3400-\u9fff])",desc):raise ValueError("missing_exact_han_transcript")
                if not re.search(r"\bown work\b|\bself.recorded\b|自己录制|自行錄製",credit+" "+desc,re.I):raise ValueError("missing_self_recorded_provenance")
            else:
                m=re.fullmatch(r"File:LL-Q9192 \(cmn\)-(.+)-([^-]+)\.wav",title)
                if not m or text_norm(m[2])!=s:raise ValueError("source_text_mismatch")
            if not ii["url"].startswith("https://upload.wikimedia.org/") or ii["size"]>2_000_000:raise ValueError("source_url_or_size")
            b=get(ii["url"],2_000_000)
            if len(b)!=ii["size"]:raise ValueError("source_size_mismatch")
            source_sha1=verify_sha1(b,ii["sha1"])
            src=root/(t["id"]+".wav");src.write_bytes(b)
            dst=root/(t["id"]+".mp3")
            subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(src),"-ac","1","-ar","24000","-b:a","64k",str(dst)],check=True)
            src.unlink()
            row={"id":t["id"],"text":t["text"],"pinyin":t["pinyin"],"file":dst.name,"sha256":sha(dst.read_bytes()),"sourceSha256":sha(b),"sourceSha1":source_sha1,"sourceApiSha1":ii["sha1"],"sourceTitle":title,"sourceType":source_type,"sourceText":s,"sourceDescription":desc,"sourceUrl":ii["url"],"sourcePage":ii["descriptionurl"],"license":lic,"licenseUrl":url,"artist":val("Artist"),"credit":val("Credit"),"speakerLabel":speaker,"otherExactTargets":[x["id"] for x in wanted[s] if x["id"]!=t["id"]],"dictionaryScreen":"exact expected pinyin; not acoustic tone review" if t["kind"]=="word" else "complete source transcript; not acoustic tone review","modification":"mono 24kHz 64kbps MP3 conversion only","independentReview":False,"commercialApproved":False}
            rows.append(row);print("NATIVE_STAGED",json.dumps({k:row[k] for k in ("id","sourceTitle","sourcePage","license","sha256")},ensure_ascii=False),flush=True);break
        except RateLimited as e:
            limited=True
            print("NATIVE_RATE_LIMIT",str(e),flush=True)
            break
        except Exception as e:
            held.append({"id":t["id"],"title":title,"error":str(e)[:300]})
            print("NATIVE_HELD",json.dumps(held[-1],ensure_ascii=False),flush=True)
            for ext in (".wav",".mp3"):(root/(t["id"]+ext)).unlink(missing_ok=True)
        finally:pass
(root/"manifest.json").write_text(json.dumps({"stage":"candidate-only","records":rows,"held":held,"rateLimited":limited,"matchedTexts":len(files),"matchedTargets":sum(len(wanted[s]) for s in files)},ensure_ascii=False,indent=2))
print("NATIVE_COUNT",len(rows),flush=True)
print("NATIVE_REJECTION_SUMMARY",json.dumps(dict(collections.Counter(x["error"] for x in held)),ensure_ascii=False),flush=True)
