"""M03.2: specialist phone/tonal engine, exploratory only. OMPAL exposed upstream."""
import argparse, collections, hashlib, json, math, pathlib, subprocess, time
import rc3_m02_audio_qa as m02
import rc3_m031_data_recovery as recovery
from rc3_m03_acoustic_qa import metrics

VERSION="1.3.0"
DIMS=m02.DIMS
THRESHOLD=.5

def prob(x):
    if x is None:return None
    x=float(x)
    if not math.isfinite(x) or not 0<=x<=1:raise ValueError("invalid probability")
    return x

def worst(xs):
    return min(xs) if xs and all(x is not None for x in xs) else None

def map_units(ref,result,initials):
    # Verify identity and order; never infer boundaries from equal-duration slices.
    if len(ref.words)!=len(result.words):raise ValueError("word alignment mismatch")
    units=[]
    for rw,w in zip(ref.words,result.words):
        if rw.text!=w.text:raise ValueError("word text mismatch")
        a,b=rw.syllables;p0,p1=rw.phones
        if len(w.syllables)!=b-a or len(w.phones)!=p1-p0:raise ValueError("phone/syllable alignment mismatch")
        for rs,s in zip(ref.syllables[a:b],w.syllables):
            if rs.text!=s.text:raise ValueError("syllable text mismatch")
            lo,hi=rs.phones
            target=ref.phones[lo:hi];heard=w.phones[lo-p0:hi-p0]
            if not target or len(target)!=len(heard) or any(t.ipa!=h.ipa for t,h in zip(target,heard)):raise ValueError("phone identity mismatch")
            if not math.isfinite(s.start) or not math.isfinite(s.end) or not 0<=s.start<s.end:raise ValueError("invalid syllable timing")
            onset=int(target[0].ipa in initials and not target[0].is_nucleus)
            if len(target)<=onset:raise ValueError("missing final")
            units.append({"text":s.text,"start":s.start,"end":s.end,"expectedTone":s.tone_expected,"heardTone":s.tone_heard,
                "scores":{"tone":prob(s.tone_prob),"phoneme_consonant":prob(heard[0].prob) if onset else None,
                          "phoneme_vowel":worst([prob(p.prob) for p in heard[onset:]])},
                "hasInitial":bool(onset)})
    return units

def match_gold(row,units):
    # A gold unit must map exactly to one or more complete model syllables.
    # No forced one-character claim for erhua or other merged syllables.
    out=[];i=0
    for w in row["words"]:
        text="".join(w["text"]);buf="";part=[]
        while i<len(units) and len(buf)<len(text):
            part.append(units[i]);buf+=units[i]["text"];i+=1
        if buf!=text:raise ValueError("gold unit mapping mismatch")
        scores={}
        for d in DIMS:
            vals=[u["scores"][d] for u in part if d!="phoneme_consonant" or u["hasInitial"]]
            scores[d]=worst(vals)
        out.append({"text":text,"scores":scores,"labels":{d:int(w[d]==0) for d in DIMS},"syllables":part})
    if i!=len(units):raise ValueError("unmapped trailing syllables")
    return out

def summarize(rows):
    # Held/error rows are counted, not quietly accepted or dropped from coverage.
    out={}
    for d in DIMS:
        known=[(r["labels"][d],r["scores"].get(d)) for r in rows]
        scored=[(y,1-p) for y,p in known if p is not None]
        pos=sum(y for y,_ in known);neg=len(known)-pos
        q={"n":len(known),"scored":len(scored),"held":len(known)-len(scored),"errors":pos,"correct":neg}
        if scored:
            y,p=zip(*scored);m=metrics(y,p,THRESHOLD);q["conditionalMetrics"]=m
            q["conservativeRecall"]=m["trueError"]/pos if pos else None
            q["conservativeFalseAlarmRate"]=(m["falseAlarm"]+sum(y==0 and p is None for y,p in known))/neg if neg else None
        out[d]=q
    return out

def planned(src):
    # Fixed label-independent sample; OMPAL used in upstream calibration and earlier MIMI diagnostics.
    _,dev,test,_,_,audit=recovery.split(src)
    by=collections.defaultdict(list)
    for i,r in test:by[m02.speaker(i)].append((i,r))
    return [row for s in sorted(by) for row in sorted(by[s])[:4]],audit

def run(src):
    import pronunciada
    from pronunciada.text.zh import ZhG2P
    from pronunciada.reading.zh import INITIALS
    if pronunciada.__version__!=VERSION:raise ValueError("unexpected engine version")
    rev=subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if rev!=m02.REV or "Attribution 4.0 International" not in (src/"LICENSE").read_text():raise ValueError("unverified corpus")
    selected,audit=planned(src)
    scorer=pronunciada.Scorer("zh",threads=1)
    g2p=ZhG2P();initials=set(INITIALS.values())
    rows=[];sentences=[];held=[];hashes={}
    for i,r in selected:
        p=src/"wav"/m02.speaker(i)/(i+".wav")
        t=time.monotonic()
        try:
            hashes[i]=hashlib.sha256(p.read_bytes()).hexdigest()
            ref=g2p(r["text"]);ref.validate()
            result=scorer.score(str(p),r["text"],strictness=.5)
            units=map_units(ref,result,initials)
            if result.audio and result.audio.get("retry_recommended"):raise ValueError("audio quality hold")
            mapped=match_gold(r,units)
            rows.extend({"id":i,**u} for u in mapped)
            scores={d:worst([u["scores"][d] for u in mapped if d!="phoneme_consonant" or any(s["hasInitial"] for s in u["syllables"])]) for d in DIMS}
            sentences.append({"id":i,"labels":{d:int(any(w[d]==0 for w in r["words"])) for d in DIMS},"scores":scores,"seconds":round(time.monotonic()-t,3)})
        except (ValueError,TypeError,KeyError,IndexError,OSError,RuntimeError) as e:
            held.append({"id":i,"reason":str(e)[:250]})
            for w in r["words"]:rows.append({"id":i,"text":"".join(w["text"]),"labels":{d:int(w[d]==0) for d in DIMS},"scores":{}})
            sentences.append({"id":i,"labels":{d:int(any(w[d]==0 for w in r["words"])) for d in DIMS},"scores":{}})
    return {"stage":"exploratory-only","engine":"pronunciada "+VERSION,"sourceRevision":rev,"attribution":m02.ATTR,
        "upstreamExposure":"OMPAL used in upstream training/calibration/selection; not independent",
        "planned":len(selected),"scoredUtterances":len(selected)-len(held),"heldUtterances":held,
        "speakerCount":len({m02.speaker(i) for i,_ in selected}),"goldUnitMetrics":summarize(rows),
        "sentenceMetrics":summarize(sentences),"rows":rows,"sourceSha256":hashes,
        "limitations":["Model timing not gold alignment","Final includes glides and codas; gold label semantics may differ","No-initial units held for consonant dimension","No synthetic candidate evaluated","No new independent corpus"],
        "gateB":"LOCKED","independentApproved":0,"commercialApproved":0,"released":0,
        "status":"HOLD_EXTERNAL_VALIDATION_AND_LICENSE_REVIEW"}

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=pathlib.Path,required=True);p.add_argument("--out",type=pathlib.Path);p.add_argument("--plan-only",action="store_true");a=p.parse_args()
    if a.plan_only:
        rows,_=planned(a.source)
        print("\n".join(["/LICENSE","/README.md","/native_scores.json","/train/*_scores.json","/test/*_scores.json"]+["/wav/"+s+"/" for s in sorted({m02.speaker(i) for i,_ in rows})]));return
    if not a.out:p.error("--out required")
    r=run(a.source);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
    print("M032_QA_SUMMARY",json.dumps({k:v for k,v in r.items() if k not in ("rows","sourceSha256","heldUtterances")}),flush=True)
    print("M032_HOLDS",json.dumps(r["heldUtterances"][:10],ensure_ascii=False),flush=True)
if __name__=="__main__":main()
