"""Blind technical and dual-ASR screen of VoxCPM2 pilot only; no release."""
import argparse, hashlib, json, pathlib, subprocess, unicodedata, math
import numpy as np
import sherpa_onnx

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKC", s).casefold() if c.isalnum())

def main():
    p=argparse.ArgumentParser()
    for n in ("candidates","paraformer","sensevoice"):
        p.add_argument("--"+n, type=pathlib.Path, required=True)
    p.add_argument("--route", choices=["h1","h2","office"], required=True)
    a=p.parse_args()
    for root,model_hash,tokens_hash in [
        (a.paraformer,"3ef6c19369b912f7caf3cef8e545c5ccd1a33d9d7ec792a46668dc41c4b229ec","4b2d964e18b9cf139b473003b6698fb2ed9a2a5ec55b93daa677b28f578897aa"),
        (a.sensevoice,"c71f0ce00bec95b07744e116345e33d8cbbe08cef896382cf907bf4b51a2cd51","f449eb28dc567533d7fa59be34e2abca8784f771850c78a47fb731a31429a1dc")]:
        assert sha(root/"model.int8.onnx")==model_hash
        assert sha(root/"tokens.txt")==tokens_hash
    recs={
        "paraformer":sherpa_onnx.OfflineRecognizer.from_paraformer(paraformer=str(a.paraformer/"model.int8.onnx"),tokens=str(a.paraformer/"tokens.txt"),num_threads=2,debug=False,decoding_method="greedy_search"),
        "sensevoice":sherpa_onnx.OfflineRecognizer.from_sense_voice(model=str(a.sensevoice/"model.int8.onnx"),tokens=str(a.sensevoice/"tokens.txt"),num_threads=2,language="zh",use_itn=False,debug=False)}
    manifest=json.loads((a.candidates/"manifest.json").read_text())
    targets={t["id"]:t for t in json.loads(pathlib.Path("audio/qa-02g1-all-targets.json").read_text())["targets"]}
    assert manifest["stage"]=="candidate-only" and len(manifest["records"])==8
    expected=set(json.loads(pathlib.Path("audio/qa-02-vox-bounded-plan.json").read_text())["groups"][a.route])
    assert {r["id"] for r in manifest["records"]}==expected
    rows=[]
    for r in manifest["records"]:
        t=targets[r["id"]]; f=a.candidates/r["file"]
        assert f.name==r["id"]+".mp3" and sha(f)==r["sha256"] and r["text"]==t["text"] and r["pinyin"]==t["pinyin"] and r["batchRoute"]==a.route
        meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","a:0","-show_entries","stream=codec_name,sample_rate,channels","-of","json",str(f)]))["streams"][0]
        raw=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(f),"-ac","1","-ar","16000","-f","f32le","-"])
        x=np.frombuffer(raw,dtype="<f4").copy()
        assert len(x)>1280 and np.isfinite(x).all()
        rms=20*math.log10(max(float(np.sqrt(np.mean(x*x))),1e-12))
        peak=float(np.max(np.abs(x)))
        technical=meta=={"codec_name":"mp3","sample_rate":"24000","channels":1} and -40<=rms<=-8 and peak<0.999
        outputs={}
        for n,rec in recs.items():
            stream=rec.create_stream()
            stream.accept_waveform(16000,np.pad(x,(2400,2400)))
            rec.decode_stream(stream)
            outputs[n]=stream.result.text
        votes=sum(norm(v)==norm(t["text"]) for v in outputs.values())
        row={"id":t["id"],"text":t["text"],"pinyin":t["pinyin"],"sha256":r["sha256"],"seconds":round(len(x)/16000,3),"rmsDbfs":round(rms,2),"peak":peak,"technicalPassed":technical,"asr":outputs,"exactVotes":votes,"screenPassed":technical and votes==2,"toneCertified":False,"independentReview":False,"commercialApproved":False}
        rows.append(row);print("VOX_QC",json.dumps(row,ensure_ascii=False),flush=True)
    assert len({r["id"] for r in rows})==8
    summary={"total":len(rows),"technicalPassed":sum(r["technicalPassed"] for r in rows),"dualAsrExact":sum(r["exactVotes"]==2 for r in rows),"screenPassed":sum(r["screenPassed"] for r in rows),"released":0}
    (a.candidates/"pilot-qc.json").write_text(json.dumps({"stage":"diagnostic-only","summary":summary,"records":rows},ensure_ascii=False,indent=2))
    print("VOX_QC_SUMMARY",json.dumps(summary),flush=True)
if __name__=="__main__":
    main()
