import copy,hashlib,json,unittest
import source_detail_contract as d
import generated_colour_variant as v

def observations():
    return {'parts':[{'part':'sleeve','surfacePattern':'Leopard motifs extend along the narrower forearm.','edgeFinish':'Short plain ribbed wrist edge.','construction':'Wide upper sleeve narrows below folds; seam concealed.','sourceIndices':[0]}],
            'appearance':{'ground':'Neutral beige','motifs':'Darker muted grey-brown'},'uncertainties':['Attachment seam is concealed.'],'conflicts':[]}

class SourceDetails(unittest.TestCase):
    def contract(self):return d.observe(['real-source'],['a'*64],lambda *_:observations())
    def test_source_observation_binds_exact_photographs_and_keeps_uncertainty(self):
        calls=[]
        def model(instruction,context,refs,purpose):calls.append((context,refs,purpose));return observations()
        value=d.observe(['real-source'],['a'*64],model)
        self.assertEqual(calls[0][1],['real-source']);d.assert_contract(value,['a'*64])
        self.assertIn('concealed',value['uncertainties'][0]);self.assertIn('Short plain',d.prompt(value))
    def test_changed_or_unbound_contract_rejected(self):
        for change in (lambda x:x['parts'][0].update(surfacePattern='plain forearm'),lambda x:x.update(sourceSha256=['b'*64]),lambda x:x.update(policy='other')):
            value=self.contract();change(value)
            with self.assertRaises(ValueError):d.assert_contract(value,['a'*64])
    def test_conflicting_or_ungrounded_observations_never_get_filled(self):
        for change in (lambda x:x.update(conflicts=['Different cuff']),lambda x:x['parts'][0].update(sourceIndices=[3]),lambda x:x.update(appearance={}),lambda x:x.update(parts=[])):
            value=observations();change(value)
            with self.assertRaises(ValueError):d.observe(['source'],['a'*64],lambda *_:value)
    def test_each_new_boolean_is_required_and_failure_cannot_be_cleared(self):
        base={k:True for k in d.FLAGS};base.update(blocking=False,issues=[],warnings=[])
        for flag in d.FLAGS:
            check=copy.deepcopy(base);check[flag]=False
            self.assertTrue(d.require_review(check)['blocking'])
            check=copy.deepcopy(base);del check[flag]
            with self.assertRaises(ValueError):d.require_review(check)
        check=copy.deepcopy(base);check['issues']=['Real source defect'];self.assertTrue(d.require_review(check)['blocking'])

class SourceGroundedVariant(unittest.TestCase):
    def fixture(self):
        contract=d.observe(['original'],['a'*64],lambda *_:observations())
        review={k:True for k in v.REQUIRED+d.FLAGS};review.update(blocking=False,issues=[],warnings=[])
        parent={'id':'mother','productId':'product','status':'completed','plan':{'identity':'Keep Beige across every image'},
                'request':{'references':['original'],'referenceSha256':['a'*64]},'sourceDetailContract':contract,
                'results':[{'index':0,'image':'mother-image','review':review,'shot':{'apparelKind':'white','copy':[]}}]}
        recipe={'mode':'repair','references':['uploaded-mother','target'],'referenceSha256':['b'*64,'c'*64],'brief':'User requested real target colour'}
        hashes={'mother-image':'b'*64,'original':'a'*64}
        frozen=v.freeze({'sourceTaskId':'mother','sourceResultIndex':0,'targetColour':'Brown','policy':v.NEXT_VERSION},recipe,'product',lambda _:parent,lambda u:(None,hashes[u]),lambda _:None,version=v.NEXT_VERSION)
        recipe['generatedColourVariant']=frozen
        appearance=d.observe(['target'],['c'*64],lambda *_:{**observations(),'appearance':{'ground':'Muted taupe-brown','motifs':'Very dark brown'}})
        return parent,recipe,appearance
    def test_old_palette_prose_does_not_enter_new_colour_prompt(self):
        parent,recipe,appearance=self.fixture();prompt=v.compile_prompt(recipe,appearance=appearance)
        self.assertNotIn('Keep Beige across every image',prompt)
        self.assertIn('Muted taupe-brown',prompt);self.assertIn('Very dark brown',prompt)
        self.assertEqual(v.references(recipe),['uploaded-mother','target'])
    def test_unverified_old_master_is_not_allowed_into_v3(self):
        parent,recipe,appearance=self.fixture();del parent['sourceDetailContract']
        with self.assertRaises(ValueError):v.freeze({'sourceTaskId':'mother','sourceResultIndex':0,'targetColour':'Brown'},recipe,'product',lambda _:parent,lambda _:(None,'b'*64),lambda _:None,version=v.NEXT_VERSION)
    def test_target_appearance_is_bound_to_actual_target(self):
        _,recipe,appearance=self.fixture();appearance['appearance']['ground']='Agent guess'
        with self.assertRaises(ValueError):v.compile_prompt(recipe,appearance=appearance)
    def test_existing_reported_master_issue_is_not_ignored_by_freeze(self):
        parent,recipe,_=self.fixture();parent['results'][0]['review']['issues']=['An actual unresolved defect']
        with self.assertRaises(ValueError):v.freeze({'sourceTaskId':'mother','sourceResultIndex':0,'targetColour':'Brown'},recipe,'product',lambda _:parent,lambda _:(None,'b'*64),lambda _:None,version=v.NEXT_VERSION)
    def test_full_original_and_target_reach_independent_review_and_every_old_flag_remains(self):
        _,recipe,appearance=self.fixture();calls=[]
        required=v.REQUIRED+d.FLAGS+('whiteBackgroundCorrect',)
        def model(instruction,context,refs,purpose):
            calls.append(refs);return {**dict.fromkeys(required,True),'blocking':False,'issues':[],'warnings':[]}
        checked=v.inspect(recipe,{'image':'output'},'uploaded-mother',model,appearance=appearance)
        self.assertFalse(checked['blocking']);self.assertEqual(calls[0],['uploaded-mother','output','target','original'])
        for key in required:
            result={**dict.fromkeys(required,True),'blocking':False,'issues':[],'warnings':[],key:False}
            self.assertTrue(v.inspect(recipe,{'image':'output'},'uploaded-mother',lambda *_:result,appearance=appearance)['blocking'],key)

class EngineBoundary(unittest.TestCase):
    def test_new_source_booleans_are_enforced_at_real_engine_review(self):
        import image_engine as e
        from unittest.mock import patch
        contract=d.observe(['source'],['a'*64],lambda *_:observations())
        task={'id':'isolated-source-boundary','productId':'isolated-product','request':{'mode':'suite','brief':'Original source','references':['source'],'referenceSha256':['a'*64]},'sourceDetailContract':contract}
        base={'blocking':False,'identityPreserved':True,'issues':[],'warnings':[],**dict.fromkeys(d.FLAGS,True)}
        with patch.object(e,'save'),patch.object(e,'json_model',return_value=copy.deepcopy(base))as model:
            result={'index':0,'image':'output','shot':{}}
            e.review(task,result,'source');self.assertFalse(result['review']['blocking'])
            self.assertIn('sourceStructureMatched',model.call_args.args[0]);self.assertEqual(model.call_args.args[2],['source','output'])
        bad=copy.deepcopy(base);bad['patternPlacementMatched']=False
        with patch.object(e,'save'),patch.object(e,'json_model',return_value=bad):
            e.review(task,result,'source');self.assertTrue(result['review']['blocking'])
        bad=copy.deepcopy(base);del bad['sourceStructureMatched']
        with patch.object(e,'save'),patch.object(e,'json_model',return_value=bad),self.assertRaises(ValueError):e.review(task,result,'source')

    def test_old_engine_review_stays_compatible_without_new_policy(self):
        import image_engine as e
        from unittest.mock import patch
        task={'id':'old','productId':'p','request':{'mode':'suite','brief':'old'}}
        with patch.object(e,'save'),patch.object(e,'json_model',return_value={'blocking':False,'identityPreserved':True,'issues':[],'warnings':[]}):
            result={'image':'output'};e.review(task,result,'original');self.assertFalse(result['review']['blocking'])

class GalleryBoundary(unittest.TestCase):
    def fixture(self):
        from test_image_engine_gallery import GalleryTests
        case=GalleryTests('test_valid_complete_gallery_shares_exact_size_bytes_and_original_children')
        case.setUp();self.addCleanup(case.doCleanups)
        contract=d.observe(['/source/blue'],['a'*64],lambda *_:observations())
        case.task['request']['sourceDetailPolicy']=d.POLICY;case.task['sourceDetailContract']=contract
        for result in case.task['results']:result['review'].update(dict.fromkeys(d.FLAGS,True))
        return case
    def test_new_source_contract_is_signed_in_formal_handoff(self):
        import image_engine_gallery as gallery
        case=self.fixture();record,_=gallery.freeze(case.data,case.product)
        self.assertEqual(record['sourceDetailContractSha256'],gallery.digest(case.task['sourceDetailContract']))
    def test_source_defect_cannot_reach_gallery_using_earlier_pass(self):
        import image_engine_gallery as gallery
        case=self.fixture();case.task['results'][0]['review']['patternPlacementMatched']=False
        with self.assertRaisesRegex(ValueError,'原图细节'):gallery.freeze(case.data,case.product)
    def test_variant_new_source_flags_are_required_in_addition_to_old_flags(self):
        import image_engine_gallery as gallery
        case=self.fixture()
        for index in range(6):
            task=case.tasks['red-'+str(index)];task['request']['generatedColourVariant'].update(version=v.NEXT_VERSION,sourceDetailContract=copy.deepcopy(case.task['sourceDetailContract']))
            task['results'][0]['review'].update(dict.fromkeys(d.FLAGS,True))
        gallery.freeze(case.data,case.product)
        del case.tasks['red-2']['results'][0]['review']['sourceColourMatched']
        with self.assertRaisesRegex(ValueError,'原图细节'):gallery.freeze(case.data,case.product)

if __name__=='__main__':unittest.main()
