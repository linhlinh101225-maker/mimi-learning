"""M03.5: isolated real TTS pilot plus hybrid acoustic diagnostics; never release."""
import argparse, collections, hashlib, json, os, pathlib, re, subprocess, tempfile, unicodedata
import numpy as np
import rc3_m01_audio_qa as m01
import rc3_m02_audio_qa as m02
import rc3_m032_phone_engine as engine
import rc3_m034_optimization as opt
import rc3_m033_calibration as cal

REPO="hexgrad/Kokoro-82M-v1.1-zh"
WEIGHTS="kokoro-v1_1-zh.pth"
WEIGHT_SHA="b1d8410fa44dfb5c15471fd6c4225ea6b4e9ac7fa03c98e8bea47a9928476e2b"
VOICE="zf_001"

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def pilot(targets):
    # Fixed, deterministic curriculum coverage, independent of predicted scores.
    out=[]
    for route in ("h1","h2"):
        for kind in ("word","example"):
            rows=[t for t in targets if t["route"]==route and t["kind"]==kind
                  and 1<=len(m01.han(t["text"]))<=18 and re.fullmatch(r"[\u3400-\u9fff，。！？、；：,.!?\s]+",t["text"])]
            if len(rows)<3:raise ValueError("insufficient curriculum targets")
            out.extend(rows[i] for i in (0,len(rows)//2,len(rows)-1))
    if len({t["id"] for t in out})!=12:raise ValueError("duplicate pilot target")
    return out

def risk(reasons, flags):
    if reasons:return "HIGH"
    if flags:return "CONTEXT_REVIEW"
    return "REVIEW_REQUIRED"

def review_packet(t,sha):
    return {"targetId":t["id"],"text":t["text"],"curriculumPinyin":t.get("pinyin"),"sha256":sha,
            "reviewer1":None,"reviewer2":None,"reviewedAt":None,"referenceReading":None,
            "tone":None,"initial":None,"final":None,"naturalness":None,"licenseVerified":False,
            "status":"HOLD_EXTERNAL_REVIEW"}

def screen(p,t,scorer,g2p,initials):
    row={"targetId":t["id"],"text":t["text"],"sha256":digest(p),"status":"HOLD","approved":False,
         "reasons":[],"contextFlags":m01.text_flags(t)["flags"]}
    reasons=row["reasons"]
    try:
        x=m01.read_audio(p)
        row["durationSeconds"]=len(x)/16000
        row["rms"]=float(np.sqrt(np.mean(x*x)));row["clippedFraction"]=float(np.mean(np.abs(x)>=.999))
        if row["rms"]<.002:reasons.append("low signal")
        if row["clippedFraction"]>.001:reasons.append("clipping")
        ref=g2p(t["text"]);ref.validate()
        res=scorer.score(str(p),t["text"],strictness=.5)
        if res.audio and res.audio.get("retry_recommended"):reasons.append("model audio quality hold")
        units=opt.features(ref,res,initials)
        row["units"]=units
        py=m01.syllable(t.get("pinyin"))
        if len(m01.han(t["text"]))==1 and py:
            row["pitchShapeTone"]=m02.contour_v2(x)
            row["curriculumTone"]=py[1]
            if row["pitchShapeTone"] is None:reasons.append("pitch evidence unavailable")
            elif row["pitchShapeTone"]!=py[1]:reasons.append("pitch shape disagreement")
            if len(units)!=1 or units[0]["expectedTone"]!=py[1]:reasons.append("curriculum/model tone disagreement")
        for u in units:
            for d,v in u["scores"].items():
                if d=="phoneme_consonant" and not u["hasInitial"]:continue
                if v is None:reasons.append(d+" missing")
                elif v<.5:reasons.append(d+" diagnostic flag")
    except (ValueError,TypeError,KeyError,IndexError,OSError,RuntimeError,subprocess.CalledProcessError) as e:
        reasons.append(str(e)[:250])
    row["risk"]=risk(reasons,row["contextFlags"])
    row["independentReview"]=review_packet(t,row["sha256"])
    return row

def run(out):
    import torch, pronunciada
    from kokoro import KModel,KPipeline
    from huggingface_hub import HfApi,hf_hub_download
    from pronunciada.text.zh import ZhG2P
    from pronunciada.reading.zh import INITIALS
    import soundfile as sf
    torch.set_num_threads(2);torch.manual_seed(0)
    if pronunciada.__version__!=engine.VERSION:raise ValueError("unexpected QA version")
    info=HfApi().model_info(REPO)
    rev=info.sha
    if not re.fullmatch(r"[a-f0-9]{40}",rev or ""):raise ValueError("unresolved generator revision")
    if not info.card_data or info.card_data.license!="apache-2.0":raise ValueError("model card license not confirmed")
    def fetch(name):return pathlib.Path(hf_hub_download(REPO,name,revision=rev))
    config,weights,voice,card=[fetch(n) for n in ("config.json",WEIGHTS,"voices/"+VOICE+".pt","README.md")]
    if digest(weights)!=WEIGHT_SHA:raise ValueError("generator checkpoint hash mismatch")
    model=KModel(repo_id=REPO,config=str(config),model=str(weights)).to("cpu").eval()
    pipe=KPipeline(lang_code="z",repo_id=REPO,model=model,device="cpu")
    scorer=pronunciada.Scorer("zh",threads=1);g2p=ZhG2P();initials=set(INITIALS.values())
    targets=m01.load(m01.ROOT/"audio/qa-02g1-all-targets.json")["targets"]
    rows=[]
    # Temporary files are deleted even if evaluation fails. No MP3 artifacts on public repo.
    with tempfile.TemporaryDirectory(prefix="mimi-m035-") as tmp:
        root=pathlib.Path(tmp)
        for k,t in enumerate(pilot(targets)):
            try:
                chunks=list(pipe(t["text"],voice=str(voice),speed=1.0))
                if not chunks or any(c[2] is None for c in chunks):raise ValueError("no real speech generated")
                y=np.concatenate([np.asarray(c[2],dtype=np.float32).reshape(-1) for c in chunks])
                if not len(y) or not np.isfinite(y).all() or np.sqrt(np.mean(y*y))<.002:raise ValueError("invalid generated waveform")
                wav=root/f"{k}.wav";mp3=root/f"{k}.mp3"
                sf.write(wav,y,24000)
                subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(wav),"-codec:a","libmp3lame","-b:a","96k",str(mp3)],check=True)
                row=screen(mp3,t,scorer,g2p,initials);row["generated"]=True
                rows.append(row)
            except (ValueError,TypeError,KeyError,IndexError,OSError,RuntimeError,subprocess.CalledProcessError) as e:
                rows.append({"targetId":t["id"],"text":t["text"],"generated":False,"status":"HOLD","risk":"HIGH","reasons":[str(e)[:250]],"approved":False})
    report={"stage":"isolated-pilot-only","generator":REPO,"revision":rev,"voice":VOICE,
       "generatorFiles":{str(n):digest(p) for n,p in zip(("config","weights","voice","card"),(config,weights,voice,card))},
       "licenseClaim":"Apache-2.0 model card; output and full dependency rights not independently certified",
       "planned":len(rows),"generated":sum(r["generated"] for r in rows),"diagnosed":sum("units" in r for r in rows),
       "riskCounts":dict(collections.Counter(r["risk"] for r in rows)),"held":len(rows),
       "rows":rows,"independentCorpusStatus":"HOLD: no verified independent expert-labeled corpus",
       "reviewStatus":"HOLD: blank review packets, no reviewer identity or expert labels",
       "thresholds":{"recallMin":.95,"falseAlarmMax":.10,"validated":False},
       "limitations":["M03.4 contrast features used as diagnostics, not a calibrated classifier","Pitch shape heuristic for single syllable only","No real reviewer completed","Temporary MP3 deleted; only report retained, no reproducibility guarantee for exact bytes"],
       "gateB":"LOCKED","independentApproved":0,"commercialApproved":0,"released":0,"status":"HOLD_INDEPENDENT_REVIEW"}
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,ensure_ascii=False,indent=2,default=cal.json_scalar,allow_nan=False)+"\n")
    print("M035_QA_SUMMARY",json.dumps({k:v for k,v in report.items() if k!="rows"},default=cal.json_scalar,allow_nan=False),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=pathlib.Path,required=True);a=p.parse_args();run(a.out)
