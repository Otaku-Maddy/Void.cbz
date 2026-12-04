import unittest
from tankobon.version import APP_NAME, VERSION, MILESTONE, STORAGE_NAME

class VersionTests(unittest.TestCase):
    def test_release_identity(self):
        self.assertEqual(APP_NAME, 'Void.cbz')
        self.assertEqual(STORAGE_NAME, 'Tankobon')
        self.assertEqual(VERSION, '1.0.0')
        self.assertEqual(MILESTONE, '6H')
