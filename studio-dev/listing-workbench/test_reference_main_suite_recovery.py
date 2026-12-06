import copy,unittest,json,sqlite3
from types import SimpleNamespace
from unittest.mock import patch
import reference_main_suite_recovery as recovery

def fixture():
    req={'mode':'suite','count':7,'sourceMainBackgroundPolicy':'source-foreground-to-white-v1',
      'mainProductionPolicy':'original-source-main-v1','sourceDetailPolicy':'source-grounded-details-v1',
      'lifestyleModelPolicy':'same-model-distinct-scenes-v1','apparelSuite':{'counts':copy.deepcopy(recovery.COUNTS)},
      'referenceSha256':['real'],'officialTemplates':[{'id':'actual','prompt':'complete'}]}
    base={'id':'original','productId':'P','status':'failed','request':req,'sourceMainProductionStarted':{'0':True},
      'sourceMainArtifacts':{'0':{}},'error':'原片前景/衣料/白底独立核实未通过：actual failed background',
      'sourceMainMaskReviews':{'0':{'issues':['actual failed background']}},'sourceDetailContract':{'source':'real'},
      'plan':{'shots':[{'apparelKind':kind} for kind in recovery.ORDER]},'plannerProposal':{'shots':[{} for _ in range(7)]}}
    return base

class RecoveryTests(unittest.TestCase):
    def test_new_scene_keeps_original_main_request_and_six_result_bytes(self):
        req={'mode':'suite','count':7,'references':['truth'],'referenceSha256':['sha'],recovery.FIELD:{'source':'original'},'mainProductionPolicy':'explicit','referenceGeneratedMain':{'colourKey':'khaki'}}
        rows=[{'index':i,'image':'original'+str(i)}for i in range(7)];task={'id':'T','request':copy.deepcopy(req),'results':copy.deepcopy(rows),'automaticCorrections':[]}
        task['results'][5]={'index':5,'image':'new-original-template'};task['request']['officialTemplates']=['new-template']
        task['lifestyleSceneReplacement']={'phase':'completed','grant':{'slot':5,'sourceTaskId':'T'},'priorRequest':req,'priorSignature':recovery.digest(req),'originalResults':rows,'originalAutomaticCorrections':[]}
        self.assertEqual(recovery.main_request(task,rows[0]),req)
        task['request']['referenceSha256']=['changed']
        with self.assertRaises(ValueError):recovery.main_request(task,rows[0])
        task['request']['referenceSha256']=['sha'];task['results'][1]['image']='changed-passed-detail'
        with self.assertRaises(ValueError):recovery.main_request(task,rows[0])

    def test_main_ledger_rejects_unrecorded_or_extra_generation(self):
        conn=sqlite3.connect(':memory:')
        conn.execute('create table submission_attempts(product_id,slot,state,body)')
        class Borrowed:
            def execute(self,*args):return conn.execute(*args)
            def close(self):pass
        task={'id':'new','request':{'referenceGeneratedMain':{'colourKey':'khaki'}},'attempts':[]}
        row={'index':0,'providerJobId':'provider1'}
        with patch.object(recovery,'verify_scope'),patch('image_provider.storage',return_value=Borrowed()),patch('reference_generated_main.verify',return_value={'verified':True}):
            with self.assertRaises(ValueError):recovery.verify_main_result(task,row,{'id':'P'},None)
            conn.execute('insert into submission_attempts values(?,?,?,?)',('P','image-engine-new-0','recorded',json.dumps({'externalId':'provider1'})))
            self.assertEqual(recovery.verify_main_result(task,row,{'id':'P'},None),{'verified':True})
            conn.execute('insert into submission_attempts values(?,?,?,?)',('P','image-engine-new-0-extra','recorded',json.dumps({'externalId':'extra'})))
            with self.assertRaises(ValueError):recovery.verify_main_result(task,row,{'id':'P'},None)
        conn.close()

    def test_only_terminal_unsubmitted_full_suite_can_enter(self):
        base=fixture();self.assertTrue(recovery.eligible(base))
        for change in ['pending','results','attempts','providerJobId','automaticCorrections']:
            value=copy.deepcopy(base);value[change]=[{'exists':True}]
            self.assertFalse(recovery.eligible(value))
        value=copy.deepcopy(base);value['status']='planning';self.assertFalse(recovery.eligible(value))
        value=copy.deepcopy(base);value['request']['apparelSuite']['counts']['white']=2;self.assertFalse(recovery.eligible(value))

    def test_original_failure_templates_and_product_truth_are_immutable(self):
        base=fixture();req=copy.deepcopy(base['request']);product={'id':'P','material':'polyester'}
        with patch('image_engine_gallery.product_truth',side_effect=lambda p:p):
            req[recovery.FIELD]={'version':recovery.VERSION,'sourceTaskId':'original','baseDigest':recovery.digest(base),
              'productTruthSha256':recovery.digest(product),'newSourceAnalyses':0,'newSuitePlans':0,
              'maximumMainGenerations':2,'qualityThresholdsChanged':False}
            engine=SimpleNamespace(get=lambda task_id:base)
            recovery.verify_scope(req,product,engine)
            wrong=copy.deepcopy(req);wrong['officialTemplates'][0]['prompt']='short substitute'
            with self.assertRaises(ValueError):recovery.verify_scope(wrong,product,engine)
            with self.assertRaises(ValueError):recovery.verify_scope(req,{'id':'P','material':'cotton'},engine)
            base['results']=[{'unreviewed':True}]
            with self.assertRaises(ValueError):recovery.verify_scope(req,product,engine)

if __name__=='__main__':unittest.main()
