"""FR-08A: first exact native candidate, no publication or approval."""
import pathlib,sys,json,urllib.request,urllib.parse,hashlib,subprocess,re,html
root=pathlib.Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=False)
def get(url,limit):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"MIMI-Audio-Research/1.0 (https://github.com/linhlinh101225-maker/mimi-learning)"}),timeout=45) as r:
        b=r.read(limit+1)
        assert len(b)<=limit
        return b
def sha(b):return hashlib.sha256(b).hexdigest()
target=next(t for t in json.loads(pathlib.Path("audio/qa-02g1-all-targets.json").read_text())["targets"] if t["id"]=="h1-007-word")
assert target["text"]=="好" and target["pinyin"]=="hǎo"
title="File:Zh-hǎo.ogg"
url="https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode({"action":"query","format":"json","formatversion":"2","titles":title,"prop":"imageinfo","iiprop":"url|sha1|size|mime|extmetadata","iiextmetadatalanguage":"en"})
pages=json.loads(get(url,1_000_000))["query"]["pages"]
assert len(pages)==1 and pages[0]["title"]==title
ii=pages[0]["imageinfo"][0];m=ii["extmetadata"]
val=lambda k:html.unescape(re.sub(r"<[^>]*>","",m.get(k,{}).get("value",""))).strip()
desc=val("ImageDescription");artist=val("Artist");license_url=val("LicenseUrl");credit=val("Credit")
assert "hǎo" in desc and "好" in desc and "Pekin" in desc and "Chinese" in desc,desc
assert "Wei Gao" in artist and "Vion Nicolas" in artist,artist
assert "Shtooka" in credit or "Shtooka" in desc,credit
assert val("LicenseShortName")=="CC BY 2.0 fr"
u=urllib.parse.urlparse(license_url)
assert u.scheme in ("http","https") and u.hostname=="creativecommons.org" and re.fullmatch(r"/licenses/by/2\.0/fr(?:/?|/deed[^/]*|/legalcode/?)",u.path)
assert val("Restrictions").lower() in ("","false","none")
assert ii["url"].startswith("https://upload.wikimedia.org/") and ii["size"]<=2_000_000
raw=get(ii["url"],2_000_000);assert len(raw)==ii["size"]
h=hashlib.sha1(raw).hexdigest();expected=ii["sha1"].lower()
assert (h==expected if re.fullmatch(r"[0-9a-f]{40}",expected) else int(h,16)==int(expected,36))
src=root/"source.ogg";src.write_bytes(raw);dst=root/(target["id"]+".mp3")
subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(src),"-map_metadata","-1","-ac","1","-ar","24000","-b:a","64k",str(dst)],check=True)
src.unlink()
entry={**target,"file":dst.name,"sha256":sha(dst.read_bytes()),"sourceSha256":sha(raw),"sourceSha1":h,"sourceTitle":title,"sourcePage":ii["descriptionurl"],"sourceUrl":ii["url"],"sourceDescription":desc,"artist":artist,"credit":credit,"license":"CC-BY-2.0-FR","licenseUrl":license_url,"source":"Shtooka Project / Wikimedia Commons","modification":"mono 24kHz 64kbps MP3 conversion","readingEvidence":"Explicit hǎo (好) native source description; not independent acoustic tone review","independentReview":False,"commercialApproved":False}
(root/"manifest.json").write_text(json.dumps({"schema":1,"stage":"candidate-only","records":[entry]},ensure_ascii=False,indent=2),encoding="utf-8")
print("FR08A_NATIVE_CANDIDATE",json.dumps(entry,ensure_ascii=False),flush=True)
