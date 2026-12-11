"""M03.8: matched-text blind naturalness pilot. Diagnostic flags are NOT listening scores."""
import argparse,base64,collections,hashlib,html,io,json,pathlib,re,subprocess,tempfile,zipfile
import numpy as np
import rc3_m01_audio_qa as m01
import rc3_m033_calibration as cal
import rc3_m035_hybrid_pilot as pilot
import rc3_m036_listening as prev

MELO_REPO="csukuangfj/vits-melo-tts-zh_en"
MELO_SHA="bf30582eb1b012250a35b1a4a80e7dfbcf8485e7bb9de0d95efbbeef0e4ad86d"
ARMS=("kokoro_baseline","kokoro_female","kokoro_male","melo_female")

def select_voices(names):
    female=sorted(n for n in names if re.fullmatch(r"voices/zf_\d+\.pt",n) and n!="voices/zf_001.pt")
    male=sorted(n for n in names if re.fullmatch(r"voices/zm_\d+\.pt",n))
    if not female or not male:raise ValueError("missing alternative voice")
    return {"kokoro_baseline":"voices/zf_001.pt","kokoro_female":female[0],"kokoro_male":male[0]}

def blind_id(target,arm):
    return "V"+hashlib.sha256(("M038:"+target+":"+arm).encode()).hexdigest()[:10].upper()

def review_row(row):
    out=prev.reviewer_template(row)
    out.update({"naturalness1to5":None,"pauseAndRhythm1to5":None,"intonation1to5":None,
                "clarity1to5":None,"neutralToneAndSandhi":None,"preferredForLearning":None})
    return out

def listening_page(targets,rows,files):
    sections=[]
    for t in targets:
        options=sorted([r for r in rows if r["targetId"]==t["id"] and r["generated"]],key=lambda r:r["candidateId"])
        block=[]
        for i,r in enumerate(options):
            cid=html.escape(r["candidateId"]);enc=base64.b64encode(files[cid]).decode("ascii")
            block.append(f'<div class="option"><b>{chr(65+i)} · {cid}</b><audio controls preload="none" src="data:audio/mpeg;base64,{enc}"></audio><small>SHA-256: {r["sha256"]}</small></div>')
        sections.append(f'<section><h2>{html.escape(t["text"])}</h2>'+''.join(block)+'</section>')
    return ('<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>MIMI M03.8 - so sanh giong</title><style>body{font:16px system-ui;margin:16px;max-width:800px;color:#172126}section{border:1px solid #ddd;border-radius:12px;padding:14px;margin:14px 0}h2{font-size:24px;margin:0 0 12px}.option{margin:14px 0}audio{display:block;width:100%;margin:8px 0}small{font-size:11px;overflow-wrap:anywhere;color:#555}</style>'
        '<h1>MIMI M03.8 — So sánh giọng đọc</h1><p>Nghe từng nhóm cùng nội dung. Chọn giọng tự nhiên, rõ, ngắt nghỉ phù hợp. Mã A–D thay đổi theo nhóm; không phải cùng một giọng xuyên suốt. Nội bộ, chưa nghiệm thu, không phân phối.</p>'+''.join(sections)+'</html>')

def make_kokoro():
    import torch
    from huggingface_hub import HfApi,hf_hub_download
    from kokoro import KModel,KPipeline
    def fetch(n):return pathlib.Path(hf_hub_download(pilot.REPO,n,revision=prev.REV))
    config,weights,card=[fetch(n) for n in ("config.json",pilot.WEIGHTS,"README.md")]
    for p,h in zip((config,weights,card),(prev.CONFIG_SHA,pilot.WEIGHT_SHA,prev.CARD_SHA)):
        if pilot.digest(p)!=h:raise ValueError("Kokoro hash mismatch")
    voices=select_voices(HfApi().list_repo_files(pilot.REPO,revision=prev.REV))
    paths={a:fetch(n) for a,n in voices.items()}
    if pilot.digest(paths["kokoro_baseline"])!=prev.VOICE_SHA:raise ValueError("baseline voice mismatch")
    model=KModel(repo_id=pilot.REPO,config=str(config),model=str(weights)).to("cpu").eval()
    pipe=KPipeline(lang_code="z",repo_id=pilot.REPO,model=model,device="cpu")
    def gen(arm,text):
        torch.manual_seed(0)
        chunks=list(pipe(text,voice=str(paths[arm]),speed=1.0))
        if not chunks or any(c[2] is None for c in chunks):raise ValueError("no speech")
        return np.concatenate([np.asarray(c[2],dtype=np.float32).reshape(-1) for c in chunks]),24000
    return gen,{"repo":pilot.REPO,"revision":prev.REV,"voices":{a:{"path":voices[a],"sha256":pilot.digest(p)} for a,p in paths.items()}}

def make_melo():
    import sherpa_onnx as so
    from huggingface_hub import HfApi,snapshot_download
    rev=HfApi().model_info(MELO_REPO).sha
    if not re.fullmatch(r"[a-f0-9]{40}",rev or ""):raise ValueError("unresolved Melo revision")
    root=pathlib.Path(snapshot_download(MELO_REPO,revision=rev,allow_patterns=["model.onnx","lexicon.txt","tokens.txt","*.fst","dict/*","LICENSE","README.md"]))
    if pilot.digest(root/"model.onnx")!=MELO_SHA:raise ValueError("Melo model hash mismatch")
    if not (root/"LICENSE").is_file():raise ValueError("Melo license evidence absent")
    vits=so.OfflineTtsVitsModelConfig(model=str(root/"model.onnx"),lexicon=str(root/"lexicon.txt"),tokens=str(root/"tokens.txt"),dict_dir=str(root/"dict"))
    config=so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(vits=vits,provider="cpu",num_threads=2,debug=False),
        rule_fsts=",".join(str(root/n) for n in ("phone.fst","date.fst","number.fst")),max_num_sentences=1)
    if not config.validate():raise ValueError("Melo config invalid")
    tts=so.OfflineTts(config)
    def gen(arm,text):
        audio=tts.generate(text,sid=0,speed=1.0)
        return np.asarray(audio.samples,dtype=np.float32),audio.sample_rate
    return gen,{"repo":MELO_REPO,"revision":rev,"sid":0,"files":{str(p.relative_to(root)):pilot.digest(p) for p in sorted(root.rglob("*")) if p.is_file()}}

def run(out):
    import torch,pronunciada,soundfile as sf
    from pronunciada.text.zh import ZhG2P
    from pronunciada.reading.zh import INITIALS
    torch.set_num_threads(2)
    if pronunciada.__version__!="1.3.0":raise ValueError("unexpected QA engine")
    targets=prev.select(m01.load(m01.ROOT/"audio/qa-02g1-all-targets.json")["targets"])
    scorer=pronunciada.Scorer("zh",threads=1);g2p=ZhG2P();initials=set(INITIALS.values())
    engines={};provenance={};errors={}
    for name,factory in (("kokoro",make_kokoro),("melo",make_melo)):
        try:engines[name],provenance[name]=factory()
        except Exception as e:errors[name]=type(e).__name__+": "+str(e)[:500]
    rows=[];files={}
    with tempfile.TemporaryDirectory(prefix="mimi-m038-") as tmp:
        root=pathlib.Path(tmp)
        for t in targets:
            for arm in ARMS:
                cid=blind_id(t["id"],arm);name=arm.split("_")[0]
                row={"candidateId":cid,"targetId":t["id"],"text":t["text"],"arm":arm,
                    "speed":1.0,"generated":False,"status":"HOLD","approved":False}
                try:
                    if name not in engines:raise ValueError(errors[name])
                    y,sr=engines[name](arm,t["text"])
                    if not len(y) or not np.isfinite(y).all() or np.sqrt(np.mean(y*y))<.002:raise ValueError("invalid waveform")
                    wav=root/(cid+".wav");mp3=root/(cid+".mp3")
                    sf.write(wav,y,sr)
                    # Common output format, no tempo/pitch manipulation, exact original punctuation.
                    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(wav),"-ar","24000","-ac","1","-codec:a","libmp3lame","-b:a","96k",str(mp3)],check=True)
                    row.update(pilot.screen(mp3,t,scorer,g2p,initials))
                    row["generated"]=True;files[cid]=mp3.read_bytes()
                except Exception as e:
                    row["risk"]="HIGH";row["reasons"]=[type(e).__name__+": "+str(e)[:400]]
                rows.append(row)
    ready=[r for r in rows if r["generated"]]
    by_arm={a:{"planned":12,"generated":sum(r["generated"] for r in rows if r["arm"]==a),
        "diagnosed":sum("units" in r for r in rows if r["arm"]==a),
        "riskCounts":dict(collections.Counter(r.get("risk","HIGH") for r in rows if r["arm"]==a and r["generated"]))} for a in ARMS}
    out.mkdir(parents=True,exist_ok=True)
    if ready:
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr("MIMI-M038-listening.html",listening_page(targets,rows,files))
            for r in ready:z.writestr("audio/"+r["candidateId"]+".mp3",files[r["candidateId"]])
            for reviewer in (1,2):
                z.writestr(f"reviewer-{reviewer}.json",json.dumps([review_row(r) for r in sorted(ready,key=lambda r:r["candidateId"])],ensure_ascii=False,indent=2))
            z.writestr("README.txt","Blind listening only. Do not distribute. Naturalness 1-5 (1 robotic, 5 very natural), separate pronunciation review, all HOLD. No approval from automated risk flags.")
        (out/"review-encrypted.json").write_text(json.dumps(prev.encrypt_package(stream.getvalue())))
    report={"stage":"naturalness-comparison-only","targets":len(targets),"planned":len(rows),"generated":len(ready),
        "diagnosed":sum("units" in r for r in ready),"byArm":by_arm,"engineErrors":errors,"provenance":provenance,
        "matchedCompleteTargets":sum(all(r["generated"] for r in rows if r["targetId"]==t["id"]) for t in targets),
        "encryptedPackage":bool(ready),"reviewsCompleted":0,"reviewPacketCount":2*len(ready),"held":len(rows),
        "naturalnessValidated":False,"independentCorpusStatus":"HOLD","licenseStatus":"HOLD_PENDING_FULL_RIGHTS_REVIEW",
        "thresholds":{"recallMin":.95,"falseAlarmMax":.10,"validated":False},
        "limitations":["Regenerated Kokoro baseline, not same bytes as M03.6","Voice alternatives chosen deterministically, not pre-screened for naturalness","Automatic flags are not naturalness scores","No expert labels or listening votes yet"],
        "gateB":"LOCKED","independentApproved":0,"commercialApproved":0,"released":0,"status":"HOLD_LISTENING_VALIDATION","rows":rows}
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,default=cal.json_scalar,allow_nan=False))
    print("M038_QA_SUMMARY",json.dumps({k:v for k,v in report.items() if k not in ("rows","provenance")},default=cal.json_scalar,allow_nan=False),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=pathlib.Path,required=True);run(p.parse_args().out)
