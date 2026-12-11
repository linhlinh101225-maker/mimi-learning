"""M05-A: recover the single failed target, never resynthesize other IDs."""
import argparse,pathlib
import rc3_m044_persistent as m
ID="office-113-word"
TEXT="以下是本周工作总结。"
original_plan=m.batch.plan
def only_failed(targets):
    selected=[t for t in targets if t["id"]==ID]
    if len(selected)!=1 or selected[0]["text"]!=TEXT:raise ValueError("target mismatch")
    return [selected]
def variants(text):
    if text!=TEXT:raise ValueError("unexpected target")
    return [text]*4+[text[:-1]+"！",text[:-1]+"，",text[:-1]]
def run(out):
    m.batch.plan=only_failed
    m.candidates=variants
    m.run(out,0)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=pathlib.Path,required=True);run(p.parse_args().out)
