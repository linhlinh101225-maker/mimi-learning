"""M03.4 research: contrast evidence + speaker-group cross-fitting. No release approval."""
import argparse, collections, hashlib, json, math, pathlib, subprocess
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import rc3_m02_audio_qa as m02
import rc3_m032_phone_engine as engine
import rc3_m033_calibration as cal
import rc3_m031_data_recovery as recovery

def split(src):
    _,_,_,dsp,tsp=m02.plan(src)
    _,_,prior,_,_,_=recovery.split(src)
    _,oldhold,_,_=cal.split(src)
    oldids={i for i,_ in prior+oldhold}
    devsp=set(dsp+tsp)
    pool={}; conflicts=set()
    for p in sorted(src.rglob("*_scores.json")):
        if p.name=="native_scores.json":continue
        for i,r in m02.load(p).items():
            if not i.startswith("002") or not m02.eligible(r):continue
            if i in pool and pool[i]!=r:conflicts.add(i)
            else:pool[i]=r
    for i in conflicts:pool.pop(i,None)
    dev=[];test=[];groups=collections.defaultdict(list)
    for i,r in sorted(pool.items()):groups[m02.speaker(i)].append((i,r))
    for s,rows in sorted(groups.items()):
        if s in devsp:dev.extend(rows)
        else:
            eligible=[(i,r) for i,r in rows if i not in oldids]
            if eligible:test.extend(eligible[k] for k in np.linspace(0,len(eligible)-1,min(4,len(eligible)),dtype=int))
    assert not {m02.speaker(i) for i,_ in dev}&{m02.speaker(i) for i,_ in test}
    assert not {i for i,_ in test}&oldids
    return dev,test,len(conflicts),len(oldids)

def number(x):
    try:
        x=float(x)
        return x if math.isfinite(x) else None
    except (TypeError,ValueError):return None

def aggregate(values):
    v=[x for x in values if x is not None]
    return [min(v),max(v),float(np.mean(v)),len(v)/len(values)] if v else [0.,0.,0.,0.]

def phone_features(result,wi,local,phones):
    probs=[];contrast=[];margins=[];dur=[]
    for offset,p in enumerate(phones):
        probs.append(engine.prob(p.prob))
        dur.append(number(p.end-p.start))
        try:
            c=result.contrast(wi,local+offset)
            contrast.append(engine.prob(c.get("prob")))
            margins.append(number(c.get("margin")))
        except (ValueError,IndexError,KeyError,RuntimeError,TypeError):
            contrast.append(None);margins.append(None)
    return aggregate(probs)+aggregate(contrast)+aggregate(margins)+aggregate(dur)+[len(phones)]

def features(ref,res,initials):
    units=engine.map_units(ref,res,initials)
    idx=0
    for wi,(rw,w) in enumerate(zip(ref.words,res.words)):
        a,b=rw.syllables;p0,_=rw.phones
        for rs,s in zip(ref.syllables[a:b],w.syllables):
            u=units[idx];idx+=1;lo,hi=rs.phones
            phones=w.phones[lo-p0:hi-p0];onset=int(u["hasInitial"])
            p=u["scores"]["tone"]
            heard=s.tone_heard;expected=s.tone_expected
            alternatives=set(rs.tone_alts or [])|{expected}
            tone=[p or 0.,float(heard in alternatives),float(heard is not None),float(s.end-s.start),
                  *[float(expected==k) for k in range(1,6)],*[float(heard==k) for k in range(1,6)]]
            u["features"]={"tone":tone if p is not None else None,
                "phoneme_consonant":phone_features(res,wi,lo-p0,phones[:1]) if onset and u["scores"]["phoneme_consonant"] is not None else None,
                "phoneme_vowel":phone_features(res,wi,lo-p0+onset,phones[onset:]) if u["scores"]["phoneme_vowel"] is not None else None}
    return units

def unit_vector(row,d):
    # Preserve HOLD on ambiguous mappings and unscored units.
    parts=row.get("syllables",[])
    if d=="phoneme_consonant":parts=[u for u in parts if u["hasInitial"]]
    xs=[u.get("features",{}).get(d) for u in parts]
    if not xs or any(x is None for x in xs):return None
    a=np.asarray(xs,dtype=float)
    if not np.isfinite(a).all():return None
    return np.r_[a.min(axis=0),a.max(axis=0),a.mean(axis=0),len(xs)]

def score(src,selected,scorer,g2p,initials):
    rows=[];held=[];hashes={}
    for i,r in selected:
        p=src/"wav"/m02.speaker(i)/(i+".wav")
        try:
            hashes[i]=hashlib.sha256(p.read_bytes()).hexdigest()
            ref=g2p(r["text"]);ref.validate()
            res=scorer.score(str(p),r["text"],strictness=.5)
            if res.audio and res.audio.get("retry_recommended"):raise ValueError("audio quality hold")
            mapped=engine.match_gold(r,features(ref,res,initials))
            rows.extend({"id":i,"speaker":m02.speaker(i),**u} for u in mapped)
        except (ValueError,TypeError,KeyError,IndexError,OSError,RuntimeError) as e:
            held.append({"id":i,"reason":str(e)[:250]})
            rows.extend({"id":i,"speaker":m02.speaker(i),"labels":{d:int(w[d]==0) for d in engine.DIMS},"scores":{}} for w in r["words"])
    return rows,held,hashes

def model():
    return make_pipeline(StandardScaler(),LogisticRegression(C=.3,class_weight="balanced",max_iter=1000,random_state=0))

def with_score(row,d,p):
    return {**row,"scores":{d:p}}

def fit_dimension(dev,test,d):
    dev=[r for r in dev if cal.applicable(r,d)]
    applicable=[r for r in test if cal.applicable(r,d)]
    na=[r for r in test if not cal.applicable(r,d)]
    base={"developmentUnits":len(dev),"developmentErrors":sum(r["labels"][d] for r in dev),
          "testUnits":len(applicable),"notApplicable":len(na),"notApplicableGoldErrors":sum(r["labels"][d] for r in na),
          "baselineApplicable":cal.stats(applicable,d,.5),"baselineAll":cal.stats(test,d,.5)}
    idx=[i for i,r in enumerate(dev) if unit_vector(r,d) is not None]
    if not idx:return {**base,"status":"HOLD_NO_FEATURES"}
    X=np.array([unit_vector(dev[i],d) for i in idx]);y=np.array([dev[i]["labels"][d] for i in idx])
    groups=np.array([dev[i]["speaker"] for i in idx])
    if len(set(groups))<4 or sum(y)<cal.MIN_ERROR or sum(y==0)<cal.MIN_CORRECT:return {**base,"status":"HOLD_INSUFFICIENT_DEVELOPMENT_SUPPORT","usableErrors":int(sum(y))}
    oof=np.full(len(idx),np.nan)
    for a,b in GroupKFold(n_splits=4).split(X,y,groups):
        if len(set(y[a]))<2:return {**base,"status":"HOLD_SINGLE_CLASS_FOLD"}
        clf=model().fit(X[a],y[a]);oof[b]=clf.predict_proba(X[b])[:,1]
    if not np.isfinite(oof).all():return {**base,"status":"HOLD_INCOMPLETE_OOF"}
    oofmap={i:float(1-p) for i,p in zip(idx,oof)}
    oofrows=[with_score(r,d,oofmap.get(i)) for i,r in enumerate(dev)]
    selection=cal.fit(oofrows,d)
    clf=model().fit(X,y)
    def predict(r):
        x=unit_vector(r,d)
        return None if x is None else float(1-clf.predict_proba(x[None,:])[0,1])
    scored=[with_score(r,d,predict(r)) for r in applicable]
    t=selection["threshold"]
    return {**base,"status":"DIAGNOSTIC_ONLY" if t is not None else "HOLD_NO_FEASIBLE_OOF_THRESHOLD",
            "oofCalibration":selection,"optimizedDefault":cal.stats(scored,d,.5),
            "optimizedFrozenThreshold":cal.stats(scored,d,t) if t is not None else None}

def run(src):
    import pronunciada
    from pronunciada.text.zh import ZhG2P
    from pronunciada.reading.zh import INITIALS
    if pronunciada.__version__!=engine.VERSION:raise ValueError("unexpected engine")
    rev=subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if rev!=m02.REV or "Attribution 4.0 International" not in (src/"LICENSE").read_text():raise ValueError("unverified corpus")
    dev,test,conflicts,excluded=split(src)
    scorer=pronunciada.Scorer("zh",threads=1);g2p=ZhG2P();initials=set(INITIALS.values())
    dr,dh,h1=score(src,dev,scorer,g2p,initials);tr,th,h2=score(src,test,scorer,g2p,initials)
    dims={d:fit_dimension(dr,tr,d) for d in engine.DIMS}
    return {"stage":"research-only","sourceRevision":rev,"attribution":m02.ATTR,"engine":engine.VERSION,
            "developmentRecordings":len(dev),"developmentSpeakers":len({m02.speaker(i) for i,_ in dev}),
            "developmentHeld":len(dh),"diagnosticRecordings":len(test),"diagnosticSpeakers":len({m02.speaker(i) for i,_ in test}),
            "diagnosticHeld":len(th),"conflictingIds":conflicts,"excludedPriorDiagnosticIds":excluded,
            "dimensions":dims,"sourceSha256":{**h1,**h2},"heldRecords":dh+th,
            "limitations":["OMPAL upstream exposure and overlapping texts/speakers from earlier diagnostics; not independent","Former M02 test speakers deliberately reassigned to development","No new candidate MP3 evaluated","Zero-onset insertion detection not solved; excluded errors reported separately"],
            "gateB":"LOCKED","independentApproved":0,"commercialApproved":0,"released":0,"status":"HOLD_INDEPENDENT_VALIDATION"}

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=pathlib.Path,required=True);p.add_argument("--out",type=pathlib.Path);p.add_argument("--plan-only",action="store_true");a=p.parse_args()
    if a.plan_only:
        dev,test,_,_=split(a.source)
        print("\n".join(["/LICENSE","/README.md","/native_scores.json","/train/*_scores.json","/test/*_scores.json"]+["/wav/"+s+"/" for s in sorted({m02.speaker(i) for i,_ in dev+test})]));return
    if not a.out:p.error("--out required")
    r=run(a.source);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(r,ensure_ascii=False,indent=2,default=cal.json_scalar,allow_nan=False)+"\n")
    print("M034_QA_SUMMARY",json.dumps({k:v for k,v in r.items() if k not in ("sourceSha256","heldRecords")},default=cal.json_scalar,allow_nan=False),flush=True)
if __name__=="__main__":main()
