import copy,unittest
from resume_image_batch_after_repair import repaired_stop


class BatchRepairResumeTests(unittest.TestCase):
    def setUp(self):
        self.task={'id':'old','productId':'p','requestId':'request','request':{'unchanged':True},'status':'completed',
            'results':[{'image':'actual','review':{'blocking':False,'identityPreserved':True,'issues':[]},'compositionReview':{'pass':True}}]}
        self.state={'accountId':1,'stopped':{'cause':'nonpassing_native_task','job':1,'taskId':'old'},
            'jobs':[{'taskId':'old','requestId':'request','task':copy.deepcopy(self.task)},{'requestId':'unsubmitted'}]}
        self.control={'enabled':True,'schedulerEnabled':False,'currentProductId':'p'}

    def test_preserves_original_stop_and_ids_without_claiming_a_stage(self):
        result=repaired_stop(self.state,{'old':self.task},self.control,{})
        self.assertEqual(result['jobs'],self.state['jobs']);self.assertNotIn('stopped',result)
        self.assertEqual(result['stopHistory'][0]['stopped'],self.state['stopped']);self.assertIn('stopped',self.state)

    def test_user_stop_and_disabled_controller_never_resume(self):
        with self.assertRaises(ValueError):repaired_stop(self.state,{'old':self.task},self.control,{'action':'stop'})
        for key,value in [('enabled',False),('schedulerEnabled',True)]:
            with self.assertRaises(ValueError):repaired_stop(self.state,{'old':self.task},{**self.control,key:value},{})

    def test_unknown_failure_or_changed_original_request_never_resume(self):
        for key,value in [('status','failed'),('pending',{'unknown':True}),('request',{'changed':True})]:
            with self.assertRaises(ValueError):repaired_stop(self.state,{'old':{**self.task,key:value}},self.control,{})

    def test_unresolved_actual_qa_never_resume(self):
        task=copy.deepcopy(self.task);task['results'][0]['review']['blocking']=True
        with self.assertRaises(ValueError):repaired_stop(self.state,{'old':task},self.control,{})


if __name__=='__main__':unittest.main()
