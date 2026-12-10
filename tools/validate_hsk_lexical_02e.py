"""02E lexical reference screen. No audio approval; no external dictionary audio.
CC-CEDICT (CC BY-SA 4.0): https://www.mdbg.net/chinese/dictionary?page=cc-cedict
pypinyin (MIT): https://github.com/mozillazg/python-pinyin
Only comparisons and statuses are exported, not definitions or a dictionary.
"""
import argparse, collections, hashlib, json, pathlib, re, unicodedata, gzip
from pypinyin import lazy_pinyin, Style
from pypinyin.contrib.tone_convert import to_tone3

def norm(s):
    return unicodedata.normalize("NFC", s.lower()).replace("u:", "v").replace("ü","v").replace("'", "").replace(" ", "").replace("-", "")

def to_num(xs):
    return norm("".join(to_tone3(x.lower(),neutral_tone_with_five=True) for x in xs))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--cedict",type=pathlib.Path,required=True)
    a=p.parse_args()
    manifest=json.loads(pathlib.Path("audio/production-targets.json").read_text())
    split=json.loads(pathlib.Path("web-update01-data.js").read_text().split("const MIMI_PRON_SPLIT=",1)[1].strip().rstrip(";"))
    words=[t for t in manifest["targets"] if t["kind"]=="word"]
    assert len(words)==303
    expected_by_id={}
    for route in ("h1","h2"):
        targets=[t for t in words if t["route"]==route]
        assert len(targets)==len(split[route])
        for t,syllables in zip(targets,split[route]):
            assert norm("".join(syllables))==norm(t["expectedPinyin"])
            expected_by_id[t["id"]]=to_num(syllables)
    assert to_num(["Zhōng","guó"])=="zhong1guo2"
    assert to_num(["Hàn","yǔ"])=="han4yu3"
    assert to_num(["nǎr"])=="nar3"
    dic=collections.defaultdict(set)
    with gzip.open(a.cedict,"rt",encoding="utf-8") as f:
        for line in f:
            m=re.match(r"^\S+ (\S+) \[([^\]]+)\] /",line)
            if m: dic[m[1]].add(norm(m[2]))
    assert len(dic)>50000
    counts=collections.Counter()
    for t in manifest["targets"]:
        han=t["text"]
        py=lazy_pinyin(han,style=Style.TONE3,neutral_tone_with_five=True,errors=lambda x:list(x))
        if t["kind"]=="word":
            expected=expected_by_id[t["id"]]
            raw=norm("".join(py))
            pp="match" if expected==raw else "different"
            cc="match" if expected in dic.get(han,()) else "different" if han in dic else "no_exact_entry"
            counts["word_pypinyin_"+pp]+=1
            counts["word_cedict_"+cc]+=1
            counts["word_both_match"]+=int(pp==cc=="match")
            if pp!= "match" or cc!="match":
                if "儿" in han and expected.endswith(tuple("r"+str(i) for i in range(1,6))): reason="erhua_not_same_as_character_reading"
                elif ("一" in han or "不" in han): reason="possible_contextual_sandhi"
                elif re.sub(r"[1-5]","",expected)==re.sub(r"[1-5]","",raw) and expected!=raw and ("5" in expected or "5" in raw): reason="possible_neutral_tone_variant"
                elif pp=="different" and cc=="match": reason="alternate_reading_supported_by_cedict"
                elif pp=="match" and cc=="different": reason="reference_reading_disagreement"
                elif cc=="no_exact_entry": reason="no_exact_dictionary_entry"
                else: reason="unresolved_reference_disagreement"
                counts["review_"+reason]+=1
                print("LEX_REVIEW",t["id"],reason,flush=True)
            print("LEX",t["id"],pp,cc,json.dumps({"expected":expected,"pypinyin":raw},ensure_ascii=False),flush=True)
        else:
            # No locked sentence pinyin exists; only coverage, not a correctness claim.
            chars=[x for x in han if "\u3400"<=x<="\u9fff"]
            covered=sum(x in dic for x in chars)
            unresolved=any("\u3400"<=c<="\u9fff" for c in "".join(py))
            counts["example_pypinyin_coverage"]+=int(not unresolved)
            counts["example_cedict_character_coverage"]+=int(covered==len(chars))
            counts["examples"]+=1
            print("SENTENCE",t["id"],"dictionary_chars",covered,len(chars),"pypinyin_resolved",not unresolved,flush=True)
    print("CEDICT_SHA256",hashlib.sha256(a.cedict.read_bytes()).hexdigest())
    print("LEXICAL_RESULT",json.dumps(dict(counts),sort_keys=True))
if __name__=="__main__":
    main()
