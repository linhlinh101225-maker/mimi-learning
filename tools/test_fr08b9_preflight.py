import unittest
from fr08b9_release_preflight import evaluate,hash_bytes,current_status
class PreflightTests(unittest.TestCase):
    def test_no_approval(self):
        b=b"synthetic-test-not-a-recording"
        row={"id":"office-supp-003","text":"test","pinyin":"test","candidateSha256":hash_bytes(b)}
        c={**row,"sha256":hash_bytes(b),"size":len(b),"freshDecodePassed":True}
        result=evaluate(row,c,{},[],{},{},{},{},b)
        self.assertFalse(result["eligible"])
        self.assertIn("rights",result["blockers"])
        self.assertIn("independent-review",result["blockers"])
        self.assertIn("detector-validation",result["blockers"])
        self.assertIn("owner-authorization",result["blockers"])
    def test_bad_bytes_and_identity(self):
        b=b"test"
        row={"id":"office-supp-003","text":"expected","pinyin":"expected","candidateSha256":"1"*64}
        c={"id":"office-supp-004","text":"wrong","pinyin":"wrong","sha256":"0"*64,"size":99,"freshDecodePassed":False}
        r=evaluate(row,c,{},[],{},{},{},{},b)
        self.assertFalse(r["eligible"])
        self.assertTrue({"exact-target-or-hash","historical-candidate-hash","size","fresh-decode"}<=set(r["blockers"]))
    def test_duplicate_review_and_bad_metrics(self):
        b=b"test"
        h=hash_bytes(b);e=b"synthetic-evidence";eh=hash_bytes(e)
        row={"id":"office-supp-003","text":"test","pinyin":"test","candidateSha256":h}
        c={**row,"sha256":h,"size":len(b),"freshDecodePassed":True}
        r={"personId":"fixture","evidenceSha256":eh,"targetId":row["id"],"audioSha256":h,"independent":True,"checks":{k:"PASS" for k in ("lexicalContent","initials","finals","tones","contextualReading","prosody","technical")}}
        roster={"fixture":{"verified":True,"roles":["independentMandarinReviewer","detectorReviewer"]}}
        result=evaluate(row,c,{},[r,r],{"personId":"fixture","evidenceSha256":eh,"tp":94,"fn":6,"fp":0,"tn":100,"untouchedHeldOut":True},{},roster,{eh:e},b)
        self.assertFalse(result["eligible"]);self.assertIn("independent-review",result["blockers"]);self.assertIn("detector-validation",result["blockers"])
    def test_current_gate(self):
        self.assertEqual(current_status(".")["approved"],0)
if __name__=="__main__": unittest.main()
