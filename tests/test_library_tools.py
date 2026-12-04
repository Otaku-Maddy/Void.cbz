import tempfile
import unittest
from pathlib import Path
from io import BytesIO
from PIL import Image
from tankobon.library_tools import discover_archives, encode_cover

class LibraryToolsTests(unittest.TestCase):
    def test_recursive_discovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'nested').mkdir()
            archive = root/'nested'/'Manga.CBZ'
            archive.touch()
            (root/'ignore.txt').touch()
            self.assertEqual(discover_archives([root, archive]), [str(archive.resolve())])
    def test_cover_encoding(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'cover.png'
            Image.new('RGB', (800, 1200)).save(path)
            with Image.open(BytesIO(encode_cover(path))) as image:
                self.assertEqual(image.size, (400, 600))
            path.write_bytes(b'invalid')
            with self.assertRaises(Exception):
                encode_cover(path)
