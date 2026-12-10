import unittest
from types import SimpleNamespace as N
import rc3_m032_phone_engine as q

class Tests(unittest.TestCase):
    def test_hold_metrics(self):
        r=q.summarize([{"labels":dict.fromkeys(q.DIMS,1),"scores":dict.fromkeys(q.DIMS,.1)},
                       {"labels":dict.fromkeys(q.DIMS,0),"scores":{}}])["tone"]
        self.assertEqual(r["held"],1)
        self.assertEqual(r["conservativeRecall"],1)
        self.assertEqual(r["conservativeFalseAlarmRate"],1)
    def test_all_hold(self):
        r=q.summarize([{"labels":dict.fromkeys(q.DIMS,1),"scores":{}}])["tone"]
        self.assertEqual(r["scored"],0)
        self.assertNotIn("conditionalMetrics",r)
    def test_map_and_gold(self):
        ref=N(words=[N(text="你",syllables=(0,1),phones=(0,2))],
              syllables=[N(text="你",phones=(0,2))],
              phones=[N(ipa="n",is_nucleus=False),N(ipa="i",is_nucleus=True)])
        result=N(words=[N(text="你",syllables=[N(text="你",start=.1,end=.3,tone_expected=3,tone_heard=2,tone_prob=.1)],
                          phones=[N(ipa="n",prob=.8),N(ipa="i",prob=.9)])])
        u=q.map_units(ref,result,{"n"})
        self.assertEqual(u[0]["scores"],{"tone":.1,"phoneme_consonant":.8,"phoneme_vowel":.9})
        gold=q.match_gold({"words":[{"text":"你","tone":0,"phoneme_consonant":1,"phoneme_vowel":1}]},u)
        self.assertEqual(gold[0]["labels"]["tone"],1)
        with self.assertRaises(ValueError):q.match_gold({"words":[{"text":"好","tone":1,"phoneme_consonant":1,"phoneme_vowel":1}]},u)
        result.words[0].phones[0].ipa="l"
        with self.assertRaises(ValueError):q.map_units(ref,result,{"n"})
    def test_invalid_probability(self):
        for x in (float("nan"),-1,2):
            with self.assertRaises(ValueError):q.prob(x)
if __name__=="__main__":unittest.main(verbosity=2)
