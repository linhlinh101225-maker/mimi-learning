"""02E.2 controlled candidate experiment; no original replacement or approval."""
import argparse, hashlib, json, pathlib, subprocess, tempfile, unicodedata
import numpy as np, soundfile as sf, sherpa_onnx
KEYS=["h1-008-example-zf_001","h1-068-word-zm_009","h1-086-word-zm_009","h1-098-example-zm_009","h2-101-example-zf_001","h2-101-example-zm_009","h2-106-example-zf_001","h2-106-example-zm_009"]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(s): return "".join(c for c in unicodedata.normalize("NFKC",s).casefold() if c.isalnum())
def main():
    p=argparse.ArgumentParser()
    for n in ("model","paraformer","sensevoice","out"): p.add_argument("--"+n,type=pathlib.Path,required=True)
    a=p.parse_args(); m=a.model.resolve(); out=a.out.resolve(); repo=pathlib.Path(__file__).resolve().parents[1]
    assert out!=repo and repo not in out.parents
    out.mkdir(parents=True,exist_ok=False)
    cfg = sherpa_onnx.OfflineTtsConfig(
        model=sherpa_onnx.OfflineTtsModelConfig(
            kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(
                model=str(m/"model.int8.onnx"), voices=str(m/"voices.bin"),
                tokens=str(m/"tokens.txt"), data_dir=str(m/"espeak-ng-data"),
                lexicon=",".join(str(m/f) for f in ["lexicon-us-en.txt","lexicon-zh.txt"])),
            provider="cpu", num_threads=2, debug=False),
        rule_fsts=",".join(str(m/f) for f in ["phone-zh.fst","date-zh.fst","number-zh.fst"]),
        max_num_sentences=1)
    if not cfg.validate():
        raise ValueError("Invalid model configuration")
    tts = sherpa_onnx.OfflineTts(cfg)
    data=json.loads((repo/"audio/production-targets.json").read_text())
    targets={t["id"]:t for t in data["targets"]}
    voices={v["id"]:v for v in data["voices"]}
    refs=json.loads((repo/"audio/qa-02e-original-hashes.json").read_text())["hashes"]
    pf=a.paraformer; sv=a.sensevoice
    assert sha(pf/"model.int8.onnx")=="3ef6c19369b912f7caf3cef8e545c5ccd1a33d9d7ec792a46668dc41c4b229ec"
    assert sha(pf/"tokens.txt")=="4b2d964e18b9cf139b473003b6698fb2ed9a2a5ec55b93daa677b28f578897aa"
    assert sha(sv/"model.int8.onnx")=="c71f0ce00bec95b07744e116345e33d8cbbe08cef896382cf907bf4b51a2cd51"
    assert sha(sv/"tokens.txt")=="f449eb28dc567533d7fa59be34e2abca8784f771850c78a47fb731a31429a1dc"
    recs={"paraformer":sherpa_onnx.OfflineRecognizer.from_paraformer(paraformer=str(pf/"model.int8.onnx"),tokens=str(pf/"tokens.txt"),num_threads=1,debug=False,decoding_method="greedy_search"),"sensevoice":sherpa_onnx.OfflineRecognizer.from_sense_voice(model=str(sv/"model.int8.onnx"),tokens=str(sv/"tokens.txt"),num_threads=1,language="zh",use_itn=False,debug=False)}
    rows=[]
    for key in KEYS:
        target_id,voice=key.rsplit("-",1); t=targets[target_id]
        for speed in (0.85,0.95):
            f=out/(key+"-trial-"+str(int(speed*100))+".mp3")
            audio=tts.generate(t["text"],sid=voices[voice]["sid"],speed=speed)
            x=np.asarray(audio.samples,dtype=np.float32)
            assert audio.sample_rate==24000 and len(x)>1920 and np.isfinite(x).all() and np.max(np.abs(x))>.001
            with tempfile.TemporaryDirectory() as tmp:
                wav=pathlib.Path(tmp)/"a.wav";sf.write(wav,x,audio.sample_rate,subtype="PCM_16")
                subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(wav),"-ac","1","-b:a","64k",str(f)],check=True)
            raw=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(f),"-ac","1","-ar","16000","-f","f32le","-"])
            x=np.pad(np.frombuffer(raw,dtype="<f4").copy(),(2400,2400))
            outputs={}
            for n,rec in recs.items():
                stream=rec.create_stream();stream.accept_waveform(16000,x);rec.decode_stream(stream);outputs[n]=stream.result.text
            score=sum(norm(v)==norm(t["text"]) for v in outputs.values())
            row={"key":key,"original_sha256":refs[key],"file":f.name,"sha256":sha(f),"speed":speed,"expected":t["text"],"expectedPinyin":t["expectedPinyin"],"outputs":outputs,"exact_votes":score,"original_150ms_exact_votes":0,"reviewed":False,"rightsCleared":False,"replaceOriginal":False}
            rows.append(row);print("TRIAL_RESULT",json.dumps(row,ensure_ascii=False),flush=True)
    assert len(rows)==16 and len(list(out.glob("*.mp3")))==16
    (out/"trial-report.json").write_text(json.dumps({"stage":"diagnostic candidates only","records":rows,"released":0},ensure_ascii=False,indent=2))
    print("TRIAL_SUMMARY",len(rows),sum(x["exact_votes"]==2 for x in rows),sum(x["exact_votes"]==1 for x in rows),sum(x["exact_votes"]==0 for x in rows))
if __name__=="__main__":main()
