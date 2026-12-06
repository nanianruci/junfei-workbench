import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import app_paths,provider
import production_quality_policy as quality


class PracticalQualityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        p=patch.object(app_paths,'DATA',self.root);p.start();self.addCleanup(p.stop)
        self.value={'enabled':True,'qualityPolicy':{'version':quality.VERSION,'enabled':True,'accountId':1,
            'source':'user_message','statement':'质检标准全部改'}}
        self.save()

    def save(self):
        (self.root/'continuous-production-controller.json').write_text(json.dumps(self.value,ensure_ascii=False),encoding='utf-8')

    def test_short_clear_copy_and_optional_short_backend_not_blocked(self):
        provider.validate_bullets('\n'.join('Clear supported fact '+str(i)for i in range(5)))
        provider.validate_title_fields({'title':'Corduroy coat','highlights':'Side pockets'})
        provider.validate_backend_length('coat lining')
        with self.assertRaises(ValueError):provider.validate_backend_length('x'*250)

    def test_original_strict_replay_preserves_previous_failure_criteria(self):
        @quality.strict_replay
        def original():provider.validate_bullet_lengths(['short']*5)
        with self.assertRaises(ValueError):original()
        self.assertTrue(quality.active())

    def test_style_advisories_do_not_hide_factual_errors_or_mutate_receipts(self):
        rows=[{'kind':'padding','quote':'old phrase'},{'kind':'wrong_numbers','quote':'wrong size'}];before=copy.deepcopy(rows)
        blocking,advice=quality.findings(rows)
        self.assertEqual(blocking,[rows[1]]);self.assertEqual(len(advice),1);self.assertEqual(rows,before)

    def test_unknown_or_foreign_policy_does_not_relax(self):
        self.value['qualityPolicy']['accountId']=2;self.save();self.assertFalse(quality.active())
        with self.assertRaises(ValueError):provider.validate_bullet_lengths(['short']*5)

    def test_user_pause_blocks_additional_business_calls(self):
        self.value['enabled']=False;self.save()
        with self.assertRaises(ValueError):quality.assert_business_enabled()

    def test_real_corrections_are_counted_beyond_old_three_limit(self):
        issue={'bullet':1,'kind':'unsupported_fact','quote':'unsupported','reason':'isolated factual issue'}
        result={'bullets':'\n'.join('[Point '+str(i)+'] Clear source-supported text.'for i in range(5)),
            'translations':{'bullets':'\n'.join('测试翻译'+str(i)for i in range(5))},'warnings':''}
        revised={'revisions':[{'bullet':1,'text':'[Point 0] Clear source-supported text.','translation':'测试翻译0'}],'warnings':''}
        with patch.object(provider,'listing_bullet_issues',side_effect=[[issue]]*4+[[]]),patch('visual_studio.model_json',return_value=revised)as model:
            count=provider.ensure_listing_bullets(result,market='US',facts={},draft_keyword_hits=[])
        self.assertEqual(count,4);self.assertEqual(model.call_count,4)


if __name__=='__main__':unittest.main()
