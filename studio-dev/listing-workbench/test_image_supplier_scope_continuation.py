import copy,hashlib,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from PIL import Image
from image_supplier_scope_continuation import current_photo_binding

class SourcePhotoBindingTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.path=Path(self.temp.name)/'observed.png';self.image=Image.new('RGB',(20,30),(120,130,140));self.image.save(self.path)
        self.sha=hashlib.sha256(self.path.read_bytes()).hexdigest();self.url='https://cbu01.alicdn.com/img/ibank/original.jpg';self.asset={'url':'/uploads/old.jpg','sha256':'old-bound-sha','originUrl':self.url}
        self.observed={'observations':[{'image':{'url':self.url+'_.webp'},'file':str(self.path),'sha256':self.sha}]}
        self.engine=SimpleNamespace(asset=lambda _: (self.image,'old-bound-sha'))
    def test_only_explicit_observed_encoding_alias_and_real_pixel_comparison(self):
        before=copy.deepcopy(self.asset);proof=current_photo_binding(self.asset,self.observed,self.engine);self.assertEqual(proof['meanAbsoluteRGBEncodingDifference'],[0,0,0]);self.assertEqual(self.asset,before)
    def test_different_filename_different_dimensions_changed_bytes_or_large_pixel_difference_fail(self):
        for kind in ['filename','size','bytes','pixels']:
            o=copy.deepcopy(self.observed);self.image.save(self.path)
            if kind=='filename':o['observations'][0]['image']['url']='https://cbu01.alicdn.com/img/ibank/other.jpg_.webp'
            if kind=='size':Image.new('RGB',(19,30),(120,130,140)).save(self.path)
            if kind=='pixels':Image.new('RGB',(20,30),(200,130,140)).save(self.path)
            if kind!='bytes':o['observations'][0]['sha256']=hashlib.sha256(self.path.read_bytes()).hexdigest()
            else:o['observations'][0]['sha256']='bad'
            with self.assertRaises(ValueError,msg=kind):current_photo_binding(self.asset,o,self.engine)

if __name__=='__main__':unittest.main()
