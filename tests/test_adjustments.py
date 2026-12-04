import unittest
from PIL import Image
from tankobon.reader_engine.adjustments import adjust_image

class AdjustmentTests(unittest.TestCase):
    def test_rotation_and_brightness(self):
        image = Image.new('RGBA', (2, 3), (100, 80, 60, 200))
        result = adjust_image(image, 50, 90)
        self.assertEqual(result.size, (3, 2))
        self.assertEqual(result.getpixel((0, 0)), (50, 40, 30, 200))
        self.assertEqual(image.getpixel((0, 0)), (100, 80, 60, 200))
    def test_invalid_adjustments(self):
        with self.assertRaises(ValueError):
            adjust_image(Image.new('RGB', (1, 1)), 200, 0)
