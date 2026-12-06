import copy
import unittest
from unittest.mock import patch
import image_engine

from lifestyle_scene_replacement import validate


class SceneAdoptionDispatchTests(unittest.TestCase):
    def test_new_scene_adoption_does_not_replay_completed_detail_scope(self):
        task={'id':'test','request':{},'status':'queued','lifestyleSceneReplacement':{'phase':'queued'},
              'sourceDetailLayoutRework':{'correction':{'finalLayoutRepair':{'phase':'completed'}}}}
        def finish(value,engine):value['status']='completed'
        with patch.object(image_engine,'get',return_value=task),patch.object(image_engine,'assert_assets'),patch.object(image_engine,'save'),patch('lifestyle_scene_replacement.execute',side_effect=finish)as adopted,patch('source_detail_final_layout_repair.execute',side_effect=AssertionError('Old scope replayed')):
            image_engine.process('test')
        adopted.assert_called_once();self.assertEqual(task['status'],'completed')


def pair():
    kinds=['white','seller','seller','ins','ins','ins','size'];rows=[]
    for slot,kind in enumerate(kinds):
        rows.append({'index':slot,'aspectValid':True,'review':{'blocking':slot==5,'identityPreserved':True,
                     'issues':['too small']if slot==5 else[]},'shot':{'apparelKind':kind,'officialTemplate':{'id':str(slot)}}})
    req={'mode':'suite','count':7,'referenceSha256':['source-a','source-b','source-c'],
         'lifestyleModelPolicy':'same-model-distinct-scenes-v1','apparelSuite':{'productFacts':{'material':'Polyester'},
         'consistency':{'modelReference':{'sha256':'selected-person'}}}}
    base={'productId':'P','status':'needs_revision','results':rows,'request':req,
          'plan':{'shots':[row['shot']for row in rows]}}
    row=copy.deepcopy(rows[5]);row['index']=0;row['review']={'blocking':False,'identityPreserved':True,'issues':[]}
    row['shot']['officialTemplate']={'id':'different-template'}
    leaf={'productId':'P','status':'completed','results':[row],'request':{**copy.deepcopy(req),'count':1}}
    return base,leaf


class LifestyleReplacementTests(unittest.TestCase):
    def test_only_one_failed_scene_can_receive_same_person_same_product_new_template(self):
        base,leaf=pair();validate(base,leaf,5)
        for mutate in [lambda b,l:l['request']['referenceSha256'].__setitem__(0,'other-product'),
                       lambda b,l:l['request']['apparelSuite']['consistency']['modelReference'].__setitem__('sha256','other-person'),
                       lambda b,l:l['results'][0]['shot']['officialTemplate'].__setitem__('id','5'),
                       lambda b,l:l['results'][0]['shot']['officialTemplate'].__setitem__('id','3'),
                       lambda b,l:b['results'][1]['review'].__setitem__('blocking',True),
                       lambda b,l:l.__setitem__('status','submission_unknown')]:
            b,l=pair();mutate(b,l)
            with self.assertRaises(ValueError):validate(b,l,5)


if __name__=='__main__':unittest.main()
