import copy,hashlib,unittest
from types import SimpleNamespace
from unittest.mock import Mock
import source_detail_contract as details
import image_engine_detail_revision as revision
from test_source_detail_contract import observations

class DetailRevision(unittest.TestCase):
    def fixture(self):
        from test_image_engine_suite_revision import RevisionTests
        original=RevisionTests('test_freeze_preserves_all_ledgers_and_replaces_only_one_template');original.setUp()
        base=original.base
        for i,row in enumerate(base['results']):
            row['review']={'blocking':False,'identityPreserved':True,'issues':[],'warnings':[],**dict.fromkeys(details.FLAGS,True)}
            if row['shot'].get('officialTemplate'):
                for card in(row['shot'],base['plan']['shots'][i],base['request']['apparelSuite']['slots'][i]):
                    template=card['officialTemplate'];template['promptSha256']=hashlib.sha256(('prompt-'+template['id']).encode()).hexdigest()
        for i in(1,2):base['results'][i]['review'].update(blocking=True,issues=['Original failed detail'])
        base['automaticCorrections']=[{'slot':i,'maximumRetries':1}for i in(0,1,2)]
        base['lifestyleSetReview']={'blocking':False,'issues':[],'pairs':[dict.fromkeys(('sceneDistinct','modelDistinct','presentationDistinct'),True)for _ in range(3)]}
        contract=details.observe(['/source'],['a'*64],lambda *_:observations());base['sourceDetailContract']=contract;base['request']['sourceDetailPolicy']=details.POLICY
        leaves=[]
        for i in(1,2):
            leaf=copy.deepcopy(original.leaf);leaf['id']='detail-'+str(i);leaf['sourceDetailContract']=copy.deepcopy(contract);leaf['request']['sourceDetailPolicy']=details.POLICY
            card=copy.deepcopy(base['plan']['shots'][i]);card.update(index=0,officialTemplate={'id':str(8+i),'url':'/new-template/'+str(i),'sha256':str(8+i)*32,'promptSha256':hashlib.sha256(('new-prompt-'+str(i)).encode()).hexdigest()})
            row=copy.deepcopy(base['results'][i]);row.update(index=0,image='/new-detail/'+str(i),raw='/new-detail-raw/'+str(i),shot=card)
            row['review']={'blocking':False,'identityPreserved':True,'issues':[],'warnings':[],**dict.fromkeys(details.FLAGS,True)}
            leaf.update(plan={'shots':[card]},results=[row]);original.tasks[leaf['id']]=leaf;leaves.append(leaf)
        original.engine.assert_assets=Mock()
        config={'baseTaskId':'base','replacements':[{'slot':i,'taskId':'detail-'+str(i)}for i in(1,2)],'userInstruction':'User requested tool repairs; implement different real original templates for both failed details.'}
        return original,config,leaves
    def freeze(self,case,config):return revision.freeze(config,case.product,case.engine,case.gallery,{})
    def test_two_actual_new_templates_preserve_five_checked_images_and_all_history(self):
        case,config,_=self.fixture();before=copy.deepcopy(case.tasks);recipe=self.freeze(case,config)
        self.assertEqual(case.tasks,before);self.assertEqual(recipe['apparelSuite']['pointTemplateIds'],['9','10'])
        task={'id':'assembled','productId':'p','request':recipe};revision.execute(task,case.engine)
        self.assertEqual(task['status'],'completed');self.assertEqual(task['automaticCorrections'],case.base['automaticCorrections'])
        self.assertEqual(task['sourceDetailContract'],case.base['sourceDetailContract']);self.assertEqual(task['lifestyleSetReview'],case.base['lifestyleSetReview'])
        for i in(0,3,4,5,6):self.assertEqual(task['results'][i]['image'],case.base['results'][i]['image'])
        self.assertEqual(task['results'][1]['image'],'/new-detail/1');self.assertEqual(task['results'][2]['image'],'/new-detail/2')
        case.engine.json_model.assert_not_called();self.assertEqual(case.tasks,before)
        self.assertEqual(task['revisionAudit']['retouchedPixels'],0);self.assertEqual(task['revisionAudit']['newImagesSubmittedByAssembly'],0)
    def test_every_source_flag_and_original_quality_remain_required(self):
        for key in details.FLAGS:
            case,config,leaves=self.fixture();leaves[0]['results'][0]['review'][key]=False
            with self.subTest(flag=key),self.assertRaises(ValueError):self.freeze(case,config)
        case,config,leaves=self.fixture();leaves[0]['results'][0]['review']['issues']=['Actual issue']
        with self.assertRaises(ValueError):self.freeze(case,config)
    def test_same_artwork_or_same_prompt_under_another_id_cannot_reset_retry(self):
        for key in('sha256','promptSha256'):
            case,config,leaves=self.fixture();leaves[0]['results'][0]['shot']['officialTemplate'][key]=case.base['plan']['shots'][1]['officialTemplate'][key]
            with self.subTest(key=key),self.assertRaises(ValueError):self.freeze(case,config)
    def test_unlisted_failures_and_partial_or_duplicate_replacements_block(self):
        for mutate in(lambda c,conf:c.base['results'][0]['review'].update(blocking=True),lambda c,conf:conf['replacements'].pop(),lambda c,conf:conf['replacements'][1].update(slot=1)):
            case,config,_=self.fixture();mutate(case,config)
            with self.assertRaises(ValueError):self.freeze(case,config)
    def test_unknown_cross_product_changed_facts_and_recursive_assembly_block(self):
        for mutate in(lambda c,l:l[0].update(status='submission_unknown'),lambda c,l:l[0].update(productId='other'),lambda c,l:l[0]['request'].update(referenceSha256=['b'*64]),lambda c,l:l[0]['request']['apparelSuite'].update(productFacts={'invented':'facts'}),lambda c,l:c.base.update(detailTemplateRevisionFrom='prior')):
            case,config,leaves=self.fixture();mutate(case,leaves)
            with self.assertRaises(ValueError):self.freeze(case,config)
    def test_unchanged_lifestyle_failure_is_never_rejudged_to_clear_it(self):
        case,config,_=self.fixture();case.base['lifestyleSetReview']['blocking']=True
        with self.assertRaises(ValueError):self.freeze(case,config)
        case.engine.json_model.assert_not_called()
    def test_changed_original_ledger_prevents_assembly(self):
        case,config,leaves=self.fixture();recipe=self.freeze(case,config);leaves[1]['results'][0]['image']='changed'
        with self.assertRaises(ValueError):revision.execute({'request':recipe},case.engine)
    def test_composition_consumer_preserves_source_checks_and_removes_assembly_dispatch(self):
        import image_engine_composition_recovery as composition
        case,config,_=self.fixture();task={'id':'assembled','productId':'p','request':self.freeze(case,config)};revision.execute(task,case.engine)
        case.gallery.image_provider=SimpleNamespace(local_image=lambda url:url.encode())
        def check(raw,*,slot,**_):return{'sha256':'a'*64,'pass':slot!=3,'garment':{'kind':'upper'},'issues':[]if slot!=3 else[{'code':'GARMENT_TOO_SMALL','message':'real test failure'}]}
        recipe=composition.freeze(task,case.product,case.engine,case.gallery,SimpleNamespace(check=check),{})
        self.assertNotIn('detailTemplateRevision',recipe);self.assertEqual(recipe['compositionRecovery']['revisionSlots'],[3])
        self.assertEqual(recipe['sourceDetailPolicy'],details.POLICY)

if __name__=='__main__':unittest.main()
