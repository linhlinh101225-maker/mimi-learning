"""02E blind ASR on candidate audio, anchored to original 02C MP3 SHA256.
ASR exact text match is not pronunciation/tones approval. No hotwords, prompt,
forced decoding, original key disclosure, audio publication or paid API.
"""
import argparse, hashlib, json, pathlib, re, subprocess, unicodedata
import numpy as np
import sherpa_onnx

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKC",s).casefold() if c.isalnum())

def recognize(rec, x):
    stream=rec.create_stream()
    stream.accept_waveform(16000,x)
    rec.decode_stream(stream)
    return stream.result.text

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--candidates",type=pathlib.Path,required=True)
    p.add_argument("--paraformer",type=pathlib.Path,required=True)
    p.add_argument("--sensevoice",type=pathlib.Path,required=True)
    p.add_argument("--route",choices=["h1","h2"],required=True)
    p.add_argument("--voice",choices=["zf_001","zm_009"],required=True)
    a=p.parse_args()
    refs=json.loads(pathlib.Path("audio/qa-02e-original-hashes.json").read_text())["hashes"]
    manifest=json.loads(pathlib.Path("audio/production-targets.json").read_text())
    report=json.loads((a.candidates/"candidate-report.json").read_text())
    target={t["id"]:t for t in manifest["targets"] if t["route"]==a.route}
    assert len(refs)==1212
    assert len(report["records"])==len(target)==(364 if a.route=="h1" else 242)
    assert len({r["id"] for r in report["records"]})==len(target)
    recognizers=[
        sherpa_onnx.OfflineRecognizer.from_paraformer(paraformer=str(a.paraformer/"model.int8.onnx"),tokens=str(a.paraformer/"tokens.txt"),num_threads=2,debug=False,decoding_method="greedy_search"),
        sherpa_onnx.OfflineRecognizer.from_sense_voice(model=str(a.sensevoice/"model.int8.onnx"),tokens=str(a.sensevoice/"tokens.txt"),num_threads=2,language="zh",use_itn=False,debug=False)
    ]
    counts={k:0 for k in ("total","original_sha_match","different_sha","both_exact","one_exact","neither_exact","asr_error","original_both_exact","original_one_exact","original_neither_exact","original_asr_error")}
    for r in report["records"]:
        t=target[r["id"]]
        key=t["id"]+"-"+a.voice
        assert r["voice"]==a.voice and r["text"]==t["text"] and r["status"]=="candidate"
        f=a.candidates/r["file"]
        assert f.name==key+".mp3" and sha(f)==r["sha256"]
        same=r["sha256"]==refs[key]
        counts["total"]+=1
        counts["original_sha_match" if same else "different_sha"]+=1
        try:
            raw=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(f),"-ac","1","-ar","16000","-f","f32le","-"])
            samples=np.frombuffer(raw,dtype="<f4").copy()
            assert len(samples)>1280 and np.isfinite(samples).all()
            # A small fixed silence pad allows short isolated syllables to be decoded;
            # input is not conditioned on target text or expected pinyin.
            samples=np.pad(samples,(2400,2400))
            outputs=[recognize(rec,samples) for rec in recognizers]
            matches=[norm(x)==norm(t["text"]) for x in outputs]
            status="both_exact" if all(matches) else "one_exact" if any(matches) else "neither_exact"
        except Exception as e:
            status="asr_error"
            outputs=[str(type(e).__name__),str(e)[:300]]
        counts[status]+=1
        if same: counts["original_"+status]+=1
        print("ASR",key,"original" if same else "rerender_only",status,json.dumps(outputs,ensure_ascii=False),flush=True)
    print("ASR_RESULT",a.route,a.voice,json.dumps(counts,sort_keys=True),flush=True)
    assert counts["asr_error"]==0, "ASR errors require follow-up"
    assert counts["original_sha_match"]==counts["total"], "Not all rerenders are byte-identical to original; do not count unmatched as original"
if __name__=="__main__":
    main()
