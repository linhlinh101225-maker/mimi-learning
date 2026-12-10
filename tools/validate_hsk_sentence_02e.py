"""Sentence reference cross-check, not an evaluation of recorded speech.
pypinyin MIT; CC-CEDICT CC BY-SA 4.0 (MDBG and contributors), use only
comparison statistics and Pinyin reference, do not export dictionary definitions.
"""
import argparse, collections, gzip, json, pathlib, re, unicodedata, hashlib
from pypinyin import lazy_pinyin, Style

def norm(x):
    return unicodedata.normalize("NFC",x.casefold()).replace("u:","v").replace("ü","v").replace(" ","").replace("'","").replace("-","")

def py(s,sandhi=False):
    return lazy_pinyin(s,style=Style.TONE3,neutral_tone_with_five=True,tone_sandhi=sandhi,errors=lambda s:list(s))

def segment(s,d):
    # Minimize unknown characters first; prefer fewer (longer) spans second.
    n=len(s)
    best=[None]*(n+1)
    best[n]=(0,0,[])
    for i in range(n-1,-1,-1):
        opts=[]
        for j in range(i+1,n+1):
            w=s[i:j]
            if w in d or j==i+1:
                unknown,spans,tail=best[j]
                opts.append((unknown+(w not in d),spans+1,[(i,j,w)]+tail))
        best[i]=min(opts,key=lambda a:(a[0],a[1],-len(a[2][0][2])))
    return best[0][2]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--cedict",required=True,type=pathlib.Path)
    a=p.parse_args()
    dic=collections.defaultdict(set)
    with gzip.open(a.cedict,"rt",encoding="utf-8") as f:
        for line in f:
            m=re.match(r"^\S+ (\S+) \[([^\]]+)\] /",line)
            if m: dic[m[1]].add(norm(m[2]))
    assert len(dic)>50000
    assert py("中国")==["zhong1","guo2"]
    data=json.loads(pathlib.Path("audio/production-targets.json").read_text())
    counts=collections.Counter()
    for t in (x for x in data["targets"] if x["kind"]=="example"):
        chunks=re.findall(r"[\u3400-\u9fff]+",t["text"])
        assert chunks and not re.search(r"[a-zA-Z0-9]",t["text"])
        flags=[]
        refs=[]
        for chunk in chunks:
            lexical=py(chunk)
            contextual=py(chunk,True)
            assert len(lexical)==len(contextual)==len(chunk)
            refs.append({"lexical":lexical,"contextual":contextual})
            for i,j,w in segment(chunk,dic):
                counts["spans"]+=1
                l=norm("".join(lexical[i:j]))
                c=norm("".join(contextual[i:j]))
                status="lexical_match" if l in dic.get(w,()) else "contextual_match" if c in dic.get(w,()) else "no_entry" if w not in dic else "reference_disagreement"
                counts[status]+=1
                if status in ("reference_disagreement","no_entry"):
                    flags.append({"span":w,"lexical":l,"contextual":c,"status":status})
        counts["sentences"]+=1
        counts["all_spans_match" if not flags else "requires_review"]+=1
        print("SENTENCE_REF",t["id"],json.dumps({"refs":refs,"flags":flags},ensure_ascii=False),flush=True)
    assert counts["sentences"]==303
    print("SENTENCE_RESULT",json.dumps(dict(counts),sort_keys=True))
    print("CEDICT_SHA256",hashlib.sha256(a.cedict.read_bytes()).hexdigest())
if __name__=="__main__":
    main()
