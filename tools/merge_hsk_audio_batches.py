"""Merge four decrypted 02C review batches locally, never publish or approve.
Use only owner-authorized decryption with the private review key. No key is
needed by this program. Run outside the public repository.
"""
import argparse, hashlib, json, pathlib, shutil, subprocess

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    return json.loads(p.read_text(encoding="utf-8"))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--targets",type=pathlib.Path,required=True)
    p.add_argument("--batch-root",type=pathlib.Path,required=True)
    p.add_argument("--out",type=pathlib.Path,required=True)
    a=p.parse_args()
    repo=pathlib.Path(__file__).resolve().parents[1]
    for path in (a.batch_root,a.out):
        q=path.resolve()
        if q==repo or repo in q.parents:
            raise ValueError("Unapproved audio must remain outside public repository")
    out=a.out.resolve()
    if out.exists():
        raise ValueError("Use a fresh output directory")
    manifest=read(a.targets)
    expected={t["id"]+"-"+v["id"]:(t,v) for t in manifest["targets"] for v in manifest["voices"]}
    assert len(expected)==1212
    seen={}
    model=None
    target_hash=sha(a.targets)
    for route in ("h1","h2"):
        for voice in ("zf_001","zm_009"):
            root=a.batch_root/(route+"-"+voice)
            report=read(root/"candidate-report.json")
            tech=read(root/"technical-report.json")
            count=364 if route=="h1" else 242
            assert tech["route"]==route and tech["voice"]==voice
            assert tech["verified"]==count and tech["expected"]==count
            assert len(report["records"])==count and report["target_hash"]==target_hash
            assert tech["reviewed"] is False and tech["rightsCleared"] is False
            if model is None: model=report["model_hashes"]
            assert model==report["model_hashes"]
            assert sha(root/"model-LICENSE")==model["LICENSE"]
            assert sha(root/"model-README.md")==model["README.md"]
            for r in report["records"]:
                key=r["id"]+"-"+r["voice"]
                assert key in expected and key not in seen
                t,v=expected[key]
                assert r["route"]==route and r["voice"]==voice
                assert r["sid"]==v["sid"] and r["text"]==t["text"] and r["expectedPinyin"]==t["expectedPinyin"]
                assert r["status"]=="candidate" and r["reviewed"] is False and r["rightsCleared"] is False
                assert r["file"]==key+".mp3"
                f=root/r["file"]
                assert f.is_file() and not f.is_symlink() and sha(f)==r["sha256"]
                probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(f)]))
                assert any(x["codec_name"]=="mp3" and x["sample_rate"]=="24000" and x["channels"]==1 for x in probe["streams"])
                assert float(probe["format"]["duration"])>0.08
                subprocess.run(["ffmpeg","-v","error","-i",str(f),"-f","null","-"],check=True)
                seen[key]=(r,f)
    assert set(seen)==set(expected)
    out.mkdir(parents=True)
    for key,(r,f) in seen.items():
        shutil.copy2(f,out/r["file"])
    (out/"candidate-report.json").write_text(json.dumps({"model_hashes":model,"target_hash":target_hash,"records":[r for r,f in seen.values()]},ensure_ascii=False,indent=2),encoding="utf-8")
    print("1212 candidate MP3 files verified; NOT reviewed, NOT released")
if __name__=="__main__":
    main()
