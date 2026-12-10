"""Generate VITS AISHELL-3 references for the locked P1 benchmark.
References are internal synthetic comparison material, NOT ground truth or release.
"""
import argparse, hashlib, json, pathlib
import numpy as np, soundfile as sf, sherpa_onnx
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for k in ("model","out","targets"): p.add_argument("--"+k,type=pathlib.Path,required=True)
    a=p.parse_args()
    m=a.model.resolve(); out=a.out.resolve(); repo=pathlib.Path(__file__).resolve().parents[1]
    assert out!=repo and repo not in out.parents
    out.mkdir(parents=True,exist_ok=False)
    d=json.loads(a.targets.read_text())
    assert len(d["originals"])==67 and len(d["targets"])==45 and d["speakerIds"]==[10,33]
    required=["model.onnx","tokens.txt","lexicon.txt","phone.fst","date.fst","number.fst"]
    for n in required: assert (m/n).is_file(),n
    fsts=required[3:]
    if (m/"new_heteronym.fst").is_file(): fsts.append("new_heteronym.fst")
    required=list(dict.fromkeys(required+fsts))
    kwargs=dict(model=str(m/"model.onnx"),tokens=str(m/"tokens.txt"),lexicon=str(m/"lexicon.txt"))
    cfg=sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(vits=sherpa_onnx.OfflineTtsVitsModelConfig(**kwargs),provider="cpu",num_threads=2,debug=False),rule_fsts=",".join(str(m/n) for n in fsts),max_num_sentences=1)
    assert cfg.validate()
    tts=sherpa_onnx.OfflineTts(cfg)
    assert tts.num_speakers>=34
    rows=[]
    for t in d["targets"]:
        for sid in d["speakerIds"]:
            f=out/(t["id"]+"-ref-"+str(sid)+".wav")
            audio=tts.generate(t["text"],sid=sid,speed=1.0)
            x=np.asarray(audio.samples,dtype=np.float32)
            assert audio.sample_rate>=8000 and len(x)>audio.sample_rate*.08 and np.isfinite(x).all() and np.max(np.abs(x))>.001,(t["id"],sid)
            sf.write(f,x,audio.sample_rate,subtype="PCM_16")
            rows.append({"id":t["id"],"text":t["text"],"speaker":sid,"file":f.name,"sha256":sha(f),"sampleRate":audio.sample_rate,"duration":len(x)/audio.sample_rate,"referenceOnly":True})
            print("REFERENCE",t["id"],sid,sha(f),flush=True)
    assert len(rows)==90 and len(list(out.glob("*.wav")))==90
    docs={}
    for n in ("LICENSE","README.md","NOTICE"):
        if (m/n).is_file(): 
            (out/("model-"+n)).write_bytes((m/n).read_bytes())
            docs[n]=sha(m/n)
    report={"schema":1,"stage":"synthetic benchmark only","model":"vits-icefall-zh-aishell3","target_sha256":sha(a.targets),"model_hashes":{n:sha(m/n) for n in required},"model_documents":docs,"records":rows,"approved":0}
    (out/"reference-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print("REFERENCE_RESULT",len(rows),"of 90",flush=True)
if __name__=="__main__": main()
