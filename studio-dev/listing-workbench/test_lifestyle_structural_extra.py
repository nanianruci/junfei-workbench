import copy,unittest
from lifestyle_structural_extra import validate,TEMPLATE,COLOUR_TEMPLATE

def fixture():
    review={'blocking':True,'sourceStructureMatched':False,'identityPreserved':True,'modelConsistencyPreserved':True,
      'sourceColourMatched':True,'patternPlacementMatched':True,'templateFollowed':True,'issues':['The source rear vent is shorter.']}
    old={'index':0,'automaticAttempt':2,'providerJobId':'second','derivedFromFailedProviderJobId':'first','shot':{'apparelKind':'ins','officialTemplate':{'id':TEMPLATE}},'review':review,'compositionReview':{'pass':True}}
    task={'id':'leaf','productId':'P','status':'needs_revision','request':{'count':1,'sourceDetailPolicy':'source-grounded-details-v1'},'results':[old],
      'attempts':[{'index':0,'providerJobId':'first'}],'automaticCorrections':[{'slot':0}]}
    grant={'sourceTaskId':'leaf','confirmed':True,'maximumTotalAttempts':3,'userInstruction':'Rework this actual rear vent from the real source, keep other content.'}
    return task,grant

class ExtraTests(unittest.TestCase):
    def test_colour_edit_cannot_hide_a_remaining_structure_failure(self):
        task,grant=fixture();row=task['results'][0];row['shot']['officialTemplate']['id']=COLOUR_TEMPLATE
        row['review'].update(sourceStructureMatched=True,sourceColourMatched=False,issues=['The coat shell differs from the source colour.'])
        validate(task,grant,'colour')
        row['review']['sourceStructureMatched']=False
        with self.assertRaises(ValueError):validate(task,grant,'colour')
    def test_third_edit_is_bounded_to_actual_remaining_structure_failure(self):
        task,grant=fixture();validate(task,grant)
        for edit in ['count','colour','used']:
            value=copy.deepcopy(task)
            if edit=='count':value['request']['count']=7
            elif edit=='colour':value['results'][0]['review']['sourceColourMatched']=False
            else:value['results'][0]['automaticAttempt']=3
            with self.assertRaises(ValueError):validate(value,grant)
        grant['maximumTotalAttempts']=4
        with self.assertRaises(ValueError):validate(task,grant)

if __name__=='__main__':unittest.main()
