import io,unittest
import numpy as np
from PIL import Image,ImageDraw
import image_composition as c

def png(array):
 b=io.BytesIO();Image.fromarray(array.astype('uint8'),'RGB').save(b,'PNG');return b.getvalue()

class CarrierTests(unittest.TestCase):
 def setUp(self):c._CACHE.clear()
 def test_letterbox_and_sidebar_margins_remain_blocking(self):
  for axis in(0,1):
   a=np.full((400,400,3),240,dtype='uint8')
   if axis==0:a[112:288,:]=(30,55,80)
   else:a[:,112:288]=(30,55,80)
   result=c.inspect(png(a),role='detail')
   self.assertFalse(result['pass'],result)
   self.assertIn('BOXED_SMALL_PHOTO',{x['code']for x in result['issues']})
 def test_disconnected_highlights_are_not_added_to_real_carrier(self):
  # Identical bright pixels can be highlights enclosed in the photograph.
  width=40;height=40;mask=np.ones((height,width),dtype=bool)
  mask[:6,:]=False;mask[-6:,:]=False # 30% true letterbox background
  for y in(10,19,28):
   for x in(5,15,25):mask[y:y+5,x:x+5]=False
  result=c._carrier_background(mask.ravel().tolist(),width,height)
  self.assertEqual(result['fraction'],.30)
  self.assertGreater(float((~mask).mean()),.42)
 def test_same_blank_pixels_forming_a_true_carrier_still_count(self):
  mask=np.ones((40,40),dtype=bool);mask[:10,:]=False;mask[-10:,:]=False
  result=c._carrier_background(mask.ravel().tolist(),40,40)
  self.assertEqual(result['fraction'],.50);self.assertEqual(len(result['regions']),2)
 def test_enclosed_flat_product_panel_is_not_the_external_frame(self):
  mask=np.ones((40,40),dtype=bool);mask[3:37,3:37]=False
  self.assertEqual(c._carrier_background(mask.ravel().tolist(),40,40)['fraction'],0)
 def test_real_frame_around_a_small_photograph_remains_connected(self):
  mask=np.zeros((40,40),dtype=bool);mask[10:30,12:28]=True
  result=c._carrier_background(mask.ravel().tolist(),40,40)
  self.assertGreater(result['fraction'],.42);self.assertEqual(len(result['regions'][0]['canvasSides']),4)

if __name__=='__main__':unittest.main()
