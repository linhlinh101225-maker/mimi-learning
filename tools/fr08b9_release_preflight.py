"""Private/offline release preflight. Never run with held audio in a public runner.
This checker does not confer rights or certify humans: trusted roster and decisions
must be verified outside this tool. No file copy, publication, or implicit approval.
"""
import hashlib,json,pathlib,re,subprocess
HEX=re.compile(r"^[0-9a-f]{64}$")
ID=re.compile(r"^(?:h[12]-\d{3}-(?:word|example)|office-\d{3}-(?:word|example)|unit-(?:h[12]|office)-\d{3}|office-supp-\d{3})$")
CHECKS=("lexicalContent","initials","finals","tones","contextualReading","prosody","technical")
def hash_bytes(b): return hashlib.sha256(b).hexdigest()
def evaluate(row, candidate, rights, reviews, detector, authorization, roster, evidence, audio):
    errors=[]
    ident=row.get("id");sha=candidate.get("sha256")
    if not isinstance(ident,str) or not ID.fullmatch(ident) or candidate.get("id")!=ident or candidate.get("text")!=row.get("text") or candidate.get("pinyin")!=row.get("pinyin") or not isinstance(sha,str) or not HEX.fullmatch(sha) or hash_bytes(audio)!=sha:
        errors.append("exact-target-or-hash")
    if row.get("candidateSha256") and row["candidateSha256"]!=sha: errors.append("historical-candidate-hash")
    if not audio or len(audio)>2097152 or candidate.get("size")!=len(audio): errors.append("size")
    def evidence_ok(ref):
        return isinstance(ref,str) and bool(HEX.fullmatch(ref)) and ref in evidence and hash_bytes(evidence[ref])==ref
    def trusted(rec,role):
        return isinstance(rec,dict) and rec.get("personId") in roster and role in roster[rec["personId"]].get("roles",[]) and roster[rec["personId"]].get("verified") is True and evidence_ok(rec.get("evidenceSha256"))
    def bound(rec):
        return isinstance(rec,dict) and rec.get("targetId")==ident and rec.get("audioSha256")==sha
    if not bound(rights) or not trusted(rights,"rights") or rights.get("publicLearningRedistribution") is not True or rights.get("voiceAndTrainingRights") is not True or rights.get("componentObligations") is not True or rights.get("curriculumRights") is not True or rights.get("checkpointLineage") is not True or not isinstance(rights.get("credit"),str) or not rights["credit"].strip():
        errors.append("rights")
    valid=[r for r in reviews if bound(r) and trusted(r,"independentMandarinReviewer") and r.get("independent") is True and all(r.get("checks",{}).get(k)=="PASS" for k in CHECKS)]
    people={r["personId"] for r in valid}
    if len(people)<2 or len({r["evidenceSha256"] for r in valid})<2 or any(bound(r) and r.get("decision") in ("FAIL","HOLD") for r in reviews):
        errors.append("independent-review")
    # Require actual positive/negative held-out counts, not naked percentages.
    try:
        tp,fn,fp,tn=(detector[k] for k in ("tp","fn","fp","tn"))
        valid_detector=all(type(n) is int and n>=0 for n in (tp,fn,fp,tn)) and tp+fn>0 and fp+tn>0 and tp/(tp+fn)>=.95 and fp/(fp+tn)<=.10 and detector.get("untouchedHeldOut") is True and trusted(detector,"detectorReviewer")
    except (KeyError,TypeError,ZeroDivisionError): valid_detector=False
    if not valid_detector: errors.append("detector-validation")
    if not bound(authorization) or not trusted(authorization,"releaseOwner") or authorization.get("learningRelease") is not True or authorization.get("commercialRelease") is not False or authorization.get("gateB")!="LOCKED":
        errors.append("owner-authorization")
    if candidate.get("freshDecodePassed") is not True: errors.append("fresh-decode")
    # Evidence and roles are not sufficient unless the private preflight also re-decodes actual bytes.
    if errors: return {"id":ident,"eligible":False,"blockers":errors}
    dec=subprocess.run(["ffmpeg","-hide_banner","-v","error","-xerror","-i","pipe:0","-f","null","-"],input=audio,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=15)
    if dec.returncode: return {"id":ident,"eligible":False,"blockers":["strict-decode"]}
    return {"id":ident,"eligible":True,"blockers":[],"entry":{"text":row["text"],"pinyin":row.get("pinyin"),"path":"audio/approved/"+ident+".mp3","sha256":sha,"rightsCleared":True,"independentReview":True,"learningApproved":True,"commercialApproved":False,"reviewerEvidence":sorted({r["evidenceSha256"] for r in valid}),"rightsEvidence":rights["evidenceSha256"],"credit":rights["credit"]}}
def current_status(root):
    root=pathlib.Path(root);q=json.loads((root/"audio/fr08b9-recovery-queue.json").read_text());a=json.loads((root/"audio/fr08b9-fresh-audit-summary.json").read_text());assert q["gateB"]==a["release"]["gateB"]=="LOCKED";assert len(q["rows"])==1000 and all(r["status"]=="HOLD" for r in q["rows"]);assert a["main"]["freshDecodePassed"]==988 and a["supplement"]["freshDecodePassed"]==270;return {"missing":len(q["rows"]),"approved":0,"gateB":"LOCKED","note":"No real trusted review/rights evidence supplied. No release."}
if __name__=="__main__": print(json.dumps(current_status(".")))
