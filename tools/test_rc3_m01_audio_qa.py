import unittest
import numpy as np
from rc3_m01_audio_qa import syllable,classify,pitch_features,mfcc,dtw,text_flags
class QA(unittest.TestCase):
    def test_pinyin(self):
        self.assertEqual(syllable("lǜ"),("lü",4))
        self.assertEqual(syllable("shí"),("shi",2))
        self.assertIsNone(syllable("ma"))
        self.assertIsNone(syllable("nǐ hǎo"))
    def test_shapes(self):
        for shape,tone in [([0,.2,.1,0,-.1],1),([-3,-2,-1,1,2],2),([1,-1,-3,-1,1],3),([3,2,0,-2,-4],4),([0,4,0,4,0],None)]:
            self.assertEqual(classify(shape),tone)
    def test_silence(self):
        self.assertEqual(pitch_features(np.zeros(8000))["status"],"hold")
        self.assertIsNone(mfcc(np.zeros(8000)))
    def test_dtw(self):
        a=np.array([[1.,2.],[2.,3.],[3.,4.]])
        self.assertEqual(dtw(a,a),0)
        self.assertGreater(dtw(a,a+2),0)
    def test_context_flags(self):
        f=text_flags({"id":"test","text":"你好！","pinyin":None})
        self.assertIn("missing_curriculum_pinyin",f["flags"])
        self.assertIn("possible_third_tone_sandhi",f["flags"])
        self.assertFalse(f["contextCertified"])
if __name__=="__main__":unittest.main()
