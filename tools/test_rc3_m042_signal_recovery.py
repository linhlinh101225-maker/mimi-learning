import unittest,json
import rc3_m042_signal_recovery as m
class Tests(unittest.TestCase):
    def test_scope(self):
        s=json.loads(m.SOURCE.read_text()); inv=json.loads(m.batch.TARGETS.read_text())["targets"]
        self.assertEqual(len(m.selected(s,inv)),3)
        self.assertEqual({x[0]["id"] for x in m.selected(s,inv)},m.IDS)
        with self.assertRaises(ValueError):m.selected({"targets":s["targets"][:2]},inv)
    def test_variants(self):
        self.assertEqual(m.variants("都"),["都","都","都。","都！"])
    def test_signal(self):
        r=m.signal_evidence({"rms":.04,"clippedFraction":0,"durationSeconds":1,"reasons":[]},{"rms":.01,"durationSeconds":.5})
        self.assertEqual(r["rmsRatio"],4);self.assertAlmostEqual(r["rmsChangeDb"],12.0412,places=3)
        self.assertEqual(r["pronunciationStatus"],"UNRESOLVED")
    def test_hold(self):
        r=m.review_state({"signal":{"status":"MEASURED_ONLY"}})
        self.assertFalse(r["approved"]);self.assertEqual(r["status"],"HOLD")
        self.assertEqual(r["falseAlarmStatus"],"UNRESOLVED_NO_INDEPENDENT_LABEL")
if __name__=="__main__":unittest.main(verbosity=2)
