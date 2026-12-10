"""M02 acoustic research only. OMPAL CC BY 4.0; no release authority."""
import argparse,collections,hashlib,json,pathlib,re,subprocess
import numpy as np
import parselmouth
from scipy.spatial.distance import cdist
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score,confusion_matrix
from rc3_m01_audio_qa import ROOT,load,refs,read_audio,pitch_features,classify,text_flags
REV="98df343ab6e0b1523c45720f8bcec512e689e35b"
ATTR="OMPAL, Hsieh, Chi, Wang, Yeh, Liu, Chiang (Interspeech 2025), CC BY 4.0, DOI 10.21437/Interspeech.2025-983; https://github.com/phantomhsieh/OMPAL-corpus"
DIMS=("tone","phoneme_consonant","phoneme_vowel")
def speaker(i):
    if not re.fullmatch(r"00[12]\d{5}",i):raise ValueError("unexpected ID "+i)
    return "SPEAKER"+i[1:6]
def eligible(row):
    words=row["words"]
    return bool(words) and "".join("".join(w["text"]) for w in words)==row["text"] and all(w[d] in (0,1) for w in words for d in DIMS)
def plan(src):
    native=load(src/"native_scores.json");train=load(src/"train/train_1_scores.json");test=load(src/"test/test_1_scores.json")
    ref={r["text"]:i for i,r in native.items() if eligible(r) and all(w[d]==1 for w in r["words"] for d in DIMS)}
    def usable(data):return [(i,r) for i,r in sorted(data.items()) if i.startswith("002") and eligible(r) and r["text"] in ref]
    testrows=usable(test);testsp={speaker(i) for i,r in testrows}
    trainrows=usable(train);trainsp=sorted({speaker(i) for i,r in trainrows}-testsp)[:8]
    assert len(trainsp)==8 and len(testsp)==4 and not set(trainsp)&testsp
    chosen=[]
    for s in trainsp:
        # evenly spaced IDs, not selected by correctness labels
        group=[(i,r) for i,r in trainrows if speaker(i)==s]
        chosen.extend(group[k] for k in np.linspace(0,len(group)-1,min(20,len(group)),dtype=int))
    return ref,chosen,testrows,trainsp,sorted(testsp)
def contour_v2(x):
    # Two pitch ranges, same frozen shape rules. Both must be measurable
    # and agree; a single usable range is deliberately held, not accepted.
    def measure(floor,ceil):
        p=parselmouth.Sound(x,sampling_frequency=16000).to_pitch_ac(time_step=.01,pitch_floor=floor,pitch_ceiling=ceil)
        h=p.selected_array["frequency"];t=p.xs();idx=np.flatnonzero((h>0)&np.isfinite(h))
        if len(idx)<12:return None
        span=t[idx[-1]]-t[idx[0]]
        if span<.11 or len(idx)/(idx[-1]-idx[0]+1)<.70 or np.max(np.diff(t[idx]))>.061:return None
        st=12*np.log2(h[idx]/np.median(h[idx]))
        if np.max(np.abs(np.diff(st)))>8:return None
        pos=(t[idx]-t[idx[0]])/span
        bins=[float(np.median(st[(pos>=i/5)&((pos<(i+1)/5) if i<4 else (pos<=1))])) if np.sum((pos>=i/5)&((pos<(i+1)/5) if i<4 else (pos<=1)))>=2 else np.nan for i in range(5)]
        if not np.isfinite(bins).all():return None
        return bins
    if np.max(np.abs(x))<1e-5:return None
    a,b=measure(60,600),measure(75,500)
    if a is None or b is None:return None
    if np.max(np.abs(np.asarray(a)-b))>2.5:return None
    # Relative-pitch shape templates, frozen before external evaluation.
    # No neutral tone or sentence certification.
    v=(np.asarray(a)+b)/2;v-=np.mean(v)
    templates=np.array([[0,0,0,0,0],[-3,-2,-1,1,3],[1,-1,-3,-1,1],[3,2,0,-2,-4]],float)
    templates-=templates.mean(axis=1,keepdims=True)
    dist=np.sqrt(np.mean((templates-v)**2,axis=1));order=np.argsort(dist)
    if dist[order[0]]>1.8 or dist[order[1]]-dist[order[0]]<.65:return None
    return int(order[0]+1)
def mono():
    targets=load(ROOT/"audio/qa-02g1-all-targets.json")["targets"]
    reg=json.loads(re.search(r"Object\.freeze\(([\s\S]*)\);\s*$",(ROOT/"audio/preview/registry-02g4c.js").read_text()).group(1))["entries"]
    rows=[]
    for t,r,f,py in refs(targets,reg):
        x=read_audio(f);p=pitch_features(x);a=classify(p["binsSemitones"]) if p["status"]=="measured" else None;b=contour_v2(x)
        rows.append({"id":t["id"],"sha256":r["sha256"],"expected":py[1],"m01":a,"m02":b})
    def summ(k):
        return {"consistent":sum(r[k]==r["expected"] for r in rows),"mismatch":sum(r[k] is not None and r[k]!=r["expected"] for r in rows),"hold":sum(r[k] is None for r in rows)}
    return {"n":len(rows),"m01":summ("m01"),"m02":summ("m02"),"rows":rows}
def frames(x):
    # 25 ms analysis / 20 ms hop, retaining temporal spectral structure.
    f=np.lib.stride_tricks.sliding_window_view(x,400)[::320].copy()
    energy=np.sqrt(np.mean(f*f,axis=1));active=np.flatnonzero(energy>=max(np.max(energy)*.035,1e-5))
    if len(active)<8:raise ValueError("insufficient active speech")
    start,end=int(active[0]),int(active[-1])+1
    f=f[start:end];energy=energy[start:end]
    if len(f)>800:raise ValueError("utterance too long")
    f[:,1:]-=.97*f[:,:-1].copy()
    spec=np.abs(np.fft.rfft(f*np.hanning(400),n=512))**2
    mel=lambda h:2595*np.log10(1+h/700)
    hz=lambda m:700*(10**(m/2595)-1)
    edges=hz(np.linspace(mel(80),mel(7600),28));freq=np.fft.rfftfreq(512,1/16000)
    filters=np.stack([np.maximum(0,np.minimum((freq-a)/(b-a),(c-freq)/(c-b))) for a,b,c in zip(edges,edges[1:],edges[2:])],axis=1)
    log=np.log(np.maximum(spec@filters,1e-10))
    dct=np.cos(np.pi/26*(np.arange(26)[:,None]+.5)*np.arange(1,14)[None,:])
    c=log@dct;c-=c.mean(axis=0);c/=max(float(np.sqrt(np.mean(c*c))),1e-6)
    p=parselmouth.Sound(x,sampling_frequency=16000).to_pitch_ac(time_step=.01,pitch_floor=60,pitch_ceiling=600)
    ph=p.selected_array["frequency"];pt=p.xs();times=(np.arange(start,end)*320+200)/16000
    near=np.clip(np.searchsorted(pt,times),0,len(pt)-1);prev=np.maximum(near-1,0);near=np.where(abs(pt[prev]-times)<abs(pt[near]-times),prev,near)
    h=ph[near];v=(h>0)&(abs(pt[near]-times)<=.015)
    if np.sum(v)<8:raise ValueError("insufficient voiced frames")
    pitch=np.zeros(len(h));pitch[v]=12*np.log2(h[v]/np.median(h[v]))
    return c,pitch,v
def align(a,b):
    d=cdist(a,b,"euclidean")/np.sqrt(a.shape[1]);n,m=d.shape
    cost=np.full((n+1,m+1),np.inf);cost[0,0]=0
    prev=np.zeros((n,m),np.uint8)
    for i in range(1,n+1):
        for j in range(1,m+1):
            k=int(np.argmin((cost[i-1,j-1],cost[i-1,j]+.15,cost[i,j-1]+.15)))
            cost[i,j]=d[i-1,j-1]+(cost[i-1,j-1],cost[i-1,j]+.15,cost[i,j-1]+.15)[k];prev[i-1,j-1]=k
    i,j=n,m;path=[]
    while i>0 and j>0:
        path.append((i-1,j-1));k=prev[i-1,j-1]
        if k==0:i-=1;j-=1
        elif k==1:i-=1
        else:j-=1
    if i or j:raise ValueError("incomplete alignment")
    return np.asarray(path[::-1]),d
def pair_features(a,b):
    ac,ap,av=a;bc,bp,bv=b;path,d=align(ac,bc);i,j=path.T
    both=av[i]&bv[j]
    if np.sum(both)<8 or np.mean(both)<.2:raise ValueError("insufficient aligned voicing")
    pd=np.abs(ap[i[both]]-bp[j[both]]);sd=d[i,j]
    # Sentence-level proxies only, no true phoneme boundaries.
    return [float(np.mean(pd)),float(np.quantile(pd,.9)),float(np.mean(av[i]!=bv[j])),float(np.mean(sd)),float(np.quantile(sd,.9)),float(abs(np.log(len(ac)/len(bc)))),float(len(path)/max(len(ac),len(bc)))]
def metrics(y,p):
    y=np.asarray(y);p=np.asarray(p);pred=(p>=.5).astype(int)
    tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    ratio=lambda a,b: round(float(a/b),6) if b else None
    return {"n":len(y),"actualError":int(y.sum()),"actualCorrect":int(len(y)-y.sum()),"auc":round(float(roc_auc_score(y,p)),4) if len(set(y))==2 else None,"trueError":int(tp),"missedError":int(fn),"falseAlarm":int(fp),"trueCorrect":int(tn),"errorRecall":ratio(tp,tp+fn),"falseAlarmRate":ratio(fp,fp+tn),"accuracy":ratio(tp+tn,len(y)),"errorPrecision":ratio(tp,tp+fp),"threshold":0.5}
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=pathlib.Path,required=True);p.add_argument("--out",type=pathlib.Path);p.add_argument("--plan-only",action="store_true");a=p.parse_args()
    src=a.source
    assert subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()==REV
    assert "Attribution 4.0 International" in (src/"LICENSE").read_text()
    ref,train,test,trsp,tesp=plan(src)
    if a.plan_only:
        print("\n".join(["/LICENSE","/README.md","/native_scores.json","/train/train_1_scores.json","/test/test_1_scores.json"]+["/wav/"+s+"/" for s in sorted(set(trsp+tesp+[speaker(i) for i in ref.values()]))]));return
    cache={};hashes={}
    def get(i):
        if i not in cache:
            f=src/"wav"/speaker(i)/(i+".wav")
            hashes[i]=hashlib.sha256(f.read_bytes()).hexdigest();cache[i]=frames(read_audio(f))
        return cache[i]
    def dataset(rows):
        out=[];held=[]
        for i,r in rows:
            rid=ref[r["text"]]
            try:
                x=pair_features(get(rid),get(i))
            except (FileNotFoundError, subprocess.CalledProcessError) as e:
                held.append({"id":i,"referenceId":rid,"reason":"audio_missing_or_decode_failed","detail":type(e).__name__});continue
            except ValueError as e:
                held.append({"id":i,"referenceId":rid,"reason":str(e)});continue
            flags=text_flags({"id":i,"text":r["text"],"pinyin":None})["flags"]
            out.append({"id":i,"speaker":speaker(i),"referenceId":rid,"x":x,"labels":{d:int(any(w[d]==0 for w in r["words"])) for d in DIMS},"contextRisk":any(k in flags for k in ("possible_third_tone_sandhi","yi_bu_context","possible_neutral_tone"))})
        return out,held
    tr,th=dataset(train);te,eh=dataset(test)
    assert len(tr)>=80 and len(te)>=80 and not {r["speaker"] for r in tr}&{r["speaker"] for r in te}
    X=np.asarray([r["x"] for r in tr]);Z=np.asarray([r["x"] for r in te])
    results={}
    for d in DIMS:
        y=[r["labels"][d] for r in tr];z=[r["labels"][d] for r in te]
        if len(set(y))!=2 or len(set(z))!=2:raise ValueError("missing label class "+d)
        model=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=1000,random_state=0,class_weight="balanced"))
        model.fit(X,y);pred=model.predict_proba(Z)[:,1]
        base=Z[:,0] if d=="tone" else Z[:,3]
        risk=[i for i,r in enumerate(te) if r["contextRisk"]]
        results[d]={"baselineType":"single_feature_proxy_not_full_M01","baselineAuc":round(float(roc_auc_score(z,base)),4),"upgraded":metrics(z,pred),"contextRiskSubset":metrics(np.asarray(z)[risk],pred[risk]) if risk else None}
        for r,prediction in zip(te,pred):r.setdefault("diagnosticScores",{})[d]=round(float(prediction),6)
    m=mono()
    summary={"trainPlanned":len(train),"trainEvaluated":len(tr),"trainHeld":len(th),"testPlanned":len(test),"testEvaluated":len(te),"testHeld":len(eh),"trainSpeakers":len(trsp),"testSpeakers":len(tesp),"referenceFilesUsed":sum(i.startswith("001") for i in hashes),"contextRiskTest":sum(r["contextRisk"] for r in te),"mono":{"n":m["n"],"m01":m["m01"],"m02":m["m02"]},"dimensions":results,"independentApproved":0,"commercialApproved":0,"released":0}
    report={"stage":"diagnostic-only","attribution":ATTR,"sourceRevision":REV,"summary":summary,"trainSpeakerIds":trsp,"testSpeakerIds":tesp,"sourceSha256":hashes,"trainHeld":th,"testHeld":eh,"testRows":te,"mono":m,"limitations":["Sentence any-error labels, not per-phoneme alignment","Same native texts may appear in train/test; learner speakers disjoint","Native references are corpus reference speakers, not disjoint from reference pool","No synthetic audio evaluated","Context subset is not sandhi-specific gold labels","M01 corpus reused for mono comparison, not independent","No publication or certification"]}
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print("M02_QA_SUMMARY",json.dumps(summary,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
