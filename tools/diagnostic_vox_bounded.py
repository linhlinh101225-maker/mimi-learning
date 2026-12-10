"""02G.4 alternative voice-design feasibility. No cloning, no automatic release."""
import hashlib,importlib.metadata,json,pathlib,sys,time,subprocess,unicodedata,collections,inspect
import numpy as np,torch,soundfile as sf
from huggingface_hub import HfApi,snapshot_download
from voxcpm import VoxCPM
root=pathlib.Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=False)
group=sys.argv[2]
assert group in ("seed43","clear42")
route=sys.argv[3]
ids=json.loads(pathlib.Path("audio/qa-02-vox-bounded-plan.json").read_text())["groups"][route]
assert len(ids)==8 and len(set(ids))==8
seed=43 if group=="seed43" else 42
style="普通话标准，温和清晰的成年女声，教学朗读，自然停顿，语速适中" if group=="seed43" else "普通话标准，清晰的成年女声，教学朗读，语速稍慢，字音清楚，完整读出文本"
by={r["id"]:r for r in json.loads(pathlib.Path("audio/qa-02g1-all-targets.json").read_text())["targets"]}
assert importlib.metadata.version("voxcpm")=="2.0.3"
# Capture exact upstream revision and local file hashes, do not redistribute weights.
info=HfApi().model_info("openbmb/VoxCPM2",revision="7936080b41163874f38610f46f438e2c0757f9fd")
revision=info.sha;assert revision and len(revision)==40
card=info.card_data
assert card and getattr(card,"license",None)=="apache-2.0"
local=pathlib.Path(snapshot_download("openbmb/VoxCPM2",revision=revision,allow_patterns=["*.json","*.safetensors","*.pt","*.pth","*.model","*.txt","README.md","LICENSE*","*.tiktoken"]))
print("VOX_MODEL",revision,flush=True)
torch.set_num_threads(4)
torch.set_num_interop_threads(1)
model=VoxCPM.from_pretrained(str(local),load_denoiser=False,optimize=False,device="cpu",local_files_only=True)
records=[]
for id in ids:
    t=by[id];start=time.monotonic()
    try:
        # Generic designed Mandarin voice. No speaker reference or identity, no voice clone.
        prompt="("+style+")"+t["text"]
        torch.manual_seed(seed); np.random.seed(seed)
        params=inspect.signature(model._generate).parameters
        kwargs={"text":prompt,"cfg_value":2.0,"inference_timesteps":10}
        assert all(k in params for k in kwargs),str(params)
        if "max_len" in params: kwargs["max_len"]=128
        if "retry_badcase" in params: kwargs["retry_badcase"]=False
        a=model.generate(**kwargs)
        arr=np.asarray(a,dtype=np.float32).squeeze()
        assert arr.ndim==1 and np.all(np.isfinite(arr)) and len(arr)>0
        sr=int(model.tts_model.sample_rate)
        wav=root/(id+".wav");mp3=root/(id+".mp3")
        sf.write(wav,arr,sr)
        subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(wav),"-map_metadata","-1","-ac","1","-ar","24000","-b:a","64k",str(mp3)],check=True)
        wav.unlink()
        records.append({**t,"file":mp3.name,"sha256":hashlib.sha256(mp3.read_bytes()).hexdigest(),"seconds":round(len(arr)/sr,3),"runtime_seconds":round(time.monotonic()-start,3),"source":"VoxCPM2 Voice Design","modelRevision":revision,"seed":seed,"variant":group,"batchRoute":route,"style":style,"independentReview":False,"commercialApproved":False,"referenceAudio":False})
        print("VOX_GENERATED",id,records[-1]["seconds"],records[-1]["runtime_seconds"],records[-1]["sha256"],flush=True)
    except Exception as e:
        records.append({**t,"error":str(e)})
        print("VOX_ERROR",id,repr(e),flush=True)
(root/"manifest.json").write_text(json.dumps({"schema":1,"stage":"candidate-only","model":"openbmb/VoxCPM2","version":"2.0.3","revision":revision,"outputRightsEvidence":"https://github.com/OpenBMB/VoxCPM/issues/409#issuecomment-6128148537","voiceDesign":"generic synthetic Mandarin female; no reference audio","records":records,"modelLicense":"Apache-2.0"},ensure_ascii=False,indent=2))
print("VOX_RESULT",group,sum("sha256" in r for r in records),len(ids),flush=True)

assert all("sha256" in r for r in records), "Pilot incomplete: see VOX_ERROR"
