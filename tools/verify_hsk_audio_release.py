"""Validate a candidate batch against the curriculum and documented approvals.

Produces a release PLAN only. Never copies audio, modifies release.js or deploys.
An independent language reviewer and an authorized rights reviewer must supply
real, clip-specific evidence; this program does not verify their identities
or replace human review. All inputs/outputs stay outside the public repo,
except the existing public curriculum target manifest.
"""
import argparse
import hashlib
import json
import pathlib
import subprocess

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def load(p):
    return json.loads(p.read_text(encoding="utf-8"))

def nonempty(v):
    return isinstance(v,str) and bool(v.strip())

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--targets",type=pathlib.Path,required=True)
    p.add_argument("--candidates",type=pathlib.Path,required=True)
    p.add_argument("--approvals",type=pathlib.Path,required=True)
    p.add_argument("--plan",type=pathlib.Path,required=True)
    a=p.parse_args()
    repo=pathlib.Path(__file__).resolve().parents[1]
    for path in (a.candidates,a.approvals,a.plan):
        q=path.resolve()
        if q==repo or repo in q.parents:
            raise ValueError("Review files must stay outside public repository")
    manifest=load(a.targets)
    report=load(a.candidates/"candidate-report.json")
    assert report["target_hash"]==digest(a.targets), "Curriculum target hash changed"
    expected={t["id"]+"-"+v["id"]:(t,v) for t in manifest["targets"] for v in manifest["voices"]}
    assert len(expected)==1212
    approvals=load(a.approvals)
    assert isinstance(approvals,list) and approvals, "No documented approvals"
    bykey={}
    for row in report["records"]:
        key=row["id"]+"-"+row["voice"]
        if key in bykey:
            raise ValueError("Duplicate candidate: "+key)
        bykey[key]=row
    result={}
    for item in approvals:
        key=item["key"]
        assert key in expected and key not in result, key
        t,v=expected[key]
        r=bykey[key]
        assert r["status"]=="candidate" and r["text"]==t["text"]
        assert r["expectedPinyin"]==t["expectedPinyin"] and r["sid"]==v["sid"]
        assert item["sha256"]==r["sha256"]
        assert item["pronunciationPassed"] is True and item["rightsCleared"] is True
        for field in ("languageReviewer","languageEvidence","rightsReviewer","rightsEvidence","reviewDate"):
            assert nonempty(item.get(field)), (key,field)
        f=a.candidates/(key+".mp3")
        assert r["file"]==f.name and digest(f)==r["sha256"]
        probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(f)]))
        assert any(x["codec_name"]=="mp3" for x in probe["streams"])
        assert float(probe["format"]["duration"])>0.08
        subprocess.run(["ffmpeg","-v","error","-i",str(f),"-f","null","-"],check=True)
        result[key]={"text":t["text"],"pinyin":t["expectedPinyin"],"path":"audio/hsk/"+key+".mp3","sha256":r["sha256"],"reviewed":True,"rightsCleared":True}
    a.plan.write_text(json.dumps({"schema":1,"target_hash":report["target_hash"],"entries":result,"publication":"not performed"},ensure_ascii=False,indent=2),encoding="utf-8")
    print("Release plan validated:",len(result),"clips. No files published.")
if __name__=="__main__":
    main()
