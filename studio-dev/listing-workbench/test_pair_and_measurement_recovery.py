import copy,unittest
from unittest.mock import patch
import lifestyle_pair_correction as pair
from image_engine_suite_revision import digest
from size_measurement_notes import notes

def candidate():
    rows=[{'index':i,'image':'image'+str(i),'providerJobId':'job'+str(i),'prompt':'original complete prompt','references':['actual','template'],
        'aspectValid':True,'shot':{'sourceIndex':0,'apparelKind':'ins'if i in(3,4,5)else'size'if i==6 else'white','officialTemplate':{'id':str(i)}},
        'templateExecution':{'policy':'original'},'review':{'blocking':False,'identityPreserved':True,'issues':[]}}for i in range(7)]
    rows[5]['automaticAttempt']=2
    return {'id':'a'*32,'productId':'p','status':'needs_revision','request':{'lifestyleModelPolicy':'same-model-distinct-scenes-v1','references':['actual']},'results':rows,
        'automaticCorrections':[{'slot':5,'old':'unchanged'}],'attempts':[{'index':5,'actual':'old first image'}],
        'lifestyleSetReview':{'blocking':True,'issues':['actual garden repetition','actual pose repetition'],'pairs':[
            {'left':3,'right':4,'modelSame':True,'sceneDistinct':False,'presentationDistinct':True},
            {'left':3,'right':5,'modelSame':True,'sceneDistinct':True,'presentationDistinct':False},
            {'left':4,'right':5,'modelSame':True,'sceneDistinct':True,'presentationDistinct':True}]}}

class RecoveryTests(unittest.TestCase):
    def test_exact_original_chinese_note_and_structured_range_retained(self):
        self.assertEqual(notes({'sourceEvidence':{'note':'本源图19原表；手工测量可有1–3cm误差；这些为成衣尺寸。','tolerance':'1–3 cm'}}),['Manual measurement tolerance: 1–3 cm.'])
        self.assertEqual(notes({'sourceEvidence':{'tolerance':'1–3 cm'}}),['Measurement tolerance: 1–3 cm.'])
        self.assertEqual(notes({'sourceEvidence':{'note':'衣长85cm，腰围68cm。'}}),[])
        with self.assertRaises(ValueError):notes({'sourceEvidence':{'note':'手工测量可有1–3cm误差','tolerance':'2–4 cm'}})

    def test_only_real_pairwise_failed_targets_with_unused_allowance(self):
        self.assertEqual(pair.slots(candidate()),[3,4])
        clarified=candidate();clarified['lifestyleSetReview']['pairs'][1]['presentationDistinct']=True
        self.assertEqual(pair.slots(clarified),[4])
        for defect in ('used','unknown','per_image_failure','no_actual_pair_failure'):
            task=candidate()
            if defect=='used':task['automaticCorrections'].append({'slot':3})
            if defect=='unknown':task['pending']={'slot':'unknown'}
            if defect=='per_image_failure':task['results'][4]['review']['blocking']=True
            if defect=='no_actual_pair_failure':
                task['lifestyleSetReview']['pairs'][0]['sceneDistinct']=True
                task['lifestyleSetReview']['pairs'][1]['presentationDistinct']=True
            with self.subTest(defect=defect),self.assertRaises(ValueError):pair.slots(task)

    def test_one_existing_correction_scope_per_target_old_checks_and_other_pixels_retained(self):
        for passed in (True,False):
            task=candidate();before=copy.deepcopy(task);calls=[]
            task[pair.FIELD]={'phase':'queued','slots':[3,4],'priorResultsDigest':digest(task['results']),
                'originalResults':copy.deepcopy(task['results']),'originalSetReview':copy.deepcopy(task['lifestyleSetReview']),
                'compiled':{str(i):{'prompt':'correction','references':['actual','template'],'policy':'same original cap'}for i in (3,4)},'intents':{}}
            class Engine:
                save=staticmethod(lambda task:None)
                json_model=None
                @staticmethod
                def paid_image(t,prompt,refs,**kwargs):
                    calls.append(kwargs);return {'index':kwargs['result_index'],'image':'new'+str(kwargs['result_index']),'providerJobId':'real-new','aspectValid':True}
                @staticmethod
                def review(t,row,source):row['review']={'blocking':not passed,'identityPreserved':True,'issues':[]if passed else['actual defect']}
            with patch('consistent_lifestyle.review_set',return_value={'blocking':False,'issues':[]}):pair.execute(task,Engine)
            self.assertEqual([c['scope']for c in calls],['automatic-quality-correction-1']*2)
            self.assertEqual(task['status'],'completed'if passed else'needs_revision')
            for i in (0,1,2,5,6):self.assertEqual(task['results'][i],before['results'][i])
            self.assertEqual([c['slot']for c in task['automaticCorrections']],[5,3,4])
            self.assertFalse(task['attempts'][1]['review']['blocking'])
            with self.assertRaises(ValueError):pair.execute(task,Engine)

if __name__=='__main__':unittest.main()
