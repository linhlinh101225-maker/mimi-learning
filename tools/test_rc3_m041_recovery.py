import unittest,io,zipfile,json,tempfile,pathlib
from unittest.mock import patch
import rc3_m041_recovery as m
class Tests(unittest.TestCase):
    def test_candidates(self):
        self.assertEqual(m.candidates("都"),["都","都","都。","都！","都，"])
        self.assertEqual(m.candidates("我们"),["我们","我们"])
    def test_categories(self):
        self.assertEqual(m.classify(["tone diagnostic flag","phoneme_consonant diagnostic flag"],[],True,True),["INITIAL_REVIEW","TONE_REVIEW"])
        self.assertIn("PRODUCTION_FAILURE",m.classify(["invalid signal"],[],False,False))
        self.assertIn("DIAGNOSTIC_UNAVAILABLE",m.classify([],[],True,False))
    def test_pack(self):
        data=b"test fixture only";row={"targetId":"x","generated":True,"sha256":m.batch.digest_bytes(data)}
        with patch.object(m.prior,"encrypt_package",side_effect=lambda b:b):
            raw=m.pack([row],{"x":data},[],{"gateB":"LOCKED"})
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                self.assertEqual(z.read("audio/x.mp3"),data)
                self.assertEqual(json.loads(z.read("manifest.json"))["gateB"],"LOCKED")
            with self.assertRaises(ValueError):m.pack([row],{"x":b"wrong"},[],{})
            with self.assertRaises(ValueError):m.pack([row],{},[],{})
    def test_failed_recovery_bounded(self):
        class Empty:
            def generate(self,*args,**kwargs):
                return type("Audio",(),{"samples":[],"sample_rate":24000})()
        with tempfile.TemporaryDirectory() as d:
            p,a=m.recover(Empty(),{"text":"都"},{"sid":0,"speed":1.0},pathlib.Path(d))
            self.assertIsNone(p);self.assertEqual(len(a),5)
            self.assertTrue(all(not x["success"] for x in a))
if __name__=="__main__":unittest.main(verbosity=2)
