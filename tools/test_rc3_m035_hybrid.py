import unittest
import rc3_m035_hybrid_pilot as h
class Tests(unittest.TestCase):
    def test_pilot(self):
        rows=[{"id":f"{r}-{k}-{i}","route":r,"kind":k,"text":"你好"} for r in ("h1","h2") for k in ("word","example") for i in range(5)]
        p=h.pilot(rows);self.assertEqual(len(p),12);self.assertEqual(len({t["id"] for t in p}),12)
    def test_risk(self):
        self.assertEqual(h.risk(["flag"],[]),"HIGH")
        self.assertEqual(h.risk([],["context"]),"CONTEXT_REVIEW")
        self.assertEqual(h.risk([],[]),"REVIEW_REQUIRED")
    def test_review_not_approved(self):
        r=h.review_packet({"id":"x","text":"你好"},"a"*64)
        self.assertIsNone(r["reviewer1"]);self.assertIsNone(r["tone"]);self.assertFalse(r["licenseVerified"]);self.assertEqual(r["status"],"HOLD_EXTERNAL_REVIEW")
if __name__=="__main__":unittest.main(verbosity=2)
