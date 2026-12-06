import copy,unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
import garment_auto
import source_template_fidelity as fidelity


class SourceTemplateFidelityTests(unittest.TestCase):
    def setUp(self):
        self.image=Image.new('RGB',(40,60),'black');self.mask=Image.new('L',self.image.size,255)
        self.task={'id':'task','request':{'references':['source'],'referenceSha256':['s'],'fidelityPolicy':{'garmentKind':'lower'},'sourceDetailPolicy':'source-grounded-details-v1','templateExecutionPolicy':'official-artwork-v1','apparelSuite':{'counts':{'white':1},'references':[{'sourceIndex':0,'sameProduct':True,'role':'primary','url':'source','sha256':'s'}]}},'sourceDetailContract':{'parts':[{'sourceIndices':[0]}]},'results':[{'shot':{'apparelKind':'white'},'sourcePixelMainProof':{'sourceUrl':'source','sourceSha256':'s','sourceMaskUrl':'mask','sourceMaskSha256':'m','digest':'verified'}}]}
        self.shot={'sourceIndex':0,'apparelKind':'seller','officialTemplate':{'id':'actual'}}
        image,mask=self.image,self.mask
        class Engine:asset=staticmethod(lambda name:(mask,'m')if name=='mask'else(image,'s'))
        self.engine=Engine()

    def test_reuses_only_byte_bound_original_mask_after_independent_main_pass(self):
        with patch('source_detail_contract.assert_contract'),patch('source_main_candidate_proof.preserved_main_proof')as main,patch('image_fidelity.selection')as parser:
            mask,receipt=fidelity.select(self.task,self.shot,self.image,self.engine)
        self.assertIs(mask,self.mask);main.assert_called_once();parser.assert_not_called()
        self.assertEqual(receipt['newSourceAnalyses'],0);self.assertEqual(receipt['maskPixelsChanged'],0)
        self.assertFalse(receipt['qualityApproved'])

    def test_failed_main_cannot_produce_template_images(self):
        with patch('source_detail_contract.assert_contract'),patch('source_main_candidate_proof.preserved_main_proof',side_effect=ValueError('main failed')),patch('image_fidelity.selection')as parser:
            with self.assertRaisesRegex(ValueError,'main failed'):fidelity.select(self.task,self.shot,self.image,self.engine)
            parser.assert_not_called()

    def test_empty_optional_stats_keep_native_pixels_and_require_full_review(self):
        self.task['results'][0]['sourcePixelMainProof']['sourceUrl']='other'
        with patch('source_detail_contract.assert_contract'),patch('source_main_candidate_proof.preserved_main_proof'),patch('image_fidelity.selection',side_effect=ValueError(garment_auto.EMPTY_MATERIAL_CORE)):
            mask,receipt=fidelity.select(self.task,self.shot,self.image,self.engine)
        self.assertIsNone(mask);self.assertTrue(receipt['nativePixelsRetained']);self.assertTrue(receipt['independentColourAndStructureReviewRequired']);self.assertFalse(receipt['qualityApproved'])
        self.task['request']['apparelSuite']['references'][0]['sameProduct']=False
        with patch('source_detail_contract.assert_contract'),patch('source_main_candidate_proof.preserved_main_proof'),patch('image_fidelity.selection',side_effect=ValueError(garment_auto.EMPTY_MATERIAL_CORE)),self.assertRaises(ValueError):fidelity.select(self.task,self.shot,self.image,self.engine)

    def test_other_local_errors_and_changed_source_are_not_swallowed(self):
        self.task['results'][0]['sourcePixelMainProof']['sourceUrl']='other'
        with patch('source_detail_contract.assert_contract'),patch('source_main_candidate_proof.preserved_main_proof'),patch('image_fidelity.selection',side_effect=ValueError('different failure')),self.assertRaisesRegex(ValueError,'different failure'):fidelity.select(self.task,self.shot,self.image,self.engine)
        self.task['request']['referenceSha256']=['changed']
        with patch('source_detail_contract.assert_contract'),self.assertRaisesRegex(ValueError,'来源'):fidelity.select(self.task,self.shot,self.image,self.engine)

    def test_empty_colour_core_reports_explicit_local_error_before_kmeans(self):
        with patch('cv2.kmeans')as kmeans,self.assertRaisesRegex(ValueError,garment_auto.EMPTY_MATERIAL_CORE):
            garment_auto.fabric_distance(self.image,np.zeros((60,40),dtype=bool))
        kmeans.assert_not_called()

    def test_untemplated_legacy_work_keeps_original_path(self):
        self.shot.pop('officialTemplate')
        with patch('image_fidelity.selection',return_value=('original','receipt'))as parser:
            self.assertEqual(fidelity.select(self.task,self.shot,self.image,self.engine),('original','receipt'));parser.assert_called_once()

    def test_only_optional_local_measurement_errors_keep_official_native_artwork(self):
        from source_suite_fidelity_resume import DETAIL_SELECTION_ERROR,DETAIL_CONTOUR_ERROR
        for error in [garment_auto.EMPTY_MATERIAL_CORE,DETAIL_SELECTION_ERROR,DETAIL_CONTOUR_ERROR]:
            self.assertTrue(fidelity.can_retain_native(self.task,self.shot,ValueError(error)))
        self.assertFalse(fidelity.can_retain_native(self.task,self.shot,ValueError('provider timeout')))
        self.assertFalse(fidelity.can_retain_native(self.task,{'apparelKind':'white'},ValueError(garment_auto.EMPTY_MATERIAL_CORE)))
        self.task.pop('sourceDetailContract')
        self.assertFalse(fidelity.can_retain_native(self.task,self.shot,ValueError(garment_auto.EMPTY_MATERIAL_CORE)))


if __name__=='__main__':unittest.main()
