import copy,unittest
from commercial_foreground_photo import measurement_only_upper,eligible

def fixture():
    review={'accepted':False,'misses':[],'leaks':[{'kind':'other_garment','evidence':'separate sheer inner layer'}]}
    row={'state':'rejected','quality':{'accepted':False,'issues':['independent_cloth_core_not_covered']},'independentReview':review}
    return {'status':'failed','error':'自动选区在2次有界分析后仍未通过，未交付未核实蒙版','request':{'mode':'suite','count':7,'fidelityPolicy':{'garmentKind':'upper'},'sourceMainBackgroundPolicy':'source-foreground-to-white-v1'},'sourceMainInstanceSelection':{'state':'rejected','verified':False,'accepted':False,'imageGenerationSubmitted':False,'attempts':[copy.deepcopy(row),copy.deepcopy(row)]},'sourceMainInstanceVision':[{'state':'returned'}for _ in range(4)]}

class MeasurementUpperTests(unittest.TestCase):
    def test_internal_layer_measurement_can_get_new_photo_review_without_mask_approval(self):
        t=fixture();before=copy.deepcopy(t);self.assertTrue(measurement_only_upper(t));self.assertTrue(eligible(t));self.assertEqual(t,before)
    def test_unknown_calls_real_garment_errors_and_actual_existing_results_are_not_restarted(self):
        for kind in ['unknown','miss','background','numeric','result','submitted']:
            t=fixture()
            if kind=='unknown':t['sourceMainInstanceVision'][0]['state']='unknown'
            if kind=='miss':t['sourceMainInstanceSelection']['attempts'][0]['independentReview']['misses']=[{'evidence':'missing sold sleeve'}]
            if kind=='background':t['sourceMainInstanceSelection']['attempts'][0]['independentReview']['leaks'][0]['kind']='background'
            if kind=='numeric':t['sourceMainInstanceSelection']['attempts'][0]['quality']['issues']=['missing_source_anchor']
            if kind=='result':t['results']=[{'image':'already_returned'}]
            if kind=='submitted':t['sourceMainInstanceSelection']['imageGenerationSubmitted']=True
            self.assertFalse(measurement_only_upper(t),kind)
    def test_lower_garment_and_nonstandard_suite_remain_separate(self):
        for key,value in [('count',4),('mode','colour'),('fidelityPolicy',{'garmentKind':'lower'})]:
            t=fixture();t['request'][key]=value;self.assertFalse(measurement_only_upper(t))

if __name__=='__main__':unittest.main()
