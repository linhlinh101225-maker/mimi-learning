import json,unittest
import rc3_m044_persistent as m
class Tests(unittest.TestCase):
    def test_seed_and_resume(self):
        ledger=json.loads(m.LEDGER.read_text());inv=json.loads(m.batch.TARGETS.read_text())["targets"]
        self.assertEqual(len(ledger["verifiedTargets"]),12)
        self.assertEqual(len(m.pending(inv,ledger)),976)
        self.assertEqual(len(m.pending(m.batch.plan(inv)[0],ledger)),54)
        self.assertEqual(m.pending([{"id":"x"}],{"verifiedTargets":{"x":"a"*64}}),[])
    def test_bad_ledger(self):
        with self.assertRaises(ValueError):m.pending([{"id":"x"}],{"verifiedTargets":{"x":"not-hash"}})
        with self.assertRaises(ValueError):m.pending([{"id":"x"},{"id":"x"}],{"verifiedTargets":{}})
    def test_public_key(self):
        self.assertEqual(m.batch.digest_bytes(m.PUBLIC.read_bytes()),m.KEY_FINGERPRINT)
        from cryptography.hazmat.primitives import serialization
        self.assertEqual(serialization.load_pem_public_key(m.PUBLIC.read_bytes()).key_size,3072)
if __name__=="__main__":unittest.main(verbosity=2)
