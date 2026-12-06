import unittest
from unittest.mock import patch
import image_engine as engine


class BusinessControlTests(unittest.TestCase):
    def test_disabled_controller_blocks_every_new_visual_request_before_model_or_asset_access(self):
        with patch('production_quality_policy.assert_business_enabled',side_effect=ValueError('disabled')),patch.object(engine,'require_codex')as config:
            with self.assertRaisesRegex(ValueError,'disabled'):engine.json_model('instruction',{},[],'review')
            config.assert_not_called()

    def test_disabled_controller_blocks_first_image_and_later_slots_not_only_repair_loop(self):
        for index in [0,4]:
            task={'request':{'count':7},'results':[{}]*index}
            with patch('production_quality_policy.assert_business_enabled',side_effect=ValueError('disabled')),patch.object(engine,'require_codex')as config:
                with self.assertRaisesRegex(ValueError,'disabled'):engine.paid_image(task,'prompt',[])
                config.assert_not_called();self.assertNotIn('pending',task)

    def test_reading_an_exact_original_result_remains_free_of_new_model_calls(self):
        task={'request':{'reusedGeneration':{'parentTaskId':'original','results':[{'prompt':'p','references':['r'],'image':'original_file'}]}},'results':[]}
        with patch('production_quality_policy.assert_business_enabled',side_effect=ValueError('disabled')),patch.object(engine,'require_codex')as config:
            self.assertEqual(engine.paid_image(task,'p',['r'])['image'],'original_file');config.assert_not_called()


if __name__=='__main__':unittest.main()
