"""FR-08B: locked voice D candidates for existing supplemental Office content only.
No publication. Recovery of existing main audio is handled separately. All candidates HOLD."""
import argparse,base64,hashlib,io,json,pathlib,re,subprocess,tempfile,unicodedata,zipfile
from importlib.metadata import version
import numpy as np
import soundfile as sf
import sherpa_onnx as so
from huggingface_hub import snapshot_download
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
ROOT=pathlib.Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads((ROOT/p).read_text(encoding="utf-8"))
def norm(s):return "".join(c for c in unicodedata.normalize("NFKC",s).casefold() if c.isalnum())
def pnorm(s):return re.sub(r"[。！？!?,，.：:；;、\s]+","",unicodedata.normalize("NFC",s).strip().lower())
def blob(p):return subprocess.check_output(["git","hash-object",str(ROOT/p)],text=True).strip()
def check_plan():
    plan=load("audio/fr08b-office-supplement-plan.json")
    assert plan["gateB"]=="LOCKED" and plan["rightsStatus"]=="HOLD" and plan["releaseAuthorized"] is False
    assert blob("web-update03-office-data.js")==plan["officeSourceBlob"] and blob("audio/qa-02g1-all-targets.json")==plan["mainManifestBlob"]
    data=json.loads(re.search(r"const MIMI_OFFICE03_DATA=([\s\S]*);\s*$",(ROOT/"web-update03-office-data.js").read_text()).group(1))
    actual={}
    for l in data["lessons"]:
        for kind in ("core","dialogue"):
            for i,r in enumerate(l[kind],1):actual[l["id"]+":"+kind+":"+str(i)]=(r["zh"],pnorm(r["py"]))
    for sc in data["scenarios"]:
        for i,r in enumerate(sc["turns"],1):
            if r.get("alternateBoss"):actual[sc["id"]+":alternateBoss:"+str(i)]=(r["alternateBoss"]["zh"],pnorm(r["alternateBoss"]["py"]))
    seen={}; main=load("audio/qa-02g1-all-targets.json")["targets"]
    for r in plan["records"]:
        assert re.fullmatch(r"office-supp-[0-9]{3}",r["id"])
        for oid in r["occurrences"]:
            assert oid not in seen
            seen[oid]=(r["text"],pnorm(r["pinyin"]))
        exact=[x["id"] for x in main if x["text"]==r["text"] and x["kind"]=="word" and pnorm(x["pinyin"])==pnorm(r["pinyin"])]
        textonly=[x["id"] for x in main if x["text"]==r["text"]]
        assert exact==r["existingTargetIds"] and textonly==r["existingTextOnlyIds"]
        assert r["action"]==("REUSE_CANDIDATE_HOLD" if exact else "CONTEXT_REVIEW_HOLD" if textonly else "PRODUCE_CANDIDATE_HOLD")
    assert actual==seen and len(seen)==329 and len(plan["records"])==245 and len({r["id"] for r in plan["records"]})==245
    wanted=[r for r in plan["records"] if r["action"]=="PRODUCE_CANDIDATE_HOLD"]
    assert len(wanted)==225
    return wanted
def engine(lock):
    assert version("sherpa-onnx")==lock["sherpa"]
    root=pathlib.Path(snapshot_download(lock["repo"],revision=lock["revision"],allow_patterns=list(lock["files"])))
    for n,h in lock["files"].items():assert sha((root/n).read_bytes())==h,n
    vits=so.OfflineTtsVitsModelConfig(model=str(root/"model.onnx"),lexicon=str(root/"lexicon.txt"),tokens=str(root/"tokens.txt"),dict_dir=str(root/"dict"))
    conf=so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(vits=vits,provider="cpu",num_threads=2,debug=False),rule_fsts=",".join(str(root/n) for n in ("phone.fst","date.fst","number.fst")),max_num_sentences=1)
    assert conf.validate()
    return so.OfflineTts(conf)
def recognizers(root):
    p=root/"sherpa-onnx-paraformer-zh-small-2024-03-09";s=root/"sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17"
    for folder,model,tokens in [(p,"3ef6c19369b912f7caf3cef8e545c5ccd1a33d9d7ec792a46668dc41c4b229ec","4b2d964e18b9cf139b473003b6698fb2ed9a2a5ec55b93daa677b28f578897aa"),(s,"c71f0ce00bec95b07744e116345e33d8cbbe08cef896382cf907bf4b51a2cd51","f449eb28dc567533d7fa59be34e2abca8784f771850c78a47fb731a31429a1dc")]:
        assert sha((folder/"model.int8.onnx").read_bytes())==model and sha((folder/"tokens.txt").read_bytes())==tokens
    return {"paraformer":so.OfflineRecognizer.from_paraformer(paraformer=str(p/"model.int8.onnx"),tokens=str(p/"tokens.txt"),num_threads=2,debug=False,decoding_method="greedy_search"),"sensevoice":so.OfflineRecognizer.from_sense_voice(model=str(s/"model.int8.onnx"),tokens=str(s/"tokens.txt"),num_threads=2,language="zh",use_itn=False,debug=False)}
def run(a):
    wanted=check_plan();lock=load("audio/fr08b-voice-lock.json")
    assert lock["sid"]==0 and lock["speed"]==1 and lock["sampleRate"]==24000 and lock["bitrate"]=="96k"
    failed=["office-supp-003","office-supp-005","office-supp-006","office-supp-014","office-supp-015","office-supp-016","office-supp-017","office-supp-021","office-supp-025","office-supp-026","office-supp-027","office-supp-038","office-supp-040","office-supp-044","office-supp-047","office-supp-051","office-supp-059","office-supp-067","office-supp-072","office-supp-075","office-supp-095","office-supp-106","office-supp-111","office-supp-113","office-supp-131","office-supp-153","office-supp-156","office-supp-166","office-supp-180","office-supp-181","office-supp-185","office-supp-189","office-supp-190","office-supp-191","office-supp-193","office-supp-204","office-supp-210","office-supp-212","office-supp-216","office-supp-219","office-supp-238","office-supp-239","office-supp-242","office-supp-243","office-supp-244"]
    byid={t["id"]:t for t in wanted}
    assert len(failed)==45 and len(set(failed))==45 and all(i in byid for i in failed)
    selected=[byid[i] for i in failed[a.batch*15:(a.batch+1)*15]];assert len(selected)==15
    tts=engine(lock); asr=recognizers(a.asr);a.out.mkdir(parents=True,exist_ok=False)
    rows=[];review=[];payload={}
    with tempfile.TemporaryDirectory(prefix="mimi-fr08b-") as temp:
        tmp=pathlib.Path(temp)
        for t in selected:
            r={**t,"status":"HOLD","independentReview":False,"commercialApproved":False,"attempts":[],"generated":False}
            candidates=[]
            for attempt in range(3):
                wav=tmp/"voice.wav";mp3=tmp/"voice.mp3";wav.unlink(missing_ok=True);mp3.unlink(missing_ok=True)
                try:
                    audio=tts.generate(t["text"],sid=lock["sid"],speed=lock["speed"])
                    y=np.asarray(audio.samples,dtype=np.float32)
                    assert y.size and np.isfinite(y).all() and np.sqrt(np.mean(y*y))>=.002
                    sf.write(wav,y,audio.sample_rate)
                    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(wav),"-map_metadata","-1","-ar","24000","-ac","1","-codec:a","libmp3lame","-b:a","96k",str(mp3)],check=True,capture_output=True,timeout=30)
                    subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(mp3),"-f","null","-"],check=True,capture_output=True,timeout=30)
                    b=mp3.read_bytes()
                    raw=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(mp3),"-ac","1","-ar","16000","-f","f32le","-"],timeout=30)
                    x=np.frombuffer(raw,dtype="<f4").copy();assert len(x)>1280 and np.isfinite(x).all()
                    rms=float(20*np.log10(max(float(np.sqrt(np.mean(x*x))),1e-12)));peak=float(np.max(np.abs(x)))
                    technical=(-40<=rms<=-8 and peak<.999)
                    outputs={}
                    for n,rec in asr.items():
                        stream=rec.create_stream();stream.accept_waveform(16000,np.pad(x,(2400,2400)));rec.decode_stream(stream);outputs[n]=stream.result.text
                    votes=sum(norm(v)==norm(t["text"]) for v in outputs.values())
                    evidence={"attempt":attempt+1,"sha256":sha(b),"durationSeconds":round(len(x)/16000,3),"rmsDbfs":round(rms,2),"peak":peak,"technicalPassed":technical,"asr":outputs,"exactVotes":votes,"screenPassed":technical and votes==2}
                    r["attempts"].append(evidence);candidates.append((evidence,b))
                    if evidence["screenPassed"]:break
                except Exception as e:r["attempts"].append({"attempt":attempt+1,"error":type(e).__name__+": "+str(e)[:200]})
            if candidates:
                best,b=max(candidates,key=lambda c:(c[0]["screenPassed"],c[0]["technicalPassed"],c[0]["exactVotes"],-c[0]["attempt"]))
                payload[t["id"]]=b;r.update(best,generated=True)
                review.append({"targetId":t["id"],"text":t["text"],"pinyin":t["pinyin"],"sha256":r["sha256"],"reviewer1":None,"reviewer2":None,"independentDecision":None,"status":"HOLD"})
            rows.append(r);print("FR08B_CANDIDATE",t["id"],r["generated"],r.get("screenPassed",False),flush=True)
    manifest={"stage":"private-recovery-candidate-only","voice":"D","lockSha256":sha((ROOT/"audio/fr08b-voice-lock.json").read_bytes()),"batch":a.batch,"planned":len(selected),"generated":len(payload),"screenPassed":sum(r.get("screenPassed",False) for r in rows),"held":len(selected),"failedIds":[r["id"] for r in rows if not r["generated"]],"gateB":"LOCKED","independentApproved":0,"commercialApproved":0,"rightsStatus":"HOLD","released":0}
    inner=io.BytesIO()
    with zipfile.ZipFile(inner,"w",zipfile.ZIP_DEFLATED) as z:
        for id,b in payload.items():z.writestr("audio/"+id+".mp3",b)
        z.writestr("manifest.json",json.dumps(manifest,ensure_ascii=False))
        z.writestr("rows.json",json.dumps(rows,ensure_ascii=False))
        z.writestr("review.json",json.dumps(review,ensure_ascii=False))
    pub=(ROOT/"audio/fr08b-review-public.pem").read_bytes();assert sha(pub)=="2c417990b2c98d565f3915cae7edf2a67fcf2f6f392bba5e0c1c4cec8a914e6f"
    aes=AESGCM.generate_key(bit_length=256);import os
    nonce=os.urandom(12);aad=b"MIMI-FR08B-RECOVERY"
    wrapped=serialization.load_pem_public_key(pub).encrypt(aes,padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=None))
    enc=lambda x:base64.b64encode(x).decode()
    vault={"algorithm":"RSA-OAEP-SHA256+AES-256-GCM","aad":aad.decode(),"wrappedKey":enc(wrapped),"nonce":enc(nonce),"ciphertext":enc(AESGCM(aes).encrypt(nonce,inner.getvalue(),aad))}
    (a.out/"vault-encrypted.json").write_text(json.dumps(vault))
    (a.out/"report.json").write_text(json.dumps({**manifest,"storageStatus":"PENDING_PRIVATE_DRIVE_READBACK","vaultSha256":sha((a.out/"vault-encrypted.json").read_bytes())},indent=2))
    print("FR08B_RECOVERY_SUMMARY",json.dumps(manifest),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--batch",type=int,choices=range(3),required=True);p.add_argument("--asr",type=pathlib.Path,required=True);p.add_argument("--out",type=pathlib.Path,required=True);run(p.parse_args())
