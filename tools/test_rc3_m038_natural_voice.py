import unittest
import rc3_m038_natural_voice as m
class Tests(unittest.TestCase):
    def test_voices(self):
        v=m.select_voices(["voices/zf_001.pt","voices/zf_003.pt","voices/zf_002.pt","voices/zm_010.pt","voices/zm_002.pt"])
        self.assertEqual(v["kokoro_female"],"voices/zf_002.pt")
        self.assertEqual(v["kokoro_male"],"voices/zm_002.pt")
    def test_id(self):
        self.assertEqual(len({m.blind_id(str(i),a) for i in range(12) for a in m.ARMS}),48)
    def test_review_hold(self):
        r=m.review_row({"candidateId":"V1","sha256":"a"*64})
        self.assertIsNone(r["naturalness1to5"]);self.assertIsNone(r["reviewerId"])
        self.assertEqual(r["status"],"PENDING")
    def test_page_blind(self):
        page=m.listening_page([{"id":"x","text":"<test>"}],[{"targetId":"x","generated":True,"candidateId":"V1","sha256":"a"*64,"arm":"melo_female"}],{"V1":b"test"})
        self.assertIn("&lt;test&gt;",page);self.assertNotIn("melo_female",page)
        self.assertIn("data:audio/mpeg;base64,",page)
if __name__=="__main__":unittest.main(verbosity=2)
