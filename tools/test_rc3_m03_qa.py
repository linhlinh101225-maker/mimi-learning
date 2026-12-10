import pathlib,tempfile,unittest
from unittest.mock import patch
import numpy as np
import rc3_m03_acoustic_qa as qa
import rc3_m03_candidate_qa as mp3

class Tests(unittest.TestCase):
    def test_metrics(self):
        m=qa.metrics([0,0,1,1],[.1,.9,.1,.9],.5)
        self.assertEqual((m["trueError"],m["missedError"],m["falseAlarm"],m["trueCorrect"]),(1,1,1,1))
        self.assertEqual(m["errorRecall"],.5)
    def test_threshold(self):
        m=qa.threshold(np.array([0,0,1,1]),np.array([.1,.2,.8,.9]))
        self.assertEqual((m["errorRecall"],m["falseAlarmRate"]),(1.,0.))
    def test_threshold_tradeoff(self):
        m=qa.threshold(np.array([0,0,1,1]),np.array([.9,.8,.1,.2]))
        self.assertEqual((m["errorRecall"],m["falseAlarmRate"]),(1.,1.))
    def test_missing_candidate(self):
        with tempfile.TemporaryDirectory() as t:
            r=mp3.audit(pathlib.Path(t),{"candidates":[{"id":"a","path":"missing.mp3"}]})
            self.assertEqual(r["gateB"],"LOCKED")
            self.assertEqual(r["released"],0)
            self.assertFalse(r["candidates"][0]["approved"])
            self.assertEqual(r["candidates"][0]["status"],"HOLD")
    def test_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):mp3.audit(pathlib.Path(t),{"candidates":[{"id":"a"},{"id":"a"}]})
    def test_empty_not_approved(self):
        with tempfile.TemporaryDirectory() as t:
            r=mp3.audit(pathlib.Path(t),{"candidates":[]})
            self.assertEqual(r["independentApproved"],0)
            self.assertEqual(r["commercialApproved"],0)
if __name__=="__main__":unittest.main(verbosity=2)
