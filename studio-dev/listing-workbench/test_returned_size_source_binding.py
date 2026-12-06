import copy,hashlib,json,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
import app_paths,returned_size_source_binding as module


class SizeBindingTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);self.data=self.root/'artifacts/pilot/data';self.data.mkdir(parents=True)
        self.folder=self.root/'artifacts/evidence';self.folder.mkdir();raw=b'actual source chart bytes';sha=hashlib.sha256(raw).hexdigest()
        (self.folder/'current-source-size-chart.jpg').write_bytes(raw);self.url='https://detail.1688.com/offer/1.html'
        (self.folder/'dom.json').write_text(json.dumps({'images':[{'url':'https://source/chart.jpg'}]}))
        path=self.folder/'proof.json';path.write_text(json.dumps({'sourcePage':self.url,'observedURL':'https://source/chart.jpg','sha256':sha,'DOMObservation':str(self.folder/'dom.json')}))
        self.product={'id':'p','sourceUrl':self.url,'supplierSizeEvidence':{'sourceUrl':self.url,'sha256':sha,'units':'cm','columns':['Size','Bust'],'rows':[['S','114'],['M','120']],'currentSourceRecheck':{'downloadProof':str(path)}}}
        self.task={'id':'a'*32,'productId':'p','status':'completed','request':{'apparelSuite':{'sizeChart':{'source':self.url,'units':'cm','columns':['Size','Bust'],'rows':[{'size':'S','Bust':'114'},{'size':'M','Bust':'120'}]}}},'results':[{}for _ in range(6)]+[{'index':6,'image':'actual_chart_output','shot':{'apparelKind':'size'},'review':{'blocking':False,'identityPreserved':True,'readableCorrectInformation':True}}]}
        self.task['results'][6].update(productionMethod='verified-size-data-typesetting',sharedAcrossAllVariants=True,
            sizeDataSha256=hashlib.sha256(json.dumps(self.task['request']['apparelSuite']['sizeChart'],sort_keys=True,ensure_ascii=False).encode()).hexdigest())
        class Engine:
            LOCK=threading.RLock();ACTIVE=set()
            def get(_self,tid):return self.task
            def save(_self,task):self.task=task
            def asset(_self,url):return None,'1'*64
        self.engine=Engine();patcher=patch.object(app_paths,'DATA',self.data);patcher.start();self.addCleanup(patcher.stop)

    def test_binding_adds_real_source_sha_without_changing_request_or_actual_chart_review(self):
        before=copy.deepcopy(self.task)
        module.start({'productId':'p',module.ENTRY:self.task['id']},self.product,self.engine)
        chart=module.effective_chart(self.task,self.product,self.engine)
        self.assertEqual(chart['sourceEvidence']['sha256'],self.product['supplierSizeEvidence']['sha256'])
        self.assertEqual(before['request'],self.task['request']);self.assertEqual(before['results'],self.task['results'])
        self.assertEqual(self.task[module.FIELD]['proof']['newModelCalls'],0);self.assertFalse(self.task[module.FIELD]['proof']['humanReviewed'])

    def test_wrong_source_rows_and_source_image_bytes_are_rejected(self):
        p=copy.deepcopy(self.product);p['supplierSizeEvidence']['rows'][0][1]='999'
        with self.assertRaises(ValueError):module.proof(self.task,p,self.engine)
        (self.folder/'current-source-size-chart.jpg').write_bytes(b'changed')
        with self.assertRaises(ValueError):module.proof(self.task,self.product,self.engine)

    def test_failed_chart_and_changed_old_source_field_are_not_metadata_completion(self):
        t=copy.deepcopy(self.task);t['results'][6]['review']['blocking']=True
        with self.assertRaises(ValueError):module.proof(t,self.product,self.engine)
        t=copy.deepcopy(self.task);t['request']['apparelSuite']['sizeChart']['sourceEvidence']={'sha256':'2'*64}
        with self.assertRaises(ValueError):module.proof(t,self.product,self.engine)

    def test_changed_current_chart_output_does_not_inherit_previous_binding(self):
        module.start({'productId':'p',module.ENTRY:self.task['id']},self.product,self.engine)
        self.task['results'][6]['image']='different_output'
        with self.assertRaises(ValueError):module.effective_chart(self.task,self.product,self.engine)


if __name__=='__main__':unittest.main()
