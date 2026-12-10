import unittest
import rc3_m033_calibration as c
D="tone"
def row(y,p):
    return {"labels":{D:y},"scores":{D:p}}
class Tests(unittest.TestCase):
    def test_feasible(self):
        r=c.fit([row(1,.1)]*40+[row(0,.9)]*40,D)
        self.assertEqual(r["status"],"DEV_TARGET_MET")
        self.assertGreaterEqual(r["development"]["recall"],.95)
        self.assertLessEqual(r["development"]["conservativeFpr"],.10)
    def test_infeasible(self):
        r=c.fit([row(1,.5)]*40+[row(0,.5)]*40,D)
        self.assertIsNone(r["threshold"])
    def test_small_sample(self):
        self.assertIsNone(c.fit([row(1,.1),row(0,.9)],D)["threshold"])
    def test_holds(self):
        m=c.stats([row(1,None),row(1,.1),row(0,None),row(0,.9)],D,.5)
        self.assertEqual((m["recall"],m["conservativeFpr"]),(.5,.5))
    def test_no_initial(self):
        self.assertFalse(c.applicable({"syllables":[{"hasInitial":False}]},"phoneme_consonant"))
        self.assertTrue(c.applicable({},"phoneme_consonant"))
if __name__=="__main__":unittest.main(verbosity=2)
