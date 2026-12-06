import unittest
import numpy as np
from PIL import Image
from source_pattern_anchor import extract

class RealPatternAnchor(unittest.TestCase):
    def fixture(self):
        array=np.arange(400*400*4,dtype=np.uint8).reshape(400,400,4)
        return Image.fromarray(array,'RGBA'),{'layout':'detail','sourceIndex':1,'sourceCrop':[.1,.2,.5,.4]}
    def test_returned_plan_region_is_exact_original_pixels_without_resampling(self):
        image,shot=self.fixture();before=np.array(image);anchor,box,receipt=extract(image,shot)
        self.assertEqual(box,(40,80,240,240));np.testing.assert_array_equal(np.array(anchor),before[80:240,40:240]);np.testing.assert_array_equal(np.array(image),before)
        self.assertFalse(receipt['resized']);self.assertFalse(receipt['retouched']);self.assertFalse(receipt['agentSelectedCoordinates'])
    def test_no_invented_region_or_non_detail_fallback(self):
        image,shot=self.fixture()
        for change in (lambda s:s.update(layout='feature'),lambda s:s.pop('sourceCrop'),lambda s:s.update(sourceCrop=[-.1,0,.5,.5]),lambda s:s.update(sourceCrop=[0,0,2,1]),lambda s:s.update(sourceCrop=[0,0,.001,.001]),lambda s:s.update(sourceCrop=[0,0,float('nan'),1])):
            sample=dict(shot);change(sample)
            with self.assertRaises(ValueError):extract(image,sample)

if __name__=='__main__':unittest.main()
