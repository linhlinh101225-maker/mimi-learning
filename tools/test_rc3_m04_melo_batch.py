import json,pathlib,tempfile,unittest,hashlib
import rc3_m04_melo_batch as m
class Tests(unittest.TestCase):
    def test_manifest(self):
        t=json.loads(m.TARGETS.read_text())["targets"];b=m.plan(t)
        self.assertEqual(len(b[0]),54)
        self.assertEqual(len({x["id"] for v in b for x in v}),988)
        self.assertEqual(sum(map(len,b)),988)
        self.assertEqual(m.plan(t),b)
        self.assertTrue(all(x["id"] not in m.prior.PRIOR for x in b[0]))
    def test_lock(self):
        l=json.loads(m.LOCK.read_text())
        self.assertEqual(len(l["files"]),19);self.assertEqual(l["sid"],0)
        self.assertEqual(l["speed"],1.0)
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);(p/"file").write_bytes(b"test")
            m.verify_files(p,{"files":{"file":hashlib.sha256(b"test").hexdigest()}})
            with self.assertRaises(ValueError):m.verify_files(p,{"files":{"file":"0"*64}})
    def test_gate(self):
        r=m.release_state();self.assertEqual(r["gateB"],"LOCKED");self.assertEqual(r["released"],0);self.assertFalse(r["thresholds"]["validated"])
        self.assertEqual(r["thresholds"]["recallMin"],.95);self.assertEqual(r["thresholds"]["falseAlarmMax"],.10)
    def test_review(self):
        r=m.review({"id":"test","text":"你好"},{"sha256":"a"*64})
        self.assertIsNone(r["reviewer"]);self.assertEqual(r["status"],"PENDING")
    def test_reject_invalid_inventory(self):
        with self.assertRaises(ValueError):m.plan([])
if __name__=="__main__":unittest.main(verbosity=2)
