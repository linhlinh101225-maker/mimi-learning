"""M03.3: calibration research, no automatic audio approval."""
import argparse, collections, hashlib, json, pathlib, re, subprocess
import numpy as np
import rc3_m02_audio_qa as m02
import rc3_m031_data_recovery as recovery
import rc3_m032_phone_engine as engine
import rc3_m01_audio_qa as m01
from rc3_m03_acoustic_qa import metrics

RECALL=.95
FPR=.10
MIN_ERROR=30
MIN_CORRECT=30

def split(src):
    ref,dev,oldtest,dsp,tsp=m02.plan(src)
    _,_,prior,_,_,_=recovery.split(src)
    used={i for i,_ in dev+oldtest+prior}
    speakers={m02.speaker(i) for i,_ in prior}
    pool={};conflicts=set()
    for p in sorted(src.rglob("*_scores.json")):
        if p.name=="native_scores.json":continue
        for i,r in m02.load(p).items():
            if not i.startswith("002") or i in used or not m02.eligible(r) or m02.speaker(i) not in speakers:continue
            if i in pool and pool[i]!=r:conflicts.add(i)
            else:pool[i]=r
    for i in conflicts:pool.pop(i,None)
    groups=collections.defaultdict(list)
    for i,r in sorted(pool.items()):groups[m02.speaker(i)].append((i,r))
    test=[row for s in sorted(groups) for row in groups[s][:6]]
    assert not {i for i,_ in test}&used
    assert not {m02.speaker(i) for i,_ in test}&set(dsp+tsp)
    return dev,test,len(used),len(conflicts)

def applicable(r,d):
    # Applicability comes from mapped reference, not the expert correctness label.
    if d!="phoneme_consonant":return True
    return not r.get("syllables") or any(s["hasInitial"] for s in r["syllables"])

def stats(rows,d,t):
    known=[(r["labels"][d],r["scores"].get(d)) for r in rows]
    scored=[(y,1-p) for y,p in known if p is not None]
    pos=sum(y for y,_ in known);neg=len(known)-pos
    tp=sum(y==1 and p>=t for y,p in scored);fp=sum(y==0 and p>=t for y,p in scored)
    held_pos=sum(y==1 and p is None for y,p in known);held_neg=sum(y==0 and p is None for y,p in known)
    return dict(n=len(known),errors=pos,correct=neg,scored=len(scored),held=held_pos+held_neg,
                detected=tp,missed=pos-tp,falseAlarm=fp,heldErrors=held_pos,heldCorrect=held_neg,
                recall=tp/pos if pos else None,conservativeFpr=(fp+held_neg)/neg if neg else None,
                observedFpr=fp/neg if neg else None,threshold=float(t))

def fit(rows,d):
    p=[1-r["scores"][d] for r in rows if r["scores"].get(d) is not None]
    if not p:return {"status":"HOLD_NO_SCORES","threshold":None}
    ts=np.unique(np.r_[0.,p,np.nextafter(1.,2.)])
    allm=[stats(rows,d,t) for t in ts]
    candidates=[m for m in allm if m["errors"]>=MIN_ERROR and m["correct"]>=MIN_CORRECT and m["recall"]>=RECALL and m["conservativeFpr"]<=FPR]
    if candidates:
        chosen=min(candidates,key=lambda m:(m["conservativeFpr"],-m["recall"],-m["threshold"]))
        return {"status":"DEV_TARGET_MET","threshold":chosen["threshold"],"development":chosen}
    safe=[m for m in allm if m["conservativeFpr"] is not None and m["conservativeFpr"]<=FPR and m["recall"] is not None]
    best=max(safe,key=lambda m:(m["recall"],-m["conservativeFpr"])) if safe else None
    return {"status":"HOLD_NO_FEASIBLE_OPERATING_POINT","threshold":None,"bestAtFprLimit":best,
            "developmentDefault":stats(rows,d,.5)}

def score_rows(src,selected,scorer,g2p,initials):
    rows=[];held=[];hashes={}
    for i,r in selected:
        p=src/"wav"/m02.speaker(i)/(i+".wav")
        try:
            hashes[i]=hashlib.sha256(p.read_bytes()).hexdigest()
            ref=g2p(r["text"]);ref.validate()
            res=scorer.score(str(p),r["text"],strictness=.5)
            if res.audio and res.audio.get("retry_recommended"):raise ValueError("audio quality hold")
            rows.extend({"id":i,**u} for u in engine.match_gold(r,engine.map_units(ref,res,initials)))
        except (ValueError,TypeError,KeyError,IndexError,OSError,RuntimeError) as e:
            held.append({"id":i,"reason":str(e)[:250]})
            rows.extend({"id":i,"labels":{d:int(w[d]==0) for d in engine.DIMS},"scores":{}} for w in r["words"])
    return rows,held,hashes

def candidate_screen(scorer,g2p,initials,cal):
    targets=m01.load(m01.ROOT/"audio/qa-02g1-all-targets.json")["targets"]
    reg=json.loads(re.search(r"Object\.freeze\(([\s\S]*)\);\s*$",(m01.ROOT/"audio/preview/registry-02g4c.js").read_text()).group(1))["entries"]
    rows=[]
    for t,r,p,py in m01.refs(targets,reg):
        row={"id":t["id"],"sha256":r["sha256"],"source":r["source"],"expectedTone":py[1],"status":"HOLD","approved":False}
        try:
            ref=g2p(t["text"]);ref.validate()
            res=scorer.score(str(p),t["text"],strictness=.5)
            units=engine.map_units(ref,res,initials)
            if len(units)!=1 or units[0]["expectedTone"]!=py[1]:raise ValueError("curriculum/model reading mismatch")
            if res.audio and res.audio.get("retry_recommended"):raise ValueError("audio quality hold")
            row["diagnostic"]=units[0]
            row["thresholdChecks"]={d:("NOT_APPLICABLE" if d=="phoneme_consonant" and not units[0]["hasInitial"] else
                "HOLD" if cal[d]["threshold"] is None or units[0]["scores"][d] is None else
                "FLAG" if 1-units[0]["scores"][d]>=cal[d]["threshold"] else "NO_FLAG") for d in engine.DIMS}
        except (ValueError,TypeError,KeyError,IndexError,OSError,RuntimeError) as e:row["reason"]=str(e)[:250]
        rows.append(row)
    return rows

def run(src):
    import pronunciada
    from pronunciada.text.zh import ZhG2P
    from pronunciada.reading.zh import INITIALS
    if pronunciada.__version__!=engine.VERSION:raise ValueError("unexpected engine version")
    rev=subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if rev!=m02.REV or "Attribution 4.0 International" not in (src/"LICENSE").read_text():raise ValueError("unverified corpus")
    dev,test,excluded,conflicts=split(src)
    scorer=pronunciada.Scorer("zh",threads=1);g2p=ZhG2P();initials=set(INITIALS.values())
    dr,dh,hash1=score_rows(src,dev,scorer,g2p,initials)
    # Freeze thresholds before scoring the diagnostic holdout.
    cal={d:fit([r for r in dr if applicable(r,d)],d) for d in engine.DIMS}
    tr,th,hash2=score_rows(src,test,scorer,g2p,initials)
    results={}
    for d in engine.DIMS:
        rr=[r for r in tr if applicable(r,d)];na=[r for r in tr if not applicable(r,d)]
        t=cal[d]["threshold"]
        results[d]={"calibration":cal[d],"allUnitsDefault":stats(tr,d,.5),"applicableDefault":stats(rr,d,.5),
            "notApplicable":len(na),"notApplicableGoldErrors":sum(r["labels"][d] for r in na),
            "calibratedHoldout":stats(rr,d,t) if t is not None else None}
    candidates=candidate_screen(scorer,g2p,initials,cal)
    return {"stage":"exploratory-only","attribution":m02.ATTR,"sourceRevision":rev,"engine":engine.VERSION,
        "developmentUtterances":len(dev),"developmentHeld":len(dh),"developmentSpeakers":len({m02.speaker(i) for i,_ in dev}),
        "newRecordings":len(test),"holdoutHeld":len(th),"holdoutSpeakers":len({m02.speaker(i) for i,_ in test}),
        "excludedPriorIds":excluded,"conflictingIds":conflicts,"dimensions":results,
        "candidateCount":len(candidates),"candidateScored":sum("diagnostic" in r for r in candidates),"candidateHeld":len(candidates),
        "candidateRows":candidates,"sourceSha256":{**hash1,**hash2},
        "independence":"HOLD: same OMPAL corpus, upstream exposure and previously evaluated speakers/texts; only recording IDs new to MIMI sampled benchmarks",
        "candidateLimitation":"Existing preview MP3 only, no independent expert labels and not newly generated",
        "gateB":"LOCKED","independentApproved":0,"commercialApproved":0,"released":0,
        "status":"HOLD_EXTERNAL_CORPUS_AND_EXPERT_CANDIDATE_VALIDATION"}

def json_scalar(value):
    if isinstance(value,np.generic):return value.item()
    raise TypeError("Unsupported report value: "+type(value).__name__)

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=pathlib.Path,required=True);p.add_argument("--out",type=pathlib.Path);p.add_argument("--plan-only",action="store_true");a=p.parse_args()
    if a.plan_only:
        dev,test,_,_=split(a.source)
        print("\n".join(["/LICENSE","/README.md","/native_scores.json","/train/*_scores.json","/test/*_scores.json"]+["/wav/"+s+"/" for s in sorted({m02.speaker(i) for i,_ in dev+test})]));return
    if not a.out:p.error("--out required")
    r=run(a.source);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(r,ensure_ascii=False,indent=2,default=json_scalar,allow_nan=False)+"\n")
    print("M033_QA_SUMMARY",json.dumps({k:v for k,v in r.items() if k not in ("candidateRows","sourceSha256")},default=json_scalar,allow_nan=False),flush=True)
if __name__=="__main__":main()
