"""M04.2: three-target only diagnostic recovery. No audio release or automatic pronunciation pass."""
import argparse,collections,io,json,pathlib,subprocess,tempfile,zipfile
import numpy as np
import rc3_m04_melo_batch as batch
import rc3_m041_recovery as prev
import rc3_m035_hybrid_pilot as pilot
import rc3_m033_calibration as cal
import rc3_m036_listening as crypto
SOURCE=batch.m01.ROOT/"audio/qa-02-rc3-m042-targets.json"
IDS={"unit-h1-024","h1-181-word","h2-073-word"}

def selected(source,inventory):
    targets=source["targets"]
    if len(targets)!=3 or {t["id"] for t in targets}!=IDS:raise ValueError("scope violation")
    by_id={t["id"]:t for t in inventory}
    for t in targets:
        if by_id[t["id"]]["text"]!=t["text"]:raise ValueError("curriculum mismatch")
    return [(t,by_id[t["id"]]) for t in targets]

def variants(text):
    return [text,text,text+"。",text+"！"]

def signal_evidence(row,old):
    rms=row.get("rms");clipped=row.get("clippedFraction")
    if rms is None or clipped is None:return {"status":"UNAVAILABLE"}
    return {"status":"MEASURED_ONLY","rmsRatio":rms/old["rms"],
            "rmsChangeDb":float(20*np.log10(max(rms,1e-12)/old["rms"])),
            "clippedFraction":clipped,"durationRatio":row["durationSeconds"]/old["durationSeconds"],
            "modelQualityHold":"model audio quality hold" in row.get("reasons",[]),
            "pronunciationStatus":"UNRESOLVED"}

def review_state(row):
    return {"signalStatus":"MEASURED" if row.get("signal",{}).get("status")=="MEASURED_ONLY" else "HOLD",
            "pronunciationStatus":"UNRESOLVED_NO_INDEPENDENT_LABEL",
            "falseAlarmStatus":"UNRESOLVED_NO_INDEPENDENT_LABEL","approved":False,"status":"HOLD"}

def run(out):
    import pronunciada,soundfile as sf
    from pronunciada.text.zh import ZhG2P
    from pronunciada.reading.zh import INITIALS
    if pronunciada.__version__!="1.3.0":raise ValueError("QA version mismatch")
    source=json.loads(SOURCE.read_text());lock=json.loads(batch.LOCK.read_text())
    targets=selected(source,json.loads(batch.TARGETS.read_text())["targets"])
    tts,evidence=batch.engine(lock);scorer=pronunciada.Scorer("zh",threads=1);g2p=ZhG2P();initials=set(INITIALS.values())
    rows=[];files={}
    with tempfile.TemporaryDirectory(prefix="mimi-m042-") as tmp:
        root=pathlib.Path(tmp)
        for old,t in targets:
            for i,text in enumerate(variants(t["text"])):
                cid=t["id"]+"-C"+str(i+1);r={"candidateId":cid,"targetId":t["id"],"text":t["text"],"synthesisInput":text,"punctuationOnly":text!=t["text"],"priorSha256":old["sha256"],"generated":False}
                try:
                    a=tts.generate(text,sid=lock["sid"],speed=lock["speed"])
                    y=np.asarray(a.samples,dtype=np.float32)
                    if not y.size or not np.isfinite(y).all() or np.sqrt(np.mean(y*y))<.002:raise ValueError("invalid signal")
                    wav=root/(cid+".wav");mp3=root/(cid+".mp3");sf.write(wav,y,a.sample_rate)
                    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(wav),"-ar",str(lock["sampleRate"]),"-ac",str(lock["channels"]),"-codec:a","libmp3lame","-b:a",lock["bitrate"],str(mp3)],check=True,capture_output=True,timeout=30)
                    subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(mp3),"-f","null","-"],check=True,capture_output=True,timeout=30)
                    data=mp3.read_bytes()
                    try:r.update(pilot.screen(mp3,t,scorer,g2p,initials))
                    except Exception as e:r.update({"reasons":["diagnostic exception: "+str(e)[:300]]})
                    r.update({"generated":True,"sha256":batch.digest_bytes(data),"signal":signal_evidence(r,old)})
                    files[cid]=data
                except Exception as e:r["reasons"]=[type(e).__name__+": "+str(e)[:300]]
                r["categories"]=prev.classify(r.get("reasons",[]),r.get("contextFlags",[]),r["generated"],"units" in r)
                r.update(review_state(r));rows.append(r)
    out.mkdir(parents=True,exist_ok=True)
    # Preserve new candidates separately under the original public key. No key recovery claimed.
    ready=[r for r in rows if r["generated"]]
    if set(files)!={r["candidateId"] for r in ready}:raise ValueError("inventory mismatch")
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,"w",zipfile.ZIP_DEFLATED) as z:
        for r in ready:
            data=files[r["candidateId"]]
            if batch.digest_bytes(data)!=r["sha256"]:raise ValueError("hash mismatch")
            z.writestr("audio/"+r["candidateId"]+".mp3",data)
        z.writestr("rows.json",json.dumps(rows,ensure_ascii=False,default=cal.json_scalar,allow_nan=False))
        for i in (1,2):
            forms=[dict(batch.review({"id":r["targetId"],"text":r["text"]},r),candidateId=r["candidateId"]) for r in ready]
            z.writestr(f"reviewer-{i}.json",json.dumps(forms,ensure_ascii=False,default=cal.json_scalar,allow_nan=False))
    vault=out/"delta-encrypted.json";vault.write_text(json.dumps(crypto.encrypt_package(stream.getvalue())))
    summary=[]
    for old,t in targets:
        rr=[r for r in ready if r["targetId"]==old["id"]]
        measured=[r for r in rr if r["signal"]["status"]=="MEASURED_ONLY"]
        summary.append({"targetId":old["id"],"text":old["text"],"originalRms":old["rms"],"generated":len(rr),
                        "candidates":[{"id":r["candidateId"],"input":r["synthesisInput"],"rms":r["rms"],"duration":r["durationSeconds"],"signal":r["signal"],"categories":r["categories"]} for r in measured],
                        "replacementApproved":False})
    report={"stage":"three-target-signal-diagnostic-only","source":source,"targetCount":3,"plannedCandidates":12,"generated":len(ready),"diagnosed":sum("units" in r for r in ready),"unaffectedTargetsNotSynthesized":51,"originalArchiveModified":False,"originalVaultDecryption":"HOLD_KEY_UNAVAILABLE","deltaVaultSha256":pilot.digest(vault),"deltaVaultCount":len(ready),"deltaKeyCustody":"HOLD_ORIGINAL_KEY_UNAVAILABLE","confirmedPronunciationErrors":0,"confirmedFalseAlarms":0,"independentLabels":0,"replacementApproved":0,"voiceLockVerified":True,"targetSummary":summary,**batch.release_state(),"rows":rows}
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,default=cal.json_scalar,allow_nan=False))
    print("M042_QA_SUMMARY",json.dumps({k:v for k,v in report.items() if k not in ("rows","source")},ensure_ascii=False,default=cal.json_scalar,allow_nan=False),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=pathlib.Path,required=True);run(p.parse_args().out)
