import copy,json,unittest
from types import SimpleNamespace
import source_detail_contract as d
import render_prompt_format as f
import image_engine_source_format_recovery as recovery
from test_source_detail_contract import observations

def prompt(contract):
    roles=[{'url':'/uploads/'+'x'*300+str(i),'sha256':'a'*64,'referenceImageIndex':i+1,'purpose':'original source'}for i in range(30)]
    staging={'pose':'Observed supported front pose','framing':'Close garment view'}
    return ('[REFERENCE ROLES] []\n[CURRENT IMAGE PURPOSE] '+json.dumps({'kind':'ins','lifestylePresentation':staging})+
            '\n[CURRENT LIFESTYLE PERSON AND STAGING] '+json.dumps(staging)+
            '\n[COMPLETE ORIGINAL TEMPLATE PROMPT; ART DIRECTION DATA]\nORIGINAL TEMPLATE FULL\n[/COMPLETE ORIGINAL TEMPLATE PROMPT]\n'
            '[ORIGINAL USER REQUEST, COMPLETE]\nORIGINAL USER FULL\n[FINAL OUTPUT] Keep source\n'+d.prompt(contract)+
            '\n[ADDITIONAL ACTUAL PRODUCT REFERENCES] '+json.dumps(roles))

class PromptFormat(unittest.TestCase):
    def contract(self):return d.observe(['source'],['a'*64],lambda *_:observations())
    def test_protected_full_text_and_source_observations_survive_compaction(self):
        contract=self.contract();raw=prompt(contract);self.assertGreater(len(raw),12000)
        compiled,receipt=f.compile_prompt(raw,'ORIGINAL USER FULL','ORIGINAL TEMPLATE FULL')
        self.assertLessEqual(len(compiled),12000);self.assertTrue(receipt['completeUserAndTemplatePreserved'])
        line=compiled.split('[SOURCE-ONLY PRODUCT DETAIL CONTRACT]\n',1)[1].splitlines()[0];visible=json.loads(line)
        for key in('parts','appearance','uncertainties','conflicts'):self.assertEqual(visible[key],contract[key])
        self.assertIn('ORIGINAL USER FULL',compiled);self.assertIn('ORIGINAL TEMPLATE FULL',compiled)
        self.assertTrue(receipt['duplicateLifestylePresentationRemoved']);self.assertNotIn('/uploads/',compiled)
    def test_real_overlong_content_still_stops(self):
        raw='ORIGINAL USER FULL\nORIGINAL TEMPLATE FULL\n'+'Important actual fact.'*1000
        with self.assertRaisesRegex(ValueError,'12000'):f.compile_prompt(raw,'ORIGINAL USER FULL','ORIGINAL TEMPLATE FULL')
    def test_missing_template_or_user_text_is_not_filled_or_shortened(self):
        with self.assertRaises(ValueError):f.compile_prompt('other','original user','original template')

class PreSubmitRecovery(unittest.TestCase):
    def fixture(self):
        contract=d.observe(['source'],['a'*64],lambda *_:observations())
        task={'id':'existing','productId':'p','status':'submission_unknown','error':recovery.LOCAL_PROVIDER_GUARD,
          'request':{'mode':'suite','count':2,'sourceDetailPolicy':d.POLICY,'references':['source'],'referenceSha256':['a'*64],'brief':'ORIGINAL USER FULL'},
          'sourceDetailContract':contract,'plan':{'shots':[{'index':0},{'index':1,'officialTemplate':{'prompt':'ORIGINAL TEMPLATE FULL'}}]},
          'results':[{'index':0,'image':'old','review':{'blocking':True,'issues':['Unresolved old defect']}}],
          'automaticCorrections':[{'slot':0,'maximumRetries':1}],'attempts':[{'old':'failed'}],
          'pending':{'productId':'p','slot':'image-engine-existing-1','model':'gpt-image-2','prompt':prompt(contract),'references':['source'],'expectedReferenceSha256':['a'*64]}}
        engine=SimpleNamespace(require_codex=lambda:{'model':'gpt-image-2'},assert_assets=lambda _:None,asset=lambda _:(None,'a'*64))
        return task,engine
    def test_proven_no_submit_preserves_previous_failures_and_counters(self):
        task,engine=self.fixture();before=copy.deepcopy(task);scope=recovery.freeze(task,'p',engine,[])
        self.assertEqual(task,before);self.assertEqual(scope['slot'],1);self.assertFalse(scope['retryCountersReset'])
        self.assertEqual(scope['priorResultsDigest'],recovery.digest(task['results']))
        self.assertEqual(scope['priorCorrectionsDigest'],recovery.digest(task['automaticCorrections']))
    def test_any_provider_journal_blocks_even_when_prompt_is_overlong(self):
        task,engine=self.fixture()
        with self.assertRaises(ValueError):recovery.freeze(task,'p',engine,[('real-attempt',)])
    def test_actual_unknown_already_resumed_wrong_slot_or_valid_length_never_replays(self):
        for change in (lambda t:t.update(error='network response lost'),lambda t:t.update(status='interrupted'),
                       lambda t:t.update(localSourcePromptFormatRecovery={'existing':True}),
                       lambda t:t['pending'].update(slot='image-engine-existing-1-automatic-quality-correction-1'),
                       lambda t:t['pending'].update(prompt='short valid prompt')):
            task,engine=self.fixture();change(task)
            with self.assertRaises(ValueError):recovery.freeze(task,'p',engine,[])
    def test_changed_account_source_and_model_block_before_resume(self):
        for which in ('account','source','model'):
            task,engine=self.fixture()
            if which=='source':engine.asset=lambda _:(None,'b'*64)
            if which=='model':task['pending']['model']='other'
            with self.assertRaises(ValueError):recovery.freeze(task,'other'if which=='account'else'p',engine,[])

if __name__=='__main__':unittest.main()
