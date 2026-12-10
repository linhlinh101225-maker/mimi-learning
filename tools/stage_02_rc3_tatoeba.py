"""RC3 batch 2: exact complete Mandarin sentences from official Tatoeba exports.
No synthetic speech, no new curriculum text, no independent approval."""
import bz2,collections,hashlib,json,pathlib,re,subprocess,sys,time,unicodedata,urllib.request,urllib.error,urllib.parse
from tatoeba_rc3_tsv import split_tsv,native_users,audio_rows
root=pathlib.Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=False)
base="https://downloads.tatoeba.org/exports/per_language/cmn/"
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(s):return unicodedata.normalize("NFC",s).strip()
class RateLimited(Exception):pass
last=0.0
def get(url,limit,hosts):
    global last
    time.sleep(max(0,3-(time.monotonic()-last)));last=time.monotonic()
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"MIMI-Audio-Research/1.0 (https://github.com/linhlinh101225-maker/mimi-learning)"}),timeout=45) as r:
            u=urllib.parse.urlparse(r.geturl())
            if u.scheme!="https" or u.hostname not in hosts:raise ValueError("unexpected_redirect")
            b=r.read(limit+1)
            if len(b)>limit:raise ValueError("response_too_large")
            return b
    except urllib.error.HTTPError as e:
        if e.code==429:raise RateLimited("HTTP 429; stop; Retry-After="+str(e.headers.get("Retry-After","unspecified"))) from e
        raise
exports={}
def table(name):
    url=base+"cmn_"+name+".tsv.bz2"
    b=get(url,8_000_000,{"downloads.tatoeba.org"})
    exports[name]={"url":url,"sha256":sha(b)}
    return split_tsv(bz2.decompress(b).decode("utf-8-sig"))
# Strict known licenses, no NC, ND, unknown or empty.
licenses={}
for code,path in [("CC-BY-4.0","licenses/by/4.0"),("CC-BY-SA-4.0","licenses/by-sa/4.0"),("CC-BY-3.0","licenses/by/3.0"),("CC-BY-SA-3.0","licenses/by-sa/3.0"),("CC-BY-2.0-FR","licenses/by/2.0/fr"),("CC0-1.0","publicdomain/zero/1.0")]:
    url="https://creativecommons.org/"+path+"/"
    aliases={code.lower(),code.lower().replace("-"," "),code.lower().replace("cc-","cc ").replace("-4.0"," 4.0").replace("-3.0"," 3.0").replace("-2.0-fr"," 2.0 fr"),url.rstrip("/"),url.replace("https:","http:").rstrip("/")}
    for a in aliases:licenses[a]=(code,url)
def license(s):return licenses.get(s.strip().lower().rstrip("/"))
targets=json.loads(pathlib.Path("audio/qa-02g1-all-targets.json").read_text())["targets"]
reg=json.loads(re.search(r"Object\.freeze\(([\s\S]*)\);\s*$",pathlib.Path("audio/preview/registry-02g4c.js").read_text()).group(1))["entries"]
assert len(targets)==988 and set(reg).issubset({t["id"] for t in targets})
wanted=collections.defaultdict(list)
for t in targets:
    # Full sentence only. Preserve punctuation, including question intonation.
    if t["id"] not in reg and t["kind"] in ("example","unit") and len(norm(t["text"]))>=2:
        wanted[norm(t["text"])].append(t)
sentences=table("sentences_detailed")
audio=table("sentences_with_audio")
users=table("user_languages")
assert sentences and audio and users
assert all(len(x)>=4 and x[0].isdigit() and x[1]=="cmn" for x in sentences)
native,user_stats=native_users(users)
audio,audio_rejected=audio_rows(audio)
print("TATOEBA_SCHEMA",json.dumps({"users":user_stats,"audioValid":len(audio),"audioRejected":audio_rejected},ensure_ascii=False),flush=True)
assert native and audio,"No valid native speaker or audio metadata; hold all"
matches={x[0]:x for x in sentences if norm(x[2]) in wanted and x[3] not in ("","\\N")}
candidates=collections.defaultdict(list);held=collections.Counter()
for sid,aid,user,lic,attr in audio:
    if sid not in matches:continue
    if user not in native:held["no_self_reported_native_level"]+=1;continue
    l=license(lic)
    if not l:held["unknown_or_restricted_license:"+lic]+=1;continue
    if attr not in ("","\\N"):
        u=urllib.parse.urlparse(attr)
        if u.scheme not in ("https","http") or not u.hostname:held["invalid_attribution_url"]+=1;continue
    else:attr="https://tatoeba.org/en/user/profile/"+urllib.parse.quote(user,safe="")
    s=norm(matches[sid][2])
    for t in wanted[s]:candidates[t["id"]].append((t,sid,aid,user,l,attr,matches[sid][3]))
print("TATOEBA_DISCOVERY",json.dumps({"sentences":len(sentences),"audioRows":len(audio),"nativeLevelUsers":len(native),"exactSentenceIds":len(matches),"eligibleTargets":len(candidates),"held":dict(held),"exports":exports},ensure_ascii=False),flush=True)
rows=[];used=set();rate=False
ordered=sorted(candidates,key=lambda id:(candidates[id][0][0]["route"]!="office",candidates[id][0][0]["kind"]!="example",id))
for id in ordered:
    if len(rows)>=48 or rate:break
    for t,sid,aid,user,l,attr,author in sorted(candidates[id],key=lambda x:int(x[2])):
        if aid in used:continue
        try:
            url="https://tatoeba.org/audio/download/"+aid
            b=get(url,2_000_000,{"tatoeba.org","audio.tatoeba.org"})
            if not b:raise ValueError("empty_audio")
            src=root/(id+".source");src.write_bytes(b);dst=root/(id+".mp3")
            subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(src),"-ac","1","-ar","24000","-b:a","64k",str(dst)],check=True)
            src.unlink()
            row={**t,"file":dst.name,"sha256":sha(dst.read_bytes()),"sourceSha256":sha(b),"sourceSha1":hashlib.sha1(b).hexdigest(),"sourceText":norm(t["text"]),"sourcePage":"https://tatoeba.org/en/sentences/show/"+sid,"sourceUrl":url,"sentenceId":sid,"audioId":aid,"artist":user,"sentenceAuthor":author,"attributionUrl":attr,"license":l[0],"licenseUrl":l[1],"nativeLevelSelfReported":True,"independentReview":False,"commercialApproved":False,"modification":"mono 24kHz 64kbps MP3 conversion only"}
            rows.append(row);used.add(aid)
            print("TATOEBA_STAGED",json.dumps({k:row[k] for k in ("id","audioId","license","sha256")}),flush=True);break
        except RateLimited as e:
            rate=True;print("TATOEBA_RATE_LIMIT",str(e),flush=True);break
        except Exception as e:
            held[str(e)[:150]]+=1
            print("TATOEBA_HELD",id,aid,str(e)[:150],flush=True)
            for ext in (".source",".mp3"):(root/(id+ext)).unlink(missing_ok=True)
(root/"manifest.json").write_text(json.dumps({"stage":"candidate-only","records":rows,"exports":exports,"eligibleTargets":len(candidates),"held":dict(held),"rateLimited":rate},ensure_ascii=False,indent=2),encoding="utf-8")
print("TATOEBA_COUNT",len(rows),flush=True)
