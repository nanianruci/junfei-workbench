import copy,hashlib,threading,unittest
from unittest.mock import patch
from PIL import Image,ImageDraw
import foreground_main_recovery as recovery
import source_main_cutout as cutout
from image_engine_suite_revision import digest


def original():
    tid='a'*32;response={**dict.fromkeys(cutout.FLAGS,True),'issues':[],'observations':'Complete source garment','garmentBox':[.3,.23,.705,.84]}
    semantic={**dict.fromkeys(recovery.SEMANTIC,True),'blocking':False,'issues':[]}
    proof={'version':cutout.CERTIFICATE,'taskId':tid,'kind':'lower','response':response,'sourceUrl':'source','sourceSha256':'s','sourceMaskUrl':'mask','sourceMaskSha256':'m','imageUrl':'old','imageSha256':'old-sha','mappedMaskUrl':'mapped-old','mappedMaskSha256':'ma','digest':'old-proof'}
    return {'id':tid,'productId':'p','status':'failed','error':"OpenCV(4.14.0) assertion K > 0 in function 'cv::kmeans'",'signature':'original-request-signature','request':{'mode':'suite','count':7,'mainProductionPolicy':'original-source-main-v1','sourceMainBackgroundPolicy':cutout.POLICY,'sourceDetailPolicy':'source-grounded-details-v1','templateExecutionPolicy':'official-artwork-v1','fidelityPolicy':{'garmentKind':'lower'},'references':['source'],'referenceSha256':['s']},'results':[{'index':0,'productionMethod':'verified-source-pixel-main-v1','providerJobId':None,'sourceMainTaskId':tid,'shot':{'apparelKind':'white'},'sourcePixelMainProof':proof,'review':{'blocking':True,'semanticReview':semantic,**dict.fromkeys(recovery.SEMANTIC,True)},'compositionReview':{'pass':False,'issues':[{'code':'SUBJECT_TOO_SMALL'}]}}],'sourceMainMaskReviews':{'0':response},'sourceMainArtifacts':{'0':{'files':{}}},'sourceDetailContract':{'digest':'contract'},'plan':{'shots':[{'index':0,'sourceIndex':0},{'index':1,'sourceIndex':0,'apparelKind':'seller','layout':'detail','officialTemplate':{'id':'real'}}]+[{'index':i}for i in range(2,7)]},'sourceMainInstanceSelection':{'attempts':[{'real':'selection history'}]}}


class ForegroundRecoveryTests(unittest.TestCase):
    def test_only_settled_local_sampling_error_and_narrow_verified_main_are_eligible(self):
        self.assertTrue(recovery.eligible(original()))
        for kind in ['pending','colour','structure','other_numeric','provider','attempt','extra_result','used','unknown','wrong_count','mask']:
            task=original()
            if kind=='pending':task['pending']={'slot':'unknown'}
            if kind=='colour':task['results'][0]['review']['semanticReview']['sourceColourMatched']=False
            if kind=='structure':task['results'][0]['review']['semanticReview']['issues']=['changed skirt']
            if kind=='other_numeric':task['results'][0]['compositionReview']['issues'].append({'code':'LOW_AREA'})
            if kind=='provider':task['providerJobId']='unknown'
            if kind=='attempt':task['attempts']=[{'providerJobId':'returned'}]
            if kind=='extra_result':task['results'].append(copy.deepcopy(task['results'][0]))
            if kind=='used':task[recovery.FIELD]={'phase':'already_used'}
            if kind=='unknown':task['error']='provider timeout'
            if kind=='wrong_count':task['request']['count']=1
            if kind=='mask':task['sourceMainMaskReviews']['0']['completeVisibleGarmentRetained']=False
            with self.subTest(kind=kind):self.assertFalse(recovery.eligible(task))

    def test_start_keeps_original_id_request_and_all_failed_evidence_and_is_idempotent(self):
        task=original();before=copy.deepcopy(task);launched=[]
        class Engine:
            LOCK=threading.RLock();ACTIVE=set()
            get=staticmethod(lambda tid:task)
            asset=staticmethod(lambda url:(Image.new('RGB',(200,300)),'s')if url=='source'else(Image.new('L',(200,300)),'m'))
            assert_assets=staticmethod(lambda t:None);require_codex=staticmethod(lambda:None);save=staticmethod(lambda t:None)
            launch=staticmethod(lambda tid:launched.append(tid))
        data={'productId':'p','resumeForegroundMainFraming':task['id']}
        with patch('source_main_measurement.verify'),patch('source_detail_contract.assert_contract'),patch('source_main_cutout.verify_matte'),patch('foreground_native_frame.frame',return_value=(None,{'actual':'geometry'})),patch.object(recovery,'assert_no_image_submissions'):
            first=recovery.start(data,{'id':'p'},Engine());second=recovery.start(data,{'id':'p'},Engine())
        self.assertIs(first,second);self.assertEqual(launched,[before['id']]);self.assertEqual(first['id'],before['id'])
        self.assertEqual(first['request'],before['request']);self.assertEqual(first['signature'],before['signature'])
        self.assertEqual(first[recovery.FIELD]['originalSnapshot'],before)
        self.assertEqual(first[recovery.FIELD]['originalDigest'],digest(before))
        self.assertEqual(first['sourceMainInstanceSelection'],before['sourceMainInstanceSelection'])
        self.assertEqual(first[recovery.FIELD]['maximumAdditionalMainReviews'],1)
        self.assertEqual(first[recovery.FIELD]['newImageGenerationsForMain'],0)
        with self.assertRaises(ValueError):recovery.start(data,{'id':'other'},Engine())

    def test_started_or_modified_recovery_does_not_send_another_review(self):
        task=original();scope={'phase':'review_started'};task[recovery.FIELD]=scope
        class Engine:pass
        with self.assertRaisesRegex(ValueError,'只能核对'):recovery.ensure_main(task,Engine())
        scope.update(phase='queued',originalSnapshot=original(),originalDigest='changed')
        with self.assertRaisesRegex(ValueError,'变化'):recovery.ensure_main(task,Engine())

    def test_one_new_local_image_requires_its_own_review_before_suffix_can_resume(self):
        for succeeds in (True,False):
            task=original();before=copy.deepcopy(task);white=Image.new('RGB',(200,300),'white');mask=Image.new('L',white.size)
            ImageDraw.Draw(white).rectangle((60,70,140,250),fill='black');ImageDraw.Draw(mask).rectangle((60,70,140,250),fill=255)
            from foreground_native_frame import frame
            _,geometry=frame(white,mask,task['results'][0]['sourcePixelMainProof']['response']['garmentBox'])
            scope={'phase':'queued','originalSnapshot':copy.deepcopy(task),'originalDigest':digest(task),'requestDigest':digest(task['request']),'planDigest':digest(task['plan']),'geometry':geometry};task[recovery.FIELD]=scope
            assets={'source':(white,'s'),'mask':(mask,'m')};reviews=[]
            class Engine:
                asset=staticmethod(lambda url:assets[url]);save=staticmethod(lambda value:None)
                @staticmethod
                def cache(image):
                    sha=hashlib.sha256(image.tobytes()).hexdigest();url='generated-'+str(len(assets));assets[url]=(image.copy(),sha);return{'url':url,'sha256':sha}
                @staticmethod
                def review(current,row,source):
                    reviews.append(row['image']);row['review']={'blocking':not succeeds,'identityPreserved':True,'issues':[]if succeeds else['actual defect']};row['compositionReview']={'pass':succeeds,'sha256':assets[row['image']][1]}
            with patch('source_main_measurement.verify'),patch('source_main_cutout.verify_matte',return_value=white),patch('source_main_measurement.register',side_effect=lambda r,e:{**r,'digest':digest(r)}),patch('source_main_candidate_proof.preserved_main_proof')as main:
                result=recovery.ensure_main(task,Engine())
                self.assertEqual(result,succeeds);self.assertEqual(len(reviews),1)
                self.assertEqual(scope['originalSnapshot'],before);self.assertEqual(task['request'],before['request'])
                self.assertNotEqual(task['results'][0]['image'],'old')
                self.assertTrue(scope['originalSnapshot']['results'][0]['review']['blocking'])
                if succeeds:
                    main.assert_called_once();self.assertEqual(task['sourceSuiteFidelityResume']['slot'],1)
                    self.assertEqual(task['sourceSuiteFidelityResume']['originalCorrectionCount'],0)
                    self.assertEqual(task['sourceSuiteFidelityResume']['retainedResultsDigest'],digest(task['results']))
                    self.assertTrue(recovery.ensure_main(task,Engine()));self.assertEqual(len(reviews),1)
                else:
                    main.assert_not_called();self.assertNotIn('sourceSuiteFidelityResume',task)
                    self.assertEqual(task['status'],'needs_revision')
                    with self.assertRaises(ValueError):recovery.ensure_main(task,Engine())


if __name__=='__main__':unittest.main()
