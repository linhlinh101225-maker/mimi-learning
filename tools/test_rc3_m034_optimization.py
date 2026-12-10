import unittest
from types import SimpleNamespace as N
import rc3_m034_optimization as q

class Tests(unittest.TestCase):
    def test_missing_aggregate(self):
        self.assertEqual(q.aggregate([None,None]),[0.,0.,0.,0.])
        self.assertEqual(q.aggregate([None,2.]),[2.,2.,2.,.5])
    def test_contrast(self):
        result=N(contrast=lambda w,p:{"prob":.25,"margin":-2.})
        v=q.phone_features(result,0,0,[N(prob=.8,start=.1,end=.2)])
        self.assertEqual(v[0],.8)
        self.assertEqual(v[4],.25)
        self.assertEqual(v[8],-2.)
    def test_hold(self):
        row={"syllables":[{"hasInitial":False,"features":{"tone":None}}]}
        self.assertIsNone(q.unit_vector(row,"tone"))
        self.assertIsNone(q.unit_vector(row,"phoneme_consonant"))
    def test_group_calibration(self):
        d="tone"
        rows=[{"speaker":str(i),"labels":{d:y},"scores":{d:.5},
               "syllables":[{"hasInitial":True,"features":{d:[float(y)]}}]}
              for i in range(8) for y in (0,1) for j in range(8)]
        r=q.fit_dimension(rows,rows,d)
        self.assertEqual(r["status"],"DIAGNOSTIC_ONLY")
        self.assertGreaterEqual(r["optimizedFrozenThreshold"]["recall"],.95)
        self.assertLessEqual(r["optimizedFrozenThreshold"]["conservativeFpr"],.10)
    def test_tiny_pool(self):
        self.assertEqual(q.fit_dimension([],[],"tone")["status"],"HOLD_NO_FEATURES")
if __name__=="__main__":unittest.main(verbosity=2)
