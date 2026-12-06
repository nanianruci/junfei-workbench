import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import canonical_colour_sources as tool


class CanonicalSourcesTests(unittest.TestCase):
    def setUp(self):
        tool.CACHE.clear();self.temp=tempfile.TemporaryDirectory();self.account=patch.object(tool.app_paths,'DATA',Path(self.temp.name));self.account.start()
        self.images={'first':(Image.new('RGBA',(20,20),'blue'),'first-upload-bytes'),'second':(Image.new('RGBA',(20,20),'blue'),'second-upload-bytes')};self.calls=0
    def tearDown(self):self.account.stop();self.temp.cleanup();tool.CACHE.clear()
    def asset(self,url):return self.images[url]
    def cache(self,image):
        self.calls+=1;url='normalized-'+str(self.calls);sha='png-bytes-'+str(self.calls);self.images[url]=(image.copy(),sha);return {'url':url,'sha256':sha}
    def test_same_pixels_share_normalized_url_but_keep_both_original_receipts(self):
        a=tool.normalize('first',self.asset,self.cache);b=tool.normalize('second',self.asset,self.cache)
        self.assertEqual(a['source'],b['source']);self.assertEqual(self.calls,1)
        self.assertEqual(a['originalSha256'],'first-upload-bytes');self.assertEqual(b['originalSha256'],'second-upload-bytes')
    def test_tampered_normalized_file_stops_without_creating_another(self):
        a=tool.normalize('first',self.asset,self.cache);self.images[a['source']['url']]=(Image.new('RGBA',(20,20),'red'),'changed')
        with self.assertRaisesRegex(ValueError,'已变化'):tool.normalize('second',self.asset,self.cache)
        self.assertEqual(self.calls,1)
    def test_other_account_and_other_pixels_are_never_shared(self):
        a=tool.normalize('first',self.asset,self.cache)
        with patch.object(tool.app_paths,'DATA',Path(self.temp.name)/'other'):
            b=tool.normalize('first',self.asset,self.cache)
        self.assertNotEqual(a['source']['url'],b['source']['url'])
        self.images['red']=(Image.new('RGBA',(20,20),'red'),'red-bytes')
        c=tool.normalize('red',self.asset,self.cache);self.assertNotEqual(a['source']['url'],c['source']['url'])
    def test_returned_metadata_cannot_mutate_cached_binding(self):
        a=tool.normalize('first',self.asset,self.cache);a['source']['url']='corrupted-client-object'
        b=tool.normalize('second',self.asset,self.cache);self.assertEqual(b['source']['url'],'normalized-1')
