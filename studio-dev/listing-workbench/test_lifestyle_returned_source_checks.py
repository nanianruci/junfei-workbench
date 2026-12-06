import copy,unittest
from lifestyle_returned_source_checks import validate

def pair():
    req={'mode':'suite','count':1,'referenceSha256':['actual-front','actual-back','actual-detail'],
         'lifestyleModelPolicy':'same-model-distinct-scenes-v1','apparelSuite':{'productFacts':{},'consistency':{'modelReference':{'sha256':'actual-person'}}}}
    row={'index':0,'aspectValid':True,'shot':{'apparelKind':'ins'},'review':{'blocking':False,'identityPreserved':True,'modelConsistencyPreserved':True,'templateFollowed':True,'issues':[]}}
    task={'id':'leaf','productId':'P','status':'completed','request':req,'results':[row]}
    base={'productId':'P','request':copy.deepcopy(req)};base['request']['sourceDetailPolicy']='source-grounded-details-v1'
    return task,base

class SourceChecksTests(unittest.TestCase):
    def test_only_missing_checks_can_be_completed(self):
        task,base=pair();validate(task,base)
        task['results'][0]['review']['sourceColourMatched']=False
        with self.assertRaises(ValueError):validate(task,base)
    def test_source_identity_or_person_changes_are_rejected(self):
        for field in ['referenceSha256','apparelSuite']:
            task,base=pair();task['request'][field]=[]if field=='referenceSha256'else{}
            with self.assertRaises(ValueError):validate(task,base)

if __name__=='__main__':unittest.main()
