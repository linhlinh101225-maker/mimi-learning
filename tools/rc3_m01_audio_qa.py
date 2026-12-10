"""M01 experimental acoustic screening. Never authorizes release.
Reference labels are existing curriculum labels, not independent human truth."""
import argparse,collections,hashlib,json,math,pathlib,re,subprocess,unicodedata
import numpy as np
import parselmouth
from pypinyin import pinyin,Style
ROOT=pathlib.Path(__file__).resolve().parents[1]
MARKS={"\u0304":1,"\u0301":2,"\u030c":3,"\u0300":4}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding="utf-8"))
def syllable(s):
    if not isinstance(s,str):return None
    s=unicodedata.normalize("NFD",s.lower().strip())
    tones=[MARKS[c] for c in s if c in MARKS]
    base=unicodedata.normalize("NFC","".join(c for c in s if c not in MARKS))
    if not re.fullmatch(r"[a-züê]+",base) or len(tones)!=1:return None
    return base,tones[0]
def han(s):return "".join(c for c in s if "\u3400"<=c<="\u9fff")
def text_flags(t):
    s=han(t["text"])
    # Dictionary readings are suggestions, not verified contextual pronunciations.
    readings=pinyin(s,style=Style.TONE3,heteronym=True,neutral_tone_with_five=True,errors="default")
    flags=[]
    if not t.get("pinyin"):flags.append("missing_curriculum_pinyin")
    if any(len(x)>1 for x in readings):flags.append("polyphone_context")
    if len(s)>1:
        if "一" in s or "不" in s:flags.append("yi_bu_context")
        if any(any(a.endswith("3") for a in x) and any(b.endswith("3") for b in y) for x,y in zip(readings,readings[1:])):flags.append("possible_third_tone_sandhi")
        if any(any(a.endswith("5") for a in x) for x in readings) or any(c in s for c in "吗呢吧了的着过们"):flags.append("possible_neutral_tone")
        flags.append("alignment_and_prosody_unverified")
    return {"id":t["id"],"flags":flags,"dictionaryOptions":readings,"contextCertified":False}
def read_audio(p):
    raw=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(p),"-ac","1","-ar","16000","-f","f32le","-"])
    x=np.frombuffer(raw,dtype="<f4").astype(np.float64)
    if not 1280<=len(x)<=16000*30 or not np.isfinite(x).all():raise ValueError("invalid waveform")
    return x
def pitch_features(x):
    if np.max(np.abs(x))<1e-5:return {"status":"hold","reason":"silence"}
    pitch=parselmouth.Sound(x,sampling_frequency=16000).to_pitch_ac(time_step=0.01,pitch_floor=60,pitch_ceiling=600)
    hz=pitch.selected_array["frequency"];times=pitch.xs();idx=np.flatnonzero((hz>0)&np.isfinite(hz))
    if len(idx)<12:return {"status":"hold","reason":"insufficient_voicing","voicedFrames":int(len(idx))}
    span=times[idx[-1]]-times[idx[0]]
    if span<0.11 or len(idx)/(idx[-1]-idx[0]+1)<0.70 or np.max(np.diff(times[idx]))>0.061:return {"status":"hold","reason":"fragmented_voicing","voicedFrames":int(len(idx))}
    st=12*np.log2(hz[idx]/np.median(hz[idx]))
    if np.max(np.abs(np.diff(st)))>8:return {"status":"hold","reason":"possible_octave_jump","voicedFrames":int(len(idx))}
    # Equal time bins, not equal voiced-frame bins. No interpolation over gaps.
    pos=(times[idx]-times[idx[0]])/span
    bins=[]
    for i in range(5):
        m=(pos>=i/5)&((pos<(i+1)/5) if i<4 else (pos<=1))
        if np.sum(m)<2:return {"status":"hold","reason":"sparse_pitch_bin"}
        bins.append(float(np.median(st[m])))
    return {"status":"measured","voicedFrames":int(len(idx)),"voicedSpanSec":round(float(span),3),"medianHz":round(float(np.median(hz[idx])),2),"binsSemitones":[round(v,3) for v in bins]}
def classify(b):
    # Predeclared conservative shape heuristics. Not a trained tone classifier.
    a=np.asarray(b,dtype=float)
    if a.shape!=(5,) or not np.isfinite(a).all():return None
    delta=a[-1]-a[0];lo=int(np.argmin(a));hi=int(np.argmax(a));hits=[]
    if np.ptp(a)<=2.5 and abs(delta)<=1.8:hits.append(1)
    if delta>=2.5 and lo<=1 and a[-1]>=max(a)-1.0:hits.append(2)
    if 1<=lo<=3 and a[0]-a[lo]>=1.5 and a[-1]-a[lo]>=1.5:hits.append(3)
    if delta<=-3.5 and hi<=1 and a[-1]<=min(a)+1.0:hits.append(4)
    return hits[0] if len(hits)==1 else None
def mfcc(x):
    # 25ms frames, 10ms hop, 26 mel bands, 12 cepstra excluding energy.
    x=np.asarray(x,dtype=float)
    if len(x)<400:return None
    frames=np.lib.stride_tricks.sliding_window_view(x,400)[::160].copy()
    energy=np.sqrt(np.mean(frames*frames,axis=1))
    if np.max(energy)<1e-5:return None
    active=np.flatnonzero(energy>=np.max(energy)*0.035)
    if len(active)<5:return None
    frames=frames[active[0]:active[-1]+1]
    if len(frames)>200:return None
    frames[:,1:]-=0.97*frames[:,:-1].copy()
    spec=np.abs(np.fft.rfft(frames*np.hanning(400),n=512))**2
    mel=lambda f:2595*np.log10(1+f/700)
    hz=lambda m:700*(10**(m/2595)-1)
    edges=hz(np.linspace(mel(80),mel(7600),28))
    freq=np.fft.rfftfreq(512,1/16000)
    filters=np.stack([np.maximum(0,np.minimum((freq-a)/(b-a),(c-freq)/(c-b))) for a,b,c in zip(edges,edges[1:],edges[2:])],axis=1)
    log=np.log(np.maximum(spec@filters,1e-10))
    dct=np.cos(np.pi/26*(np.arange(26)[:,None]+0.5)*np.arange(1,13)[None,:])
    c=log@dct
    # Remove utterance-level offset only; this is not phoneme recognition.
    c-=np.mean(c,axis=0)
    scale=np.sqrt(np.mean(c*c))
    return c/max(float(scale),1e-6)
def dtw(a,b):
    d=np.sqrt(np.mean((a[:,None,:]-b[None,:,:])**2,axis=2))
    n,m=d.shape;cost=np.full((n+1,m+1),np.inf);cost[0,0]=0
    for i in range(1,n+1):
        for j in range(1,m+1):
            cost[i,j]=d[i-1,j-1]+min(cost[i-1,j],cost[i,j-1],cost[i-1,j-1])
    return float(cost[n,m]/(n+m))
def refs(targets,reg):
    seen=set();out=[]
    for t in targets:
        py=syllable(t.get("pinyin"))
        if t["kind"]!="word" or len(t["text"])!=1 or len(han(t["text"]))!=1 or not py:continue
        for r in reg.get(t["id"],[]):
            if r["sha256"] in seen:continue
            f=(ROOT/r["path"]).resolve()
            if not f.is_relative_to(ROOT/"audio/preview") or digest(f)!=r["sha256"] or r["text"]!=t["text"] or r["pinyin"]!=t["pinyin"]:raise ValueError("reference binding mismatch "+t["id"])
            seen.add(r["sha256"]);out.append((t,r,f,py))
    return out
def analyze(x,py):
    pf=pitch_features(x);pred=classify(pf["binsSemitones"]) if pf["status"]=="measured" else None
    return {"pitch":pf,"predictedShapeTone":pred,"expectedTone":py[1] if py else None,"shapeScreen":("consistent" if pred==py[1] else "mismatch") if pred and py else "hold","toneCertified":False,"phonemeCertified":False,"independentReview":False,"commercialApproved":False}
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--out",type=pathlib.Path,required=True);ap.add_argument("--candidates",type=pathlib.Path);args=ap.parse_args()
    targets=load(ROOT/"audio/qa-02g1-all-targets.json")["targets"]
    reg=json.loads(re.search(r"Object\.freeze\(([\s\S]*)\);\s*$",(ROOT/"audio/preview/registry-02g4c.js").read_text()).group(1))["entries"]
    assert len(targets)==988 and len(reg)==231
    rows=[];features={}
    for t,r,f,py in refs(targets,reg):
        x=read_audio(f);a=analyze(x,py);sha=r["sha256"];features[sha]=mfcc(x)
        rows.append({"id":t["id"],"text":t["text"],"pinyin":t["pinyin"],"base":py[0],"source":r["source"],"sha256":sha,**a})
    # Same waveform, three deliberately wrong tone labels. Not real mispronounced speech.
    confusion={str(i):collections.Counter() for i in range(1,5)}
    for r in rows:confusion[str(r["expectedTone"])][str(r["predictedShapeTone"]) if r["predictedShapeTone"] else "hold"]+=1
    matched=sum(r["shapeScreen"]=="consistent" for r in rows);mismatch=sum(r["shapeScreen"]=="mismatch" for r in rows);held=len(rows)-matched-mismatch
    wrong_accepted=sum(r["predictedShapeTone"] is not None and r["predictedShapeTone"]!=r["expectedTone"] for r in rows)
    # Leave-one-recording-out, only queries with an actual other recording of same base.
    comparisons=[]
    for r in rows:
        f=features[r["sha256"]]
        if f is None:continue
        pool=[q for q in rows if q["sha256"]!=r["sha256"] and features[q["sha256"]] is not None]
        if not any(q["base"]==r["base"] for q in pool):continue
        scores=sorted((dtw(f,features[q["sha256"]]),q["sha256"],q["base"]) for q in pool)
        rank=next(i+1 for i,v in enumerate(scores) if v[2]==r["base"])
        comparisons.append({"id":r["id"],"sha256":r["sha256"],"expectedBase":r["base"],"nearestBase":scores[0][2],"sameBaseRank":rank,"pool":len(scores),"nearestDistance":round(scores[0][0],4)})
    flags=[text_flags(t) for t in targets]
    summary={"referenceClips":len(rows),"labelConsistent":matched,"labelMismatch":mismatch,"abstained":held,"wrongLabelTrials":3*len(rows),"wrongLabelAccepted":wrong_accepted,"wrongLabelNotAccepted":3*len(rows)-wrong_accepted,"sameBaseQueries":len(comparisons),"sameBaseTop1":sum(x["sameBaseRank"]==1 for x in comparisons),"inventoryTargets":len(flags),"flagCounts":dict(collections.Counter(f for r in flags for f in r["flags"])),"independentApproved":0,"commercialApproved":0,"released":0}
    report={"stage":"experimental-diagnostic-only","referenceLabels":"existing screened learning-preview labels; not human gold standard","thresholds":"fixed heuristic v1; no fitting","summary":summary,"confusion":confusion,"referenceRows":rows,"segmentalComparisons":comparisons,"textInventory":flags}
    if args.candidates:
        # Private candidate use only. No audio copied or released. Existing dual-ASR result mandatory.
        root=args.candidates.resolve();manifest=load(root/"manifest.json");qc=load(root/"pilot-qc.json")
        assert manifest["stage"]=="candidate-only" and qc["stage"]=="diagnostic-only"
        ts={t["id"]:t for t in targets};qmap={q["id"]:q for q in qc["records"]};rs=manifest["records"]
        assert len(rs)==len(qmap)==len({r["id"] for r in rs})
        results=[]
        for r in rs:
            t=ts[r["id"]];q=qmap[r["id"]];f=root/(r["id"]+".mp3")
            assert r["file"]==f.name and digest(f)==r["sha256"]==q["sha256"] and r["text"]==q["text"]==t["text"] and q["pinyin"]==t["pinyin"]
            py=syllable(t.get("pinyin")) if len(t["text"])==1 and len(han(t["text"]))==1 else None
            results.append({"id":t["id"],"sha256":r["sha256"],"priorScreenPassed":q["technicalPassed"] is True and q["exactVotes"]==2 and q["screenPassed"] is True,**analyze(read_audio(f),py),"textFlags":text_flags(t)["flags"],"releaseEligible":False})
        report["candidateDiagnostics"]=results
    args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("M01_QA_SUMMARY",json.dumps(summary,ensure_ascii=False),flush=True)
    print("M01_TONE_CONFUSION",json.dumps(confusion),flush=True)
if __name__=="__main__":main()
