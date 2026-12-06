import copy,unittest
from unittest.mock import patch
import cv2,numpy as np
from PIL import Image,ImageDraw
import foreground_native_frame as native
import source_main_measurement as measured
import source_main_cutout as cutout


class ForegroundNativeFrameTests(unittest.TestCase):
    def setUp(self):
        self.white=Image.new('RGB',(200,300),'white');self.mask=Image.new('L',self.white.size)
        ImageDraw.Draw(self.white).rectangle((60,0,140,60),fill='black')
        ImageDraw.Draw(self.white).rectangle((60,70,140,250),fill='#201b22')
        ImageDraw.Draw(self.mask).rectangle((60,70,140,250),fill=255)
        self.box=[.3,70/300,.705,251/300]

    def test_exact_crop_and_integer_scale_preserve_garment_and_old_margin(self):
        output,g=native.frame(self.white,self.mask,self.box)
        self.assertLess(output.width,output.height);self.assertGreaterEqual(min(output.size),1600)
        self.assertLessEqual(max(output.size),4096);self.assertEqual(g['scaleX'],g['scaleY'])
        self.assertEqual(g['marginRatio'],.03);self.assertEqual(g['selectedGarmentPixelsLost'],0)
        self.assertFalse(g['foregroundAlphaChanged']);self.assertFalse(g['manualCoordinates'])
        expected=self.white.crop(tuple(g['sourceBox'])).resize(output.size,Image.Resampling.LANCZOS)
        self.assertEqual(output.tobytes(),expected.tobytes())
        self.assertEqual(output.tobytes(),native.reconstruct(self.white,self.mask,g).tobytes())

    def test_no_clipping_fake_box_stretch_or_missing_mask_is_accepted(self):
        for box in [[.3,0,.705,.999],[True,.2,.8,.9],[.3,.2,float('nan'),.9]]:
            with self.subTest(box=box),self.assertRaises(ValueError):native.frame(self.white,self.mask,box)
        with self.assertRaises(ValueError):native.frame(self.white,Image.new('L',self.white.size),self.box)
        _,g=native.frame(self.white,self.mask,self.box);g['scaleX']+=1
        with self.assertRaises(ValueError):native.reconstruct(self.white,self.mask,g)

    def test_measurement_replays_verified_white_composite_not_original_room(self):
        output,g=native.frame(self.white,self.mask,self.box)
        eroded=Image.fromarray(cv2.erode((np.asarray(self.mask)>240).astype('uint8'),np.ones((3,3),'uint8'))*255)
        mapped=eroded.crop(tuple(g['sourceBox'])).resize(output.size,Image.Resampling.NEAREST)
        room=Image.new('RGB',self.white.size,'#cccccc');assets={'room':(room,'s'),'mask':(self.mask,'m'),'image':(output,'i'),'mapped':(mapped,'a')}
        class Engine:asset=staticmethod(lambda name:assets[name])
        response={**dict.fromkeys(cutout.FLAGS,True),'issues':[],'observations':'Full garment retained','garmentBox':self.box}
        record={'version':cutout.CERTIFICATE,'sourceUrl':'room','sourceSha256':'s','sourceMaskUrl':'mask','sourceMaskSha256':'m','imageUrl':'image','imageSha256':'i','mappedMaskUrl':'mapped','mappedMaskSha256':'a','geometry':g,'response':response}
        record['digest']=measured.digest(record)
        with patch.object(cutout,'verify_matte',return_value=self.white)as matte:
            self.assertEqual(measured.verify(record,Engine()).tobytes(),mapped.tobytes());matte.assert_called_once()
        bad=copy.deepcopy(record);bad['geometry']['scaleX']+=1;bad['digest']=measured.digest({k:v for k,v in bad.items()if k!='digest'})
        with patch.object(cutout,'verify_matte',return_value=self.white),self.assertRaises(ValueError):measured.verify(bad,Engine())
        assets['image']=(Image.new('RGB',output.size,'red'),'i')
        with patch.object(cutout,'verify_matte',return_value=self.white),self.assertRaises(ValueError):measured.verify(record,Engine())

    def test_white_certificate_is_required_for_foreground_geometry(self):
        output,g=native.frame(self.white,self.mask,self.box);assets={'source':(self.white,'s'),'mask':(self.mask,'m'),'image':(output,'i'),'mapped':(Image.new('L',output.size),'a')}
        class Engine:asset=staticmethod(lambda name:assets[name])
        record={'version':measured.VERSION,'sourceUrl':'source','sourceSha256':'s','sourceMaskUrl':'mask','sourceMaskSha256':'m','imageUrl':'image','imageSha256':'i','mappedMaskUrl':'mapped','mappedMaskSha256':'a','geometry':g,'response':{**dict.fromkeys(measured.FLAGS,True),'issues':[],'observations':'Source'}};record['digest']=measured.digest(record)
        with self.assertRaisesRegex(ValueError,'白底原生'):measured.verify(record,Engine())

    def test_explicit_compliance_frame_keeps_square_garment_and_pads_only_white(self):
        white=Image.new('RGB',(200,200),'white');mask=Image.new('L',white.size)
        ImageDraw.Draw(white).rectangle((0,0,180,170),fill='#dedee5')
        ImageDraw.Draw(mask).rectangle((0,0,180,170),fill=255)
        box=[0,0,.905,.855]
        with self.assertRaises(ValueError):native.frame(white,mask,box)
        result,g=native.frame(white,mask,box,compliance=True)
        self.assertEqual(g['version'],native.COMPLIANCE_VERSION)
        self.assertEqual(g['marginRatio'],.005)
        self.assertEqual(g['outsideSourceCanvas'],'white_only')
        self.assertEqual(g['selectedGarmentPixelsLost'],0)
        self.assertLess(g['sourceBox'][0],0)
        self.assertEqual(result.tobytes(),native.reconstruct(white,mask,g).tobytes())


if __name__=='__main__':unittest.main()
