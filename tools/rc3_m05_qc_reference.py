"""QC-001: lexical reading candidates for all targets; no acoustic or human approval."""
import argparse,collections,json,pathlib,re,hashlib
from pypinyin import pinyin,lazy_pinyin,Style
from pypinyin.contrib.tone_convert import to_tone3
ROOT=pathlib.Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit():
    source=ROOT/"audio/qa-02g1-all-targets.json"
    ledger=ROOT/"audio/qa-02-rc3-m044-ledger.json"
    targets=json.loads(source.read_text())["targets"]
    stored=json.loads(ledger.read_text())
    assert len(targets)==988==len({t["id"] for t in targets})
    assert set(stored["verifiedTargets"])=={t["id"] for t in targets}
    assert stored["gateB"]=="LOCKED" and stored["released"]==0
    rows=[]
    for t in targets:
        text=t["text"]; chars=re.findall(r"[\u3400-\u9fff]",text)
        # Preserve original punctuation and context in dictionary lookup.
        readings=lazy_pinyin(text,style=Style.TONE3,neutral_tone_with_five=True,errors=lambda _:[])
        alternatives=[pinyin(c,style=Style.TONE3,heteronym=True,neutral_tone_with_five=True)[0] for c in chars]
        supplied=t.get("pinyin"); flags=[]
        if not supplied:flags.append("curriculum_reference_missing")
        else:
            tokens=re.findall(r"[A-Za-z\u00c0-\u024f\u0300-\u036füÜvV:]+[1-5]?",supplied)
            norm=[to_tone3(s.lower(),neutral_tone_with_five=True) for s in tokens]
            if len(norm)!=len(readings):flags.append("curriculum_token_alignment_unverified")
            elif norm!=readings:flags.append("dictionary_curriculum_disagreement")
        if len(chars)!=len(readings):flags.append("dictionary_alignment_unverified")
        if any(len(a)>1 for a in alternatives):flags.append("polyphone_context_review")
        if "一" in text or "不" in text:flags.append("yi_bu_context_review")
        if any(x.endswith("5") for x in readings):flags.append("neutral_tone_review")
        if any(a.endswith("3") and b.endswith("3") for a,b in zip(readings,readings[1:])):flags.append("third_tone_group_review")
        rows.append({"id":t["id"],"route":t["route"],"kind":t["kind"],"text":text,
                     "sha256":stored["verifiedTargets"][t["id"]],"curriculumPinyin":supplied,
                     "dictionaryLexicalCandidates":readings,
                     "characters":chars,"characterReadingAlternatives":alternatives,
                     "flags":flags,"verifiedSurfacePinyin":None,"independentReviewer":None,
                     "acousticApproved":False,"rightsCleared":False,"status":"HOLD"})
    report={"sourceSha256":sha(source),"ledgerSha256":sha(ledger),"planned":len(rows),
            "dictionaryCandidates":sum(bool(r["dictionaryLexicalCandidates"]) for r in rows),
            "aligned":sum("dictionary_alignment_unverified" not in r["flags"] for r in rows),
            "flags":dict(collections.Counter(f for r in rows for f in r["flags"])),
            "independentApproved":0,"rightsCleared":0,"released":0,"gateB":"LOCKED",
            "limitations":["Dictionary predictions are lexical suggestions, not verified surface readings or independent audio evidence.",
                           "No automatic rewriting of curriculum, synthesis, or release."],"rows":rows}
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=pathlib.Path,required=True);a=p.parse_args()
    r=audit();a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(r,ensure_ascii=False,indent=2))
    print("M05_QC001",json.dumps({k:v for k,v in r.items() if k!="rows"},ensure_ascii=False))
