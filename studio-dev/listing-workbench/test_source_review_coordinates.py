import copy,unittest
from source_review_coordinates import decode,known_failure
import automatic_garment_selection as auto
import tempfile,json,hashlib
from pathlib import Path
from PIL import Image


class ReviewCoordinateTests(unittest.TestCase):
    def test_source_pixels_decode_exactly_without_mutating_failed_review(self):
        r={'accepted':False,'leaks':[{'point':[244,823],'kind':'other_garment'}],'misses':[]};old=copy.deepcopy(r)
        value,audit=decode(r,(1000,1000));self.assertEqual(auto._point(value['leaks'][0]['point'],(1000,1000)),[244,823])
        self.assertEqual(r,old);self.assertFalse(value['accepted']);self.assertTrue(audit['rawReceiptUnchanged']);self.assertFalse(audit['certifiesSelection'])

    def test_normalized_review_is_unchanged_and_plan_remains_strict(self):
        r={'leaks':[{'point':[.244,.823]}]};value,audit=decode(r,(1000,1000));self.assertEqual(r,value);self.assertFalse(audit['applied'])
        with self.assertRaises(ValueError):auto._point([244,823],(1000,1000))

    def test_mixed_ambiguous_and_out_of_source_coordinates_fail_closed(self):
        for points in [[[244,823],[.2,.8]],[[244,823],[0,1]],[[1000,823]],[[244.1,823]],[[244,-1]]]:
            with self.assertRaises(ValueError):decode({'leaks':[{'point':p}for p in points]},(1000,1000))

    def test_only_known_unspent_second_review_error_can_resume(self):
        r={'state':'rejected','accepted':False,'verified':False,'sourceSize':[1000,1000],'attempts':[
            {'plan':{'foreground':[1]},'quality':{'accepted':True},'independentReview':{'accepted':False,'leaks':[{'point':[244,823]}]}},
            {'plan':{'foreground':[2]},'error':'视觉选点须为0–1归一化坐标'}]}
        self.assertTrue(known_failure(r))
        for edit in [{'error':'transport unknown'},{'compiled':{'exists':True}},{'independentReview':{'accepted':False}}]:
            changed=copy.deepcopy(r);changed['attempts'][1].update(edit);self.assertFalse(known_failure(changed))

    def test_only_byte_identical_candidate_path_alias_reuses_first_review(self):
        with tempfile.TemporaryDirectory()as temp:
            root=Path(temp);old=root/'old';new=root/'new';old.mkdir();new.mkdir()
            image=Image.new('RGB',(5,5),'white');image.save(old/'new-mask.png');image.save(new/'new-mask.png')
            sha=hashlib.sha256((old/'new-mask.png').read_bytes()).hexdigest()
            a={'internalConservation':{'newCandidateMaskPath':str(old/'new-mask.png'),'newCandidatePngSha256':sha},'numericGate':{'accepted':True}}
            b=copy.deepcopy(a);b['internalConservation']['newCandidateMaskPath']=str(new/'new-mask.png')
            request=auto._vision_request('original instruction',a,[image]);record={'state':'completed','request':request,'signature':auto._sha(auto._json(request).encode()),'result':{'accepted':False}}
            origin=old/'review.json';origin.write_text(json.dumps(record));before=origin.read_bytes()
            reuse=auto._reuse_completed_call(origin,new/'review.json','original instruction',b,[image],required=True)
            self.assertTrue(reuse['pathOnlyAlias']);self.assertEqual(origin.read_bytes(),before)
            result=auto._vision_call(lambda *args:self.fail('No duplicate model request allowed'),new,'review','original instruction',b,[image])
            self.assertEqual(result,{'accepted':False})
            changed=copy.deepcopy(b);changed['numericGate']['accepted']=False
            with self.assertRaises(auto.VisionIntentConflict):auto._reuse_completed_call(origin,new/'other.json','original instruction',changed,[image],required=True)
            Image.new('RGB',(5,5),'black').save(new/'new-mask.png')
            with self.assertRaises(auto.VisionIntentConflict):auto._reuse_completed_call(origin,new/'changed.json','original instruction',b,[image],required=True)


if __name__=='__main__':unittest.main()
