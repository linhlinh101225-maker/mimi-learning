"""Conditional surface-tone expectations, not acoustic or linguistic approval.
Requires explicit lexical tones and verified prosodic grouping from caller.
No automatic inference of phrase boundaries or neutral tones."""
import unittest
def expected_surface(chars,lexical,*,group_verified=False,yi_modes=None,bu_modes=None):
    if len(chars)!=len(lexical) or not chars or any(t not in (1,2,3,4,5) for t in lexical):raise ValueError("aligned lexical tones required")
    yi_modes=yi_modes or {};bu_modes=bu_modes or {}
    out=list(lexical);reasons=[]
    if not group_verified:return {"status":"hold","surface":None,"reasons":["prosodic_group_unverified"],"certified":False}
    for i,c in enumerate(chars):
        t=lexical[i];n=lexical[i+1] if i+1<len(chars) else None
        if t==5:reasons.append((i,"neutral_tone_acoustics_unverified"))
        if c=="一":
            mode=yi_modes.get(i)
            if mode=="ordinal_or_counting" and t==1:out[i]=1
            elif mode=="ordinary" and t==1 and n in (1,2,3,4):out[i]=2 if n==4 else 4
            else:reasons.append((i,"yi_context_unresolved"))
        if c=="不":
            mode=bu_modes.get(i)
            if mode=="ordinary" and t==4 and n in (1,2,3,4,None):out[i]=2 if n==4 else 4
            else:reasons.append((i,"bu_context_unresolved"))
    i=0
    while i<len(lexical):
        if lexical[i]!=3:i+=1;continue
        j=i+1
        while j<len(lexical) and lexical[j]==3:j+=1
        if j-i==2:out[i]=2
        elif j-i>=3:reasons.append((i,"three_or_more_third_tones_need_structure"))
        i=j
    return {"status":"hold" if reasons else "conditional_expectation","surface":None if reasons else out,"reasons":reasons,"certified":False}
class Tests(unittest.TestCase):
    def test_nihao(self):self.assertEqual(expected_surface("你好",[3,3],group_verified=True)["surface"],[2,3])
    def test_yi_four(self):self.assertEqual(expected_surface("一次",[1,4],group_verified=True,yi_modes={0:"ordinary"})["surface"],[2,4])
    def test_yi_one(self):self.assertEqual(expected_surface("一天",[1,1],group_verified=True,yi_modes={0:"ordinary"})["surface"],[4,1])
    def test_ordinal(self):self.assertEqual(expected_surface("第一",[4,1],group_verified=True,yi_modes={1:"ordinal_or_counting"})["surface"],[4,1])
    def test_bu_four(self):self.assertEqual(expected_surface("不是",[4,4],group_verified=True,bu_modes={0:"ordinary"})["surface"],[2,4])
    def test_bu_two(self):self.assertEqual(expected_surface("不行",[4,2],group_verified=True,bu_modes={0:"ordinary"})["surface"],[4,2])
    def test_chain_hold(self):self.assertEqual(expected_surface("我很好",[3,3,3],group_verified=True)["status"],"hold")
    def test_neutral_hold(self):self.assertEqual(expected_surface("妈妈",[1,5],group_verified=True)["status"],"hold")
    def test_unverified_hold(self):self.assertIsNone(expected_surface("你好",[3,3])["surface"])
    def test_yi_unknown_hold(self):self.assertIsNone(expected_surface("一天",[1,1],group_verified=True)["surface"])
    def test_bu_unknown_hold(self):self.assertIsNone(expected_surface("不是",[4,4],group_verified=True)["surface"])
    def test_no_certification(self):self.assertFalse(expected_surface("你好",[3,3],group_verified=True)["certified"])
if __name__=="__main__":unittest.main(verbosity=2)
