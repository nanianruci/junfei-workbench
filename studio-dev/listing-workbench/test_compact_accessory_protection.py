import unittest
import numpy as np,cv2
from compact_accessory_protection import refine


def fixture():
    n=500;lab=np.full((n,n,3),[50,-5,-15],dtype='float32')
    yy,xx=np.mgrid[:n,:n];obj=(xx-200)**2+(yy-200)**2<=8**2
    lab[obj,1:]=[20,35];lab[obj,0]=np.linspace(25,80,int(obj.sum()))
    distance=np.zeros((n,n));distance[obj]=50
    ribbon=np.zeros((n,n),'uint8');cv2.line(ribbon,(196,200),(204,200),255,28)
    evidence={'sourceLab':lab,'primary':np.ones((n,n),bool),'distance':distance,'protected':np.zeros((n,n),bool)}
    return ribbon,evidence,obj


class CompactAccessoryTests(unittest.TestCase):
    def test_shadowed_button_preserved_surrounding_fabric_released(self):
        ribbon,e,obj=fixture();result,a=refine(ribbon,e,[[200,200]],[e['sourceLab'][200,200]])
        self.assertIsNotNone(result);self.assertTrue(result[obj].all())
        self.assertGreater(a['releasedSourceClothPixels'],100)
        self.assertEqual(a['hardProtectionPixelsReleased'],0)

    def test_existing_hard_protection_is_never_released(self):
        ribbon,e,obj=fixture();e['protected'][200,215]=True
        result,a=refine(ribbon,e,[[200,200]],[e['sourceLab'][200,200]])
        self.assertTrue(result[200,215]);self.assertEqual(a['hardProtectionPixelsReleased'],0)

    def test_ambiguous_same_colour_seed_cannot_release(self):
        ribbon,e,obj=fixture();e['distance'][200,200]=0
        self.assertIsNone(refine(ribbon,e,[[200,200]],[e['sourceLab'][200,200]])[0])

    def test_long_strap_is_not_compact_object(self):
        ribbon,e,obj=fixture();ribbon[:]=0;cv2.line(ribbon,(200,100),(200,300),255,10)
        self.assertIsNone(refine(ribbon,e,[[200,200]],[e['sourceLab'][200,200]])[0])

    def test_unclosed_source_object_cannot_release(self):
        ribbon,e,obj=fixture();e['sourceLab'][190:211,:,1:]=[20,35]
        e['distance'][190:211,:]=50
        self.assertIsNone(refine(ribbon,e,[[200,200]],[e['sourceLab'][200,200]])[0])

    def test_object_not_surrounded_by_source_fabric_cannot_release(self):
        ribbon,e,obj=fixture();e['primary'][:]=False;e['primary'][200,200]=True
        self.assertIsNone(refine(ribbon,e,[[200,200]],[e['sourceLab'][200,200]])[0])

    def test_uncertain_pixels_remain_protected(self):
        ribbon,e,obj=fixture();e['distance'][200,215]=14
        result,a=refine(ribbon,e,[[200,200]],[e['sourceLab'][200,200]])
        self.assertTrue(result[200,215])
