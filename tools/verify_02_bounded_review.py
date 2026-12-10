"""Validate actual independent review evidence for the current Vox bounded queue.
Private plan only. Does not approve, publish or replace the legacy Gate B verifier."""
import argparse, hashlib, json, pathlib, subprocess
def read(p): return json.loads(p.read_text(encoding="utf-8"))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok, msg):
    if not ok: raise ValueError(msg)
def main():
    p=argparse.ArgumentParser()
    for name in ("candidates","approvals","plan"):
        p.add_argument("--"+name,type=pathlib.Path,required=True)
    a=p.parse_args()
    repo=pathlib.Path(__file__).resolve().parents[1]
    for path in (a.candidates,a.approvals,a.plan):
        q=path.resolve()
        require(q!=repo and repo not in q.parents,"Private review files must stay outside repository")
    require(not a.plan.exists(),"Refusing to overwrite existing plan")
    targets=read(repo/"audio/qa-02g1-all-targets.json")["targets"]
    require(len(targets)==988 and len({t["id"] for t in targets})==988,"Unexpected target inventory")
    by={t["id"]:t for t in targets}
    queue=read(repo/"audio/qa-02-vox-review-queue.json")
    require(queue["sourceRun"]==48543860793,"Unexpected source run")
    eligible={r["id"]:r for r in queue["records"] if r["screenPassed"] and r["selected"]}
    require(len(eligible)==21,"Unexpected review queue")
    approvals=read(a.approvals)
    require(isinstance(approvals,list) and bool(approvals),"No actual review approvals")
    entries={}
    for item in approvals:
        id=item["id"]
        require(id in eligible and id not in entries,"Invalid or duplicate approval: "+id)
        r=eligible[id]; t=by[id]; s=r["selected"]
        require(r["text"]==t["text"] and r["pinyin"]==t["pinyin"],"Curriculum changed: "+id)
        require(item["sha256"]==s["sha256"],"Approval hash mismatch: "+id)
        require(item.get("pronunciationPassed") is True and item.get("rightsCleared") is True,"Missing review pass: "+id)
        for k in ("languageReviewer","languageEvidence","rightsReviewer","rightsEvidence","reviewDate"):
            require(isinstance(item.get(k),str) and bool(item[k].strip()),"Missing "+k+": "+id)
        root=a.candidates.resolve()
        f=(root/str(s["job"])/(id+".mp3")).resolve()
        require(root in f.parents and f.is_file() and sha(f)==s["sha256"],"Candidate file mismatch: "+id)
        meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","a:0","-show_entries","stream=codec_name,sample_rate,channels","-of","json",str(f)]))["streams"]
        require(meta==[{"codec_name":"mp3","sample_rate":"24000","channels":1}],"Invalid MP3 format: "+id)
        subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(f),"-f","null","-"],check=True)
        entries[id]={"text":t["text"],"pinyin":t["pinyin"],"sha256":s["sha256"],"sourceRun":queue["sourceRun"],"job":s["job"],"reviewEvidence":item}
    a.plan.write_text(json.dumps({"schema":1,"stage":"private review plan only","publication":"not performed","entries":entries},ensure_ascii=False,indent=2),encoding="utf-8")
    print("Verified documented review records:",len(entries),"; no publication")
if __name__=="__main__": main()
