"""M04: locked voice-D batch planning and isolated CPU production diagnostics. Never release."""
import argparse,collections,hashlib,json,pathlib,re,subprocess,tempfile
import numpy as np
import rc3_m01_audio_qa as m01
import rc3_m033_calibration as cal
import rc3_m035_hybrid_pilot as pilot
import rc3_m036_listening as prior

LOCK=m01.ROOT/"audio/qa-02-rc3-m04-voice-lock.json"
TARGETS=m01.ROOT/"audio/qa-02g1-all-targets.json"
BATCH=54
def digest_bytes(b):return hashlib.sha256(b).hexdigest()

def plan(targets):
    if len(targets)!=988 or len({t["id"] for t in targets})!=988:raise ValueError("curriculum inventory changed")
    groups=collections.defaultdict(list)
    for t in targets:
        if not t["id"] or not t["text"] or not isinstance(t["text"],str):raise ValueError("missing target")
        groups[t["route"],t["kind"]].append(t)
    if set(groups)!={(r,k) for r in ("h1","h2","office") for k in ("word","example","unit")}:raise ValueError("group mismatch")
    first=[]
    for key,rows in sorted(groups.items()):
        eligible=sorted((t for t in rows if t["id"] not in prior.PRIOR),key=lambda t:t["id"])
        if len(eligible)<6:raise ValueError("small group")
        first.extend(eligible[i*(len(eligible)-1)//5] for i in range(6))
    ids={t["id"] for t in first}
    rest=sorted((t for t in targets if t["id"] not in ids),key=lambda t:(t["route"],t["kind"],t["id"]))
    batches=[first]+[rest[i:i+BATCH] for i in range(0,len(rest),BATCH)]
    assert len(first)==54 and sum(map(len,batches))==988
    return batches

def verify_files(root,lock):
    for name,sha in lock["files"].items():
        p=root/name
        if not p.is_file() or pilot.digest(p)!=sha:raise ValueError("voice lock mismatch: "+name)

def engine(lock):
    import sherpa_onnx as so
    from importlib.metadata import version
    from huggingface_hub import snapshot_download
    if version("sherpa-onnx")!=lock["sherpa"]:raise ValueError("runtime version mismatch")
    root=pathlib.Path(snapshot_download(lock["repo"],revision=lock["revision"],allow_patterns=list(lock["files"])))
    verify_files(root,lock)
    vits=so.OfflineTtsVitsModelConfig(model=str(root/"model.onnx"),lexicon=str(root/"lexicon.txt"),tokens=str(root/"tokens.txt"),dict_dir=str(root/"dict"))
    conf=so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(vits=vits,provider="cpu",num_threads=2,debug=False),rule_fsts=",".join(str(root/n) for n in ("phone.fst","date.fst","number.fst")),max_num_sentences=1)
    if not conf.validate():raise ValueError("invalid locked TTS config")
    return so.OfflineTts(conf),{"licenseSha256":pilot.digest(root/"LICENSE"),"licenseNotice":(root/"LICENSE").read_text()[:4000],"modelCardSha256":pilot.digest(root/"README.md")}

def review(t,row):
    return {"targetId":t["id"],"text":t["text"],"curriculumPinyin":t.get("pinyin"),
        "sha256":row.get("sha256"),"reviewer":None,"qualifications":None,"independent":None,
        "referenceSurfacePinyin":None,"tone":None,"initial":None,"final":None,"sandhi":None,"naturalness":None,
        "rhythm":None,"transcriptMatch":None,"status":"PENDING"}

def release_state():
    return {"gateB":"LOCKED","independentApproved":0,"commercialApproved":0,"released":0,
        "independentCorpusStatus":"HOLD","rightsStatus":"HOLD_PENDING_FULL_RIGHTS_REVIEW",
        "thresholds":{"recallMin":.95,"falseAlarmMax":.10,"validated":False},"status":"HOLD"}

def run(out,index):
    import pronunciada,soundfile as sf
    from pronunciada.text.zh import ZhG2P
    from pronunciada.reading.zh import INITIALS
    if pronunciada.__version__!="1.3.0":raise ValueError("QA version mismatch")
    lock=json.loads(LOCK.read_text()); targets=json.loads(TARGETS.read_text())["targets"];batches=plan(targets)
    if not 0<=index<len(batches):raise ValueError("batch index outside manifest")
    out.mkdir(parents=True,exist_ok=True)
    manifest={"sourceSha256":pilot.digest(TARGETS),"lockSha256":pilot.digest(LOCK),"total":len(targets),"batchCount":len(batches),
        "batches":[{"index":i,"targets":[{"id":t["id"],"textSha256":digest_bytes(t["text"].encode()),"route":t["route"],"kind":t["kind"]} for t in b]} for i,b in enumerate(batches)],**release_state()}
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    tts,evidence=engine(lock);scorer=pronunciada.Scorer("zh",threads=1);g2p=ZhG2P();initials=set(INITIALS.values())
    rows=[];reviews=[]
    with tempfile.TemporaryDirectory(prefix="mimi-m04-") as tmp:
        root=pathlib.Path(tmp)
        for i,t in enumerate(batches[index]):
            row={"targetId":t["id"],"text":t["text"],"route":t["route"],"kind":t["kind"],"generated":False,"approved":False,"status":"HOLD"}
            try:
                a=tts.generate(t["text"],sid=lock["sid"],speed=lock["speed"])
                y=np.asarray(a.samples,dtype=np.float32)
                if not len(y) or not np.isfinite(y).all() or np.sqrt(np.mean(y*y))<.002:raise ValueError("invalid signal")
                wav=root/f"{i}.wav";mp3=root/f"{i}.mp3"
                sf.write(wav,y,a.sample_rate)
                subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(wav),"-ar",str(lock["sampleRate"]),"-ac",str(lock["channels"]),"-codec:a","libmp3lame","-b:a",lock["bitrate"],str(mp3)],check=True)
                subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(mp3),"-f","null","-"],check=True)
                row.update(pilot.screen(mp3,t,scorer,g2p,initials));row["generated"]=True
                row["mp3Bytes"]=mp3.stat().st_size
                row["referencePinyin"]=t.get("pinyin")
                row["prosodyReviewRequired"]=True
                row["contextReviewRequired"]=bool(row.get("contextFlags"))
                reviews.append(review(t,row))
            except Exception as exc:
                row["risk"]="HIGH";row["reasons"]=[type(exc).__name__+": "+str(exc)[:400]]
            rows.append(row)
    report={"stage":"locked-voice-isolated-batch","batch":index,"inventory":len(targets),"batchCount":len(batches),
        "planned":len(rows),"generated":sum(r["generated"] for r in rows),"diagnosed":sum("units" in r for r in rows),
        "riskCounts":dict(collections.Counter(r.get("risk","HIGH") for r in rows)),
        "groupCounts":dict(collections.Counter(r["route"]+"/"+r["kind"] for r in rows)),
        "contextFlagCounts":dict(collections.Counter(str(f) for r in rows for f in r.get("contextFlags",[]))),
        "held":len(rows),"reviewsCompleted":0,"reviewPackets":2*len(reviews),"audioRetained":0,"voiceLockVerified":True,
        "licenseEvidence":evidence,"limitations":["MP3 are temporary; no persistent private storage verified","No pronunciation corrections applied without verified reference","Context and prosody flags are diagnostic only","No independent experts or benchmark established"],**release_state(),"rows":rows}
    for k in (1,2):
        (out/f"reviewer-{k}.json").write_text(json.dumps(reviews,ensure_ascii=False,indent=2))
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,default=cal.json_scalar,allow_nan=False))
    print("M04_QA_SUMMARY",json.dumps({k:v for k,v in report.items() if k not in ("rows","licenseEvidence")},default=cal.json_scalar,allow_nan=False),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=pathlib.Path,required=True);p.add_argument("--batch",type=int,default=0);a=p.parse_args();run(a.out,a.batch)
