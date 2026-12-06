import copy
import threading
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
import source_main_class_disagreement as recovery
from image_engine_suite_revision import digest


class ClassDisagreementTests(unittest.TestCase):
    def setUp(self):
        self.source=Image.new('RGB',(100,100),'white')
        self.cloth=np.zeros((100,100),'uint8');self.cloth[10:80,10:50]=3;self.cloth[15:50,60:65]=1
        self.human=np.zeros_like(self.cloth);self.human[self.cloth>0]=4
        self.old=Image.fromarray((self.cloth==1).astype('uint8')*255)
        class Parser:
            manifest={'revision':'isolated-pinned-parser'}
            def __init__(self,value):self.value=value
            def predict(self,image):return self.value.copy()
        self.patches=[patch('garment_auto.parser',return_value=Parser(self.cloth)),
            patch('garment_auto.human_parser',return_value=Parser(self.human)),
            patch('image_fidelity.selection',return_value=(self.old,{'isolated':True})),
            patch('image_fidelity.refine_supported',side_effect=lambda image,semantic:(Image.fromarray(semantic.astype('uint8')*255),{'isolated':True}))]
        for p in self.patches:p.start();self.addCleanup(p.stop)
        self.base={'id':'a'*32,'productId':'p','productName':'Isolated corduroy coat','status':'failed','error':'服装主体证据不足',
            'request':{'mode':'suite','count':7,'mainProductionPolicy':'original-source-main-v1','fidelityPolicy':{'garmentKind':'upper'}},
            'sourceMainProductionStarted':{'0':True},'plan':{'shots':[{'apparelKind':'white','sourceIndex':0}]+[{}]*6},
            'plannerProposal':{'shots':[{}]*7},'sourceDetailContract':{'parts':['isolated']},'results':[]}

    def test_candidate_requires_cross_class_consensus_and_never_approves_ownership(self):
        mask,proof=recovery.candidate(self.source)
        self.assertEqual(np.asarray(mask).sum()/255,2800)
        self.assertFalse(proof['maskOwnershipApproved']);self.assertFalse(proof['sourcePhotoEdited'])
        self.assertFalse(proof['qualityThresholdsChanged'])

    def test_ambiguous_alternate_or_noncollapsed_old_mask_rejected(self):
        self.human[self.cloth==3]=0
        with self.assertRaises(ValueError):recovery.candidate(self.source)
        self.human[self.cloth==3]=4
        with patch('image_fidelity.selection',return_value=(Image.new('L',(100,100),255),{})):
            with self.assertRaises(ValueError):recovery.candidate(self.source)

    def test_only_local_zero_output_failure_is_eligible(self):
        self.assertTrue(recovery.eligible(self.base))
        for change in [{'status':'submission_unknown'},{'results':[{}]},{'sourceMainMaskReviews':{'0':{}}},{'pending':{'slot':0}},{'productName':'Isolated dress'}]:
            self.assertFalse(recovery.eligible({**self.base,**change}))

    def test_same_task_certificate_replays_mask_and_original_failure(self):
        mask,proof=recovery.candidate(self.source)
        task=copy.deepcopy(self.base);task['request']['references']=['source'];task['request']['referenceSha256']=['hash']
        old=copy.deepcopy(task);scope={'originalSnapshot':old,'originalDigest':digest(old),'requestDigest':digest(task['request']),'candidate':proof}
        task[recovery.FIELD]=scope
        class Engine:
            def get(self,tid):return task
        record={'taskId':task['id'],'sourceClassDisagreement':{'policy':recovery.POLICY,'originalTaskId':task['id'],'originalDigest':digest(old),'candidate':proof}}
        recovery.verify(record,self.source,mask,Engine())
        with self.assertRaises(ValueError):recovery.verify(record,self.source,Image.new('L',mask.size),Engine())
        self.assertEqual(old['sourceMainProductionStarted'],{'0':True})

    def test_photo_intent_cannot_repeat(self):
        task={recovery.FIELD:{'phase':'producing'}}
        class Engine:
            def save(self,value):pass
        _,proof=recovery.candidate(self.source);task[recovery.FIELD]['candidate']=proof
        recovery.selection(task,self.source,Engine())
        with self.assertRaises(ValueError):recovery.selection(task,self.source,Engine())

    def instance_failure(self):
        old=copy.deepcopy(self.base);task=copy.deepcopy(old)
        task[recovery.FIELD]={'phase':'producing','photoProductionIntent':True,'originalSnapshot':old,
            'originalDigest':digest(old),'requestDigest':digest(task['request']),'planDigest':digest(task['plan'])}
        task['sourceMainArtifacts']={'0':{'files':{'isolated':True}}}
        task['sourceMainMaskReviews']={'0':{'targetCategoryCorrect':True,'maskExcludesBackground':True,
            'neutralWhiteBackgroundAlreadyPresent':True,'completeVisibleGarmentRetained':False,'maskOnlyTargetGarment':False,
            'issues':['isolated collar miss and jeans leak']}}
        return task

    def test_instance_correction_requires_actual_independent_failure(self):
        task=self.instance_failure();self.assertTrue(recovery.instance_eligible(task))
        task['sourceMainMaskReviews']['0']['completeVisibleGarmentRetained']=True
        self.assertFalse(recovery.instance_eligible(task))

    def test_instance_selection_cannot_treat_unverified_return_as_pass(self):
        task=self.instance_failure();before=copy.deepcopy(task[recovery.FIELD])
        task[recovery.INSTANCE]={'phase':'producing','candidate':{'previousMaskReview':task['sourceMainMaskReviews']['0']}}
        class Engine:
            def save(self,value):pass
        with patch('automatic_garment_selection.prepare',return_value=(Image.new('L',(100,100)),{'accepted':False,'verified':False})):
            with self.assertRaises(ValueError):recovery.selection(task,self.source,Engine())
        self.assertEqual(task[recovery.FIELD],before)


if __name__=='__main__':unittest.main()
