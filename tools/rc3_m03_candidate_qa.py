"""Read-only candidate MP3 checks; never approves or publishes audio."""
import argparse, hashlib, json, math, pathlib, re, subprocess
import numpy as np
from rc3_m01_audio_qa import read_audio
from rc3_m02_audio_qa import contour_v2
from rc3_m02_sandhi import expected_surface

def inspect(root,row):
    out={"id":row.get("id"),"status":"HOLD","reasons":[],"syllables":[],"approved":False}
    reasons=out["reasons"]
    try:
        p=(root/row["path"]).resolve(strict=True)
        if not p.is_relative_to(root) or p.suffix.lower()!=".mp3": raise ValueError("invalid candidate path")
        if not re.fullmatch(r"[a-f0-9]{64}",row["sha256"]) or hashlib.sha256(p.read_bytes()).hexdigest()!=row["sha256"]:raise ValueError("hash mismatch")
        if not row.get("generator") or not row.get("generatorRevision") or not row.get("licenseEvidence"):reasons.append("missing provenance or license evidence")
        x=read_audio(p)
        duration=len(x)/16000
        out["durationSeconds"]=duration
        out["rms"]=float(np.sqrt(np.mean(x*x)))
        out["clippedFraction"]=float(np.mean(np.abs(x)>=.999))
        if out["rms"]<.002:reasons.append("silence or low signal")
        if out["clippedFraction"]>.001:reasons.append("possible clipping")
        # Never guess syllable boundaries. Caller supplies externally reviewed annotations.
        seg=row.get("segments",[])
        chars=row.get("characters","")
        tones=row.get("lexicalTones",[])
        if not seg or not row.get("alignmentEvidence") or len(seg)!=len(chars) or len(chars)!=len(tones):
            reasons.append("missing aligned syllable evidence");return out
        surf=expected_surface(chars,tones,group_verified=row.get("prosodicGroupVerified") is True,
            yi_modes={int(k):v for k,v in row.get("yiModes",{}).items()},bu_modes={int(k):v for k,v in row.get("buModes",{}).items()})
        if surf["surface"] is None:reasons.append("unresolved surface tone context");return out
        end=0.
        for i,s in enumerate(seg):
            a,b=float(s["start"]),float(s["end"])
            if not math.isfinite(a) or not math.isfinite(b) or not end<=a<b<=duration:raise ValueError("invalid syllable boundaries")
            end=b; y=x[round(a*16000):round(b*16000)]
            predicted=contour_v2(y) if len(y)>=1920 else None
            exp=surf["surface"][i]
            state="HOLD" if predicted is None else "CONSISTENT" if predicted==exp else "MISMATCH"
            out["syllables"].append({"index":i,"expected":exp,"diagnosticTone":predicted,"status":state})
            if state!="CONSISTENT":reasons.append("syllable "+str(i)+": "+state)
        reasons.append("segmental and independent expert validation still required")
    except (KeyError,TypeError,ValueError,OSError,subprocess.CalledProcessError) as e:reasons.append(type(e).__name__+": "+str(e))
    return out

def audit(root,manifest):
    root=root.resolve(strict=True)
    rows=manifest["candidates"]
    if not isinstance(rows,list):raise ValueError("candidates must be list")
    ids=[r.get("id") for r in rows]
    if any(not isinstance(i,str) or not i for i in ids) or len(set(ids))!=len(ids):raise ValueError("missing or duplicate candidate IDs")
    return {"stage":"internal-diagnostic-only","gateB":"LOCKED","candidates":[inspect(root,r) for r in rows],"independentApproved":0,"commercialApproved":0,"released":0}

def main():
    p=argparse.ArgumentParser();p.add_argument("--root",type=pathlib.Path,required=True);p.add_argument("--manifest",type=pathlib.Path,required=True);p.add_argument("--out",type=pathlib.Path,required=True);a=p.parse_args()
    result=audit(a.root,json.loads(a.manifest.read_text()));a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print("M03_CANDIDATE_SUMMARY",json.dumps({"candidates":len(result["candidates"]),"held":len(result["candidates"]),"gateB":"LOCKED","released":0}))
if __name__=="__main__":main()
