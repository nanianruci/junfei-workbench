import copy
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from PIL import Image
import lifestyle_source_person_scene as scene
from lifestyle_source_person_scene import validate_plan


class SourcePersonSceneTests(unittest.TestCase):
    def test_contain_container_normalizes_without_clipping_or_new_coordinates(self):
        box=scene.contained_box([.224,.164,.88,.836],(1920,2560))
        self.assertEqual(box,[.35,.16375,.6275,.83625])
        self.assertLessEqual(box[0]+box[2],1)
        self.assertEqual(box[1]+box[3],1)
        with self.assertRaises(ValueError):scene.contained_box([.9,.1,.8,.8],(1920,2560))

    def test_only_fully_transparent_overscan_can_be_dropped(self):
        import numpy as np
        alpha=np.zeros((100,100),dtype='float32');alpha[10:90,20:75]=1
        proof=scene.overscan_proof([.224,.164,.88,.836],(100,100),alpha)
        self.assertEqual(proof['outsideNontransparentPixels'],0)
        with self.assertRaises(ValueError):scene.overscan_proof([.224,.164,.88,.836],(100,100),np.ones((100,100),dtype='float32'))

    def test_cleaned_background_can_finish_without_replaying_generation(self):
        template={'id':'T','url':'template','sha256':'template-sha','promptSha256':'prompt-sha','prompt':'complete original'}
        shot={'officialTemplate':template};old={'shot':shot}
        plate={'image':'clean','raw':'clean-raw','prompt':'removal only','references':['original-raw'],'providerJobId':'cleanup-job'}
        original={'prompt':'complete original','references':['person','template'],'providerJobId':'original-job'}
        task={'id':'leaf','request':{},'results':[old],'plan':{'shots':[shot]},'pending':{'slot':'recorded'},
              'sourcePersonScene':{'selectedPerson':{'url':'person','sha256':'source-sha'},
                'plan':{'sourceLayers':[]},'cleanup':{'originalPlate':original}}}
        engine=SimpleNamespace(cache=lambda _: {'url':'composed','sha256':'result-sha'},save=lambda _:None,json_model=None,
            review=lambda _,row,source:row.update(review={'blocking':False,'issues':[],'identityPreserved':True}))
        with patch.object(scene,'compose',return_value=(Image.new('RGB',(10,10)),[])),patch('consistent_lifestyle.review_set',return_value={'blocking':False}):
            scene.finish(task,engine,old,shot,plate,original['prompt'])
        self.assertEqual(task['status'],'completed');self.assertNotIn('pending',task)
        self.assertEqual(plate['references'],['original-raw'])
        self.assertEqual(task['results'][0]['templateExecution']['backgroundTemplateOriginProviderJobId'],'original-job')

    def test_source_person_must_be_the_complete_selected_portrait(self):
        plan={'reason':'C46 exact selected person and actual macro','sourceLayers':[
            {'kind':'wearer','sourceIndex':1,'crop':[0,0,1,1],'box':[.3,.1,.7,.9],'shape':'rectangle'},
            {'kind':'detail','sourceIndex':2,'crop':[.2,.2,.2,.2],'box':[.05,.2,.2,.2],'shape':'ellipse'}]}
        validate_plan(plan)
        for key,value in [('sourceIndex',0),('crop',[0,.1,1,.9]),('shape','ellipse')]:
            wrong=copy.deepcopy(plan);wrong['sourceLayers'][0][key]=value
            with self.assertRaises(ValueError):validate_plan(wrong)
        wrong=copy.deepcopy(plan);wrong['sourceLayers'][1]['box']=[.9,.9,.2,.2]
        with self.assertRaises(ValueError):validate_plan(wrong)


if __name__=='__main__':unittest.main()
