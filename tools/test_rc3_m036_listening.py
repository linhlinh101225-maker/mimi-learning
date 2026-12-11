import base64,unittest
import rc3_m036_listening as m
class Tests(unittest.TestCase):
    def test_prior(self):
        self.assertEqual(len(m.PRIOR),12)
        self.assertEqual(sum(bool(x[1]) for x in m.PRIOR.values()),9)
    def test_review_template(self):
        row=m.reviewer_template({"candidateId":"R01","sha256":"a"*64})
        self.assertEqual(row["status"],"PENDING")
        self.assertIsNone(row["reviewerId"])
        self.assertIsNone(row["tone"])
    def test_blind_page(self):
        page=m.listening_html([{"generated":True,"candidateId":"R01","text":"<x>","sha256":"a"*64,"risk":"HIGH","speed":.85}],{"R01":b"test"})
        self.assertIn("&lt;x&gt;",page)
        self.assertIn("data:audio/mpeg;base64,",page)
        self.assertNotIn("HIGH",page)
        self.assertNotIn("0.85",page)
    def test_encrypt_round_trip(self):
        from cryptography.hazmat.primitives import hashes,serialization
        from cryptography.hazmat.primitives.asymmetric import rsa,padding
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        pub=key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
        r=m.encrypt_package(b"test-only-not-audio",pub)
        k=key.decrypt(base64.b64decode(r["wrappedKey"]),padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()),algorithm=hashes.SHA256(),label=None))
        self.assertEqual(AESGCM(k).decrypt(base64.b64decode(r["nonce"]),base64.b64decode(r["ciphertext"]),r["aad"].encode()),b"test-only-not-audio")
if __name__=="__main__":unittest.main(verbosity=2)
