import unittest, tempfile, hashlib
from pathlib import Path
from tankobon.fingerprint import fingerprint
class FingerprintTests(unittest.TestCase):
    def test_identical_files(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b = Path(folder)/'a.cbz', Path(folder)/'b.cbz'
            a.write_bytes(b'abc'); b.write_bytes(b'abc')
            self.assertEqual(fingerprint(a), fingerprint(b))
            self.assertEqual(fingerprint(a), hashlib.sha256(b'abc').hexdigest())
            b.write_bytes(b'abd'); self.assertNotEqual(fingerprint(a), fingerprint(b))
