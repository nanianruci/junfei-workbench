import copy,hashlib,unittest
from unittest.mock import patch
import image_engine_native_composition as gate
from source_detail_contract import POLICY

class NativeCompositionReview(unittest.TestCase):
    def fixture(self,kind='ins'):
        task={'request':{'sourceDetailPolicy':POLICY,'fidelityPolicy':{'garmentKind':'upper'}}}
        result={'index':0,'image':'actual','shot':{'apparelKind':kind},'review':{'blocking':False,'identityPreserved':True,'issues':[],'warnings':[],'patternPlacementMatched':True}}
        raw=b'actual isolated pixel bytes';report={'pass':True,'sha256':hashlib.sha256(raw).hexdigest(),'issues':[]}
        return task,result,raw,report
    def test_uses_same_native_roles_and_frozen_garment_kind_for_single_image_slots(self):
        for kind,role in(('white','main'),('seller','detail'),('ins','supporting'),('size','size_chart')):
            task,result,raw,report=self.fixture(kind)
            with patch('image_provider.local_image',return_value=raw),patch('image_composition.inspect',return_value=report)as inspect:
                gate.attach(task,result);inspect.assert_called_once_with(raw,role=role,garment_kind='upper')
            self.assertFalse(result['review']['blocking'])
    def test_technical_failure_blocks_without_clearing_original_semantic_verdicts(self):
        task,result,raw,report=self.fixture();original=copy.deepcopy(result['review']);report.update(pass_=False)
        report['pass']=False;report['issues']=[{'code':'GARMENT_TOO_SMALL','message':'Real subject too small'}]
        with patch('image_provider.local_image',return_value=raw),patch('image_composition.inspect',return_value=report):gate.attach(task,result)
        self.assertTrue(result['review']['blocking']);self.assertEqual(result['review']['semanticReview'],original);self.assertTrue(result['review']['patternPlacementMatched'])
    def test_legacy_requests_keep_their_original_behavior(self):
        with patch('image_provider.local_image')as local:gate.attach({'request':{}},{'image':'old'})
        local.assert_not_called()
    def test_new_colour_mode_is_checked_as_original_slot_not_single_image_main(self):
        task,result,raw,report=self.fixture();task['request'].pop('sourceDetailPolicy');task['request']['generatedColourVariant']={'version':'source-grounded-colour-variant-v3','slotKind':'seller'};result.pop('shot')
        with patch('image_provider.local_image',return_value=raw),patch('image_composition.inspect',return_value=report)as inspect:gate.attach(task,result)
        self.assertEqual(inspect.call_args.kwargs['role'],'detail')
    def test_unbound_or_missing_native_verdict_never_passes(self):
        for change in(lambda r:r.update(sha256='b'*64),lambda r:r.pop('pass')):
            task,result,raw,report=self.fixture();change(report)
            with patch('image_provider.local_image',return_value=raw),patch('image_composition.inspect',return_value=report),self.assertRaises(ValueError):gate.attach(task,result)

if __name__=='__main__':unittest.main()
