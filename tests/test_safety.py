import unittest, tempfile, zipfile
from pathlib import Path
from io import BytesIO
from PIL import Image
from tankobon.archive import get_pages, read_cover
from tankobon.cache import PixmapCache

class Pix:
    def width(self): return 10
    def height(self): return 10
    def depth(self): return 32

class Tests(unittest.TestCase):
    def test_cache(self):
        c=PixmapCache(800)
        c[1]=Pix(); c[2]=Pix(); c[1]; c[3]=Pix()
        self.assertNotIn(2,c); self.assertIn(1,c); self.assertEqual(c.bytes,800)
        c.clear(); self.assertEqual(c.bytes,0)
    def test_archive(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.cbz'; buf=BytesIO(); Image.new('RGB',(20,30)).save(buf,'PNG')
            with zipfile.ZipFile(p,'w') as z:
                for n in ['10.png','2.png']: z.writestr(n,buf.getvalue())
            self.assertEqual(get_pages(p),['2.png','10.png']); self.assertEqual(read_cover(p)[1],2)
            with zipfile.ZipFile(p,'a') as z: z.writestr('../bad.png',b'x')
            with self.assertRaises(ValueError): get_pages(p)
    def test_invalid_image(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.cbz'
            with zipfile.ZipFile(p,'w') as z: z.writestr('1.png',b'not an image')
            with self.assertRaises(OSError): read_cover(p)
