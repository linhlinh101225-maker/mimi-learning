"""M04.4: resumeable private archive handoff; never publish audio or approve pronunciation."""
import argparse,collections,io,json,pathlib,re,subprocess,tempfile,zipfile
import numpy as np
import rc3_m04_melo_batch as batch
import rc3_m035_hybrid_pilot as pilot
import rc3_m033_calibration as cal
import rc3_m036_listening as prior
PUBLIC=batch.m01.ROOT/'audio/qa-02-rc3-m044-public.pem'
KEY_FINGERPRINT='2c417990b2c98d565f3915cae7edf2a67fcf2f6f392bba5e0c1c4cec8a914e6f'
LEDGER=batch.m01.ROOT/'audio/qa-02-rc3-m044-ledger.json'

def pending(targets,ledger):
    stored=ledger['verifiedTargets']
    ids=[t['id'] for t in targets]
    if len(set(ids))!=len(ids):raise ValueError('duplicate target IDs')
    for k,v in stored.items():
        if not re.fullmatch(r'[a-f0-9]{64}',v):raise ValueError('invalid ledger SHA')
    return [t for t in targets if t['id'] not in stored]


def candidates(text):
    # Repeat exact input, then punctuation-only variants for a single Han character.
    # No extra spoken words, no audio splicing, no alternative model/voice.
    result=[text,text]
    if re.fullmatch(r"[\u3400-\u9fff]",text):result.extend([text+"。",text+"！",text+"，"])
    return result

def classify(reasons,context,generated,diagnosed):
    categories=set()
    if not generated:categories.add("PRODUCTION_FAILURE")
    if generated and not diagnosed:categories.add("DIAGNOSTIC_UNAVAILABLE")
    for r in reasons:
        if r=="tone diagnostic flag" or "pitch" in r or "tone disagreement" in r:categories.add("TONE_REVIEW")
        elif "phoneme_consonant" in r:categories.add("INITIAL_REVIEW")
        elif "phoneme_vowel" in r:categories.add("FINAL_REVIEW")
        elif any(k in r for k in ("signal","clipping","audio quality","decode")):categories.add("SIGNAL_REVIEW")
        else:categories.add("OTHER_REVIEW")
    if context:categories.add("CONTEXT_REVIEW")
    return sorted(categories or {"EXPERT_REVIEW_REQUIRED"})

def recover(tts,t,lock,root):
    import soundfile as sf
    attempts=[]
    for i,text in enumerate(candidates(t["text"])):
        wav=root/"attempt.wav";mp3=root/"attempt.mp3"
        wav.unlink(missing_ok=True);mp3.unlink(missing_ok=True)
        a={"number":i+1,"input":text,"punctuationOnly":text!=t["text"],"success":False}
        try:
            audio=tts.generate(text,sid=lock["sid"],speed=lock["speed"])
            y=np.asarray(audio.samples,dtype=np.float32)
            a["samples"]=int(y.size);a["rms"]=float(np.sqrt(np.mean(y*y))) if y.size and np.isfinite(y).all() else None
            if a["rms"] is None or a["rms"]<.002:raise ValueError("invalid signal")
            sf.write(wav,y,audio.sample_rate)
            subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(wav),"-ar",str(lock["sampleRate"]),"-ac",str(lock["channels"]),"-codec:a","libmp3lame","-b:a",lock["bitrate"],str(mp3)],check=True,capture_output=True,timeout=30)
            subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(mp3),"-f","null","-"],check=True,capture_output=True,timeout=30)
            a["success"]=True;attempts.append(a)
            return mp3,attempts
        except Exception as e:
            a["error"]=type(e).__name__+": "+str(e)[:300];attempts.append(a)
    return None,attempts

def pack(rows,files,reviews,manifest):
    ready=[r for r in rows if r["generated"]]
    if set(files)!={r["targetId"] for r in ready}:raise ValueError("vault inventory mismatch")
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w",zipfile.ZIP_DEFLATED) as z:
        for r in ready:
            payload=files[r["targetId"]]
            if batch.digest_bytes(payload)!=r["sha256"]:raise ValueError("vault hash mismatch")
            z.writestr("audio/"+r["targetId"]+".mp3",payload)
        z.writestr("manifest.json",json.dumps(manifest,ensure_ascii=False,default=cal.json_scalar,allow_nan=False))
        z.writestr("rows.json",json.dumps(rows,ensure_ascii=False,default=cal.json_scalar,allow_nan=False))
        for k in (1,2):z.writestr(f"reviewer-{k}.json",json.dumps(reviews,ensure_ascii=False,default=cal.json_scalar,allow_nan=False))
    pub=PUBLIC.read_bytes()
    if batch.digest_bytes(pub)!=KEY_FINGERPRINT:raise ValueError('public key fingerprint mismatch')
    return prior.encrypt_package(b.getvalue(),public_key=pub)

def run(out,index):
    import pronunciada
    from pronunciada.text.zh import ZhG2P
    from pronunciada.reading.zh import INITIALS
    if pronunciada.__version__!="1.3.0":raise ValueError("QA version mismatch")
    lock=json.loads(batch.LOCK.read_text());targets=json.loads(batch.TARGETS.read_text())["targets"];batches=batch.plan(targets)
    if not 0<=index<len(batches):raise ValueError("invalid batch")
    out.mkdir(parents=True,exist_ok=True)
    ledger=json.loads(LEDGER.read_text()); selected=pending(batches[index],ledger)
    manifest={"sourceSha256":pilot.digest(batch.TARGETS),"lockSha256":pilot.digest(batch.LOCK),"batch":index,"targets":[{"id":t["id"],"textSha256":batch.digest_bytes(t["text"].encode())} for t in selected],"publicKeyFingerprint":KEY_FINGERPRINT,"skippedVerified":len(batches[index])-len(selected),**batch.release_state()}
    tts,evidence=batch.engine(lock);scorer=pronunciada.Scorer("zh",threads=1);g2p=ZhG2P();initials=set(INITIALS.values())
    rows=[];files={};reviews=[]
    with tempfile.TemporaryDirectory(prefix="mimi-m041-") as tmp:
        root=pathlib.Path(tmp)
        for t in selected:
            row={"targetId":t["id"],"text":t["text"],"route":t["route"],"kind":t["kind"],"generated":False,"approved":False,"status":"HOLD"}
            p,attempts=recover(tts,t,lock,root);row["attempts"]=attempts
            if p is None:row.update({"risk":"HIGH","reasons":[a.get("error","unknown failure") for a in attempts]})
            else:
                payload=p.read_bytes()
                try:row.update(pilot.screen(p,t,scorer,g2p,initials))
                except Exception as e:row.update({"risk":"HIGH","reasons":["diagnostic exception: "+str(e)[:300]]})
                row.update({"generated":True,"sha256":batch.digest_bytes(payload),"mp3Bytes":len(payload),"synthesisInput":attempts[-1]["input"],"punctuationRecovery":attempts[-1]["punctuationOnly"],"prosodyReviewRequired":True})
                files[t["id"]]=payload;reviews.append(batch.review(t,row))
            row["categories"]=classify(row.get("reasons",[]),row.get("contextFlags",[]),row["generated"],"units" in row)
            if row.get("punctuationRecovery"):row["categories"].append("PUNCTUATION_RECOVERY_REVIEW")
            rows.append(row)
    vault=pack(rows,files,reviews,manifest)
    vault_path=out/"vault-encrypted.json";vault_path.write_text(json.dumps(vault))
    report={"stage":"persistent-archive-handoff","batch":index,"planned":len(rows),"generated":len(files),
        "diagnosed":sum("units" in r for r in rows),"recoveredAfterRetry":sum(r["generated"] and len(r["attempts"])>1 for r in rows),
        "punctuationRecovered":sum(bool(r.get("punctuationRecovery")) for r in rows),
        "failedIds":[r["targetId"] for r in rows if not r["generated"]],
        "dou":[{k:r.get(k) for k in ("targetId","text","generated","attempts","categories","sha256")} for r in rows if r["targetId"]=="h1-181-word"],
        "categories":dict(collections.Counter(c for r in rows for c in r["categories"])),
        "vaultCount":len(files),"publicKeyFingerprint":KEY_FINGERPRINT,"skippedVerified":len(batches[index])-len(selected),"driveHandoffStatus":"PENDING_CONNECTOR_READBACK","vaultSha256":pilot.digest(vault_path),"vaultEncrypted":True,"held":len(rows),"reviewsCompleted":0,"reviewPackets":2*len(reviews),
        "voiceLockVerified":True,"limitations":["CI artifact is encrypted and temporary; connector must verify private Drive copy before ledger update","Recovery punctuation is a new synthesis input and requires expert review","No detector calibration or independent approval","Exact-byte independent review not yet performed"],**batch.release_state(),"rows":rows}
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,default=cal.json_scalar,allow_nan=False))
    print("M044_QA_SUMMARY",json.dumps({k:v for k,v in report.items() if k!="rows"},ensure_ascii=False,default=cal.json_scalar,allow_nan=False),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=pathlib.Path,required=True);p.add_argument("--batch",type=int,default=0);a=p.parse_args();run(a.out,a.batch)
