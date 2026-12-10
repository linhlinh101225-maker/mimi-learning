"""RC3-M03 research benchmark. Never grants publication or commercial approval."""
import argparse, hashlib, json, pathlib, subprocess
import numpy as np
from sklearn.model_selection import GroupKFold
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
import rc3_m02_audio_qa as m02

RECALL=.95
FPR=.10
MIN_ERRORS=30
MIN_CORRECT=30
MIN_SPEAKERS=4

def model():
    return make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=1000,random_state=0,class_weight="balanced"))

def metrics(y,p,t):
    y=np.asarray(y); p=np.asarray(p); pred=p>=t
    tp=int(np.sum(pred&(y==1))); fn=int(np.sum(~pred&(y==1)))
    fp=int(np.sum(pred&(y==0))); tn=int(np.sum(~pred&(y==0)))
    return dict(n=len(y),threshold=float(t),trueError=tp,missedError=fn,falseAlarm=fp,trueCorrect=tn,
                errorRecall=tp/(tp+fn) if tp+fn else None,falseAlarmRate=fp/(fp+tn) if fp+tn else None,
                auc=float(roc_auc_score(y,p)) if len(set(y))==2 else None)

def threshold(y,p):
    # Only out-of-fold development predictions may enter this function.
    choices=[metrics(y,p,t) for t in np.unique(np.r_[0.,p,1.])]
    feasible=[m for m in choices if m["errorRecall"] is not None and m["errorRecall"]>=RECALL and m["falseAlarmRate"] is not None]
    if not feasible: return None
    return min(feasible,key=lambda m:(m["falseAlarmRate"],-m["errorRecall"],-m["threshold"]))

def features(a,b):
    base=m02.pair_features(a,b)
    ac,ap,av=a; bc,bp,bv=b
    path,_=m02.align(ac,bc); i,j=path.T
    valid=av[i]&bv[j]; delta=np.abs(ap[i]-bp[j])
    # Local time-window proxies, not phoneme boundaries.
    local=[float(np.mean(delta[k])) for part in np.array_split(np.arange(len(path)),5)
           if len(k:=part[valid[part]])>=3]
    if not local: raise ValueError("insufficient_local_voicing")
    v=valid[1:]&valid[:-1]&(np.diff(i)>0)&(np.diff(j)>0)
    slopes=np.abs(np.diff(ap[i])-np.diff(bp[j]))[v]
    return base+[max(local),float(np.std(local)),float(np.mean(delta[valid]>3)),
                 float(np.mean(delta[valid]>6)),float(np.mean(slopes)) if len(slopes) else 0.,float(len(slopes))/len(path)]

def split(src):
    ref,dev,oldtest,dsp,tsp=m02.plan(src)
    excluded_speakers=set(dsp+tsp)
    excluded_texts={r["text"] for _,r in dev+oldtest}
    pool={}; conflicts=set(); files=[]
    for path in sorted(src.rglob("*_scores.json")):
        if path.name=="native_scores.json": continue
        files.append(str(path.relative_to(src)))
        for i,r in m02.load(path).items():
            if not i.startswith("002") or not m02.eligible(r) or r["text"] not in ref or m02.speaker(i) in excluded_speakers: continue
            if i in pool and pool[i]!=r: conflicts.add(i)
            else: pool[i]=r
    for i in conflicts: pool.pop(i,None)
    strict=[(i,r) for i,r in sorted(pool.items()) if r["text"] not in excluded_texts]
    # Freeze a label-independent sample from unseen speakers; no old M02 test speakers.
    selected=[]
    for speaker in sorted({m02.speaker(i) for i in pool}):
        rows=[(i,r) for i,r in sorted(pool.items()) if m02.speaker(i)==speaker]
        selected.extend(rows[k] for k in np.linspace(0,len(rows)-1,min(12,len(rows)),dtype=int))
    audit={"metadataFiles":files,"conflictingIdsExcluded":sorted(conflicts),
           "eligibleNewSpeakerRows":len(pool),"eligibleNewSpeakers":len({m02.speaker(i) for i in pool}),
           "strictEligibleRows":len(strict),"strictEligibleSpeakers":len({m02.speaker(i) for i,_ in strict}),
           "selectedRows":len(selected),"selectedSpeakers":len({m02.speaker(i) for i,_ in selected}),
           "selectedTextOverlap":len({r["text"] for _,r in selected}&excluded_texts),
           "selectedIds":[i for i,_ in selected]}
    return ref,dev,selected,excluded_speakers,excluded_texts,audit

def run(src):
    rev=subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if rev!=m02.REV or "Attribution 4.0 International" not in (src/"LICENSE").read_text():
        raise ValueError("unverified source revision or license")
    ref,dev,test,excluded_speakers,excluded_texts,audit=split(src)
    result={"stage":"speaker-disjoint-diagnostic-only","strictIndependentStatus":"HOLD_PENDING_SEPARATE_CORPUS","dataAudit":audit,"sourceRevision":rev,"attribution":m02.ATTR,
            "plannedDevelopment":len(dev),"plannedNewSpeakerTest":len(test),
            "newTestSpeakers":len({m02.speaker(i) for i,_ in test}),
            "excludedM02Speakers":sorted(excluded_speakers),"excludedM02TextCount":len(excluded_texts),
            "gateB":"LOCKED","independentApproved":0,"commercialApproved":0,"released":0}
    cache={}; hashes={}
    def get(i):
        if i not in cache:
            f=src/"wav"/m02.speaker(i)/(i+".wav")
            hashes[i]=hashlib.sha256(f.read_bytes()).hexdigest()
            cache[i]=m02.frames(m02.read_audio(f))
        return cache[i]
    def build(rows):
        usable=[]; held=[]
        for i,r in rows:
            rid=ref[r["text"]]
            try: x=features(get(rid),get(i))
            except (ValueError,FileNotFoundError,subprocess.CalledProcessError) as e:
                held.append({"id":i,"reason":type(e).__name__+": "+str(e)}); continue
            usable.append({"id":i,"speaker":m02.speaker(i),"text":r["text"],"x":x,"labels":{d:int(any(w[d]==0 for w in r["words"])) for d in m02.DIMS}})
        return usable,held
    tr,th=build(dev); te,eh=build(test)
    result.update(developmentEvaluated=len(tr),testEvaluated=len(te),developmentHeld=th,testHeld=eh,sourceSha256=hashes,dimensions={})
    if {r["speaker"] for r in te}&excluded_speakers: raise ValueError("split leakage")
    if len({r["speaker"] for r in tr})<4 or len({r["speaker"] for r in te})<MIN_SPEAKERS:
        result["status"]="BLOCKED_INSUFFICIENT_NEW_SPEAKERS"; return result
    X=np.array([r["x"] for r in tr]); Z=np.array([r["x"] for r in te]); groups=[r["speaker"] for r in tr]
    for d in m02.DIMS:
        y=np.array([r["labels"][d] for r in tr]); z=np.array([r["labels"][d] for r in te])
        if len(set(y))<2 or sum(z)<MIN_ERRORS or sum(z==0)<MIN_CORRECT:
            result["dimensions"][d]={"status":"HOLD_INSUFFICIENT_LABEL_SUPPORT","errors":int(sum(z)),"correct":int(sum(z==0))}; continue
        oof=np.full(len(y),np.nan)
        for a,b in GroupKFold(n_splits=4).split(X,y,groups):
            if len(set(y[a]))<2: break
            clf=model(); clf.fit(X[a],y[a]); oof[b]=clf.predict_proba(X[b])[:,1]
        if not np.isfinite(oof).all():
            result["dimensions"][d]={"status":"HOLD_CALIBRATION"}; continue
        cal=threshold(y,oof)
        if cal is None:
            result["dimensions"][d]={"status":"HOLD_THRESHOLD"}; continue
        clf=model(); clf.fit(X,y)
        baseline=model(); baseline.fit(X[:,:7],y)
        observed=metrics(z,clf.predict_proba(Z)[:,1],cal["threshold"])
        old=metrics(z,baseline.predict_proba(Z[:,:7])[:,1],.5)
        result["dimensions"][d]={"developmentCalibration":cal,"freshM02FeatureBaseline":old,"freshM03":observed,
            "status":"DIAGNOSTIC_TARGET_MET" if observed["errorRecall"]>=RECALL and observed["falseAlarmRate"]<=FPR else "HOLD_TARGET_NOT_MET"}
    result["status"]="SPEAKER_DIAGNOSTIC_COMPLETE_STRICT_HOLD"
    result["testSpeakerIds"]=sorted({r["speaker"] for r in te})
    result["testRows"]=[{"id":r["id"],"speaker":r["speaker"],"labels":r["labels"]} for r in te]
    return result

def main():
    p=argparse.ArgumentParser(); p.add_argument("--source",type=pathlib.Path,required=True);p.add_argument("--out",type=pathlib.Path);p.add_argument("--plan-only",action="store_true");a=p.parse_args()
    if a.plan_only:
        ref,dev,test,_,_,_=split(a.source)
        paths=["/LICENSE","/README.md","/native_scores.json","/train/*_scores.json","/test/*_scores.json"]
        speakers={m02.speaker(i) for i,_ in dev+test}|{m02.speaker(ref[r["text"]]) for _,r in dev+test}
        print("\n".join(paths+["/wav/"+s+"/" for s in sorted(speakers)]));return
    if a.out is None:p.error("--out required")
    r=run(a.source);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
    print("M031_DATA_AUDIT",json.dumps({k:v for k,v in r["dataAudit"].items() if k!="selectedIds"}),flush=True)
    print("M031_QA_SUMMARY",json.dumps({k:v for k,v in r.items() if k not in ("sourceSha256","developmentHeld","testHeld","dataAudit")}),flush=True)
if __name__=="__main__":main()
