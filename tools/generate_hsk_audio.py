"""Generate HSK audio candidates locally. Never publishes or grants release clearance.
Requires Python 3, sherpa-onnx==1.12.26, numpy, soundfile, ffmpeg.
Use an independently obtained, reviewed Kokoro int8 v1.1-zh model directory.
Output directory MUST be outside the public repository. Review every clip before release.
"""
import argparse
import hashlib
import json
import pathlib
import subprocess
import tempfile
import numpy as np
import soundfile as sf
import sherpa_onnx

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", type=pathlib.Path, required=True)
    p.add_argument("--targets", type=pathlib.Path, required=True)
    p.add_argument("--out", type=pathlib.Path, required=True)
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--route", choices=["h1","h2"])
    p.add_argument("--voice", choices=["zf_001","zm_009"])
    a = p.parse_args()
    repo = pathlib.Path(__file__).resolve().parents[1]
    out = a.out.resolve()
    if out == repo or repo in out.parents:
        raise ValueError("Candidate audio must be outside public repository")
    out.mkdir(parents=True, exist_ok=True)
    m = a.model.resolve()
    files = ["model.int8.onnx","voices.bin","tokens.txt","lexicon-us-en.txt","lexicon-zh.txt","phone-zh.fst","date-zh.fst","number-zh.fst","LICENSE","README.md"]
    provenance = {f: sha(m/f) for f in files}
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
    data = json.loads(a.targets.read_text(encoding="utf-8"))
    targets = [t for t in data["targets"] if not a.route or t["route"] == a.route]
    if a.limit > 0:
        targets = targets[:a.limit]
    voices = [v for v in data["voices"] if not a.voice or v["id"] == a.voice]
    if not targets or not voices:
        raise ValueError("Empty production batch")
    records = []
    for t in targets:
        for voice in voices:
            key = t["id"]+"-"+voice["id"]
            f = out/(key+".mp3")
            record = dict(t, voice=voice["id"], sid=voice["sid"], reviewed=False, rightsCleared=False)
            try:
                audio = tts.generate(t["text"], sid=voice["sid"], speed=1.0)
                x = np.asarray(audio.samples, dtype=np.float32)
                if len(x) < audio.sample_rate * .08 or not np.isfinite(x).all() or np.max(np.abs(x)) < .001:
                    raise ValueError("Empty or invalid waveform")
                with tempfile.TemporaryDirectory() as tmp:
                    wav = pathlib.Path(tmp)/"sample.wav"
                    sf.write(wav, x, audio.sample_rate, subtype="PCM_16")
                    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(wav),"-ac","1","-b:a","64k",str(f)],check=True)
                record.update(file=f.name, sha256=sha(f), duration=len(x)/audio.sample_rate, status="candidate")
                print("RENDERED", key, f.stat().st_size, "bytes", record["duration"], "seconds", flush=True)
            except Exception as e:
                f.unlink(missing_ok=True)
                record.update(status="failed", error=str(e))
                print("FAILED", key, type(e).__name__, str(e), flush=True)
            records.append(record)
            (out/"candidate-report.json").write_text(json.dumps({"model_hashes":provenance,"target_hash":sha(a.targets),"records":records},ensure_ascii=False,indent=2),encoding="utf-8")
    if any(x["status"]!="candidate" for x in records):
        raise SystemExit("Some candidates failed. No audio approved.")
if __name__ == "__main__":
    main()
