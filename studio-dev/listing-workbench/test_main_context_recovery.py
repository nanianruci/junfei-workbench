import unittest
from PIL import Image
from main_context_recovery import padded
class CompleteCanvasMargin(unittest.TestCase):
 def test_uniform_padding_keeps_complete_subject_and_aspect(self):
  source=Image.new('RGB',(1600,1600),'white')
  source.paste((12,34,56),(0,0,1600,1600))
  out,proof=padded(source)
  self.assertEqual(out.size,source.size)
  self.assertEqual(proof['paddingPixels'],64)
  self.assertEqual(proof['scaleX'],proof['scaleY'])
  self.assertEqual(proof['garmentPixelsCropped'],0)
  self.assertEqual(out.getpixel((800,800)),(12,34,56))
  self.assertEqual(out.getpixel((10,10)),(255,255,255))
  self.assertEqual(proof['newImageGenerations'],0)
 def test_does_not_rescue_non_square_generation(self):
  with self.assertRaises(ValueError):padded(Image.new('RGB',(1600,1200)))
if __name__=='__main__':unittest.main()
