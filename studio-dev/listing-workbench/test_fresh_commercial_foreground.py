import copy,unittest
import json,sqlite3,tempfile
from pathlib import Path
from unittest.mock import patch
from contextlib import closing
from commercial_foreground_photo import fresh_authorized,VERSION
from commercial_image_review import POLICY,STATEMENT

def fixture():
    p={'version':POLICY,'enabled':True,'source':'user_message','statement':STATEMENT,'accountId':1,'productId':'p'}
    return {'productId':'p','request':{'commercialImageReviewPolicy':p,'sourceMainFramingPolicyAuthorization':copy.deepcopy(p),'sourceMainFramingPolicy':VERSION,'mode':'suite','count':1,'fidelityPolicy':{'garmentKind':'upper'},'sourceMainBackgroundPolicy':'source-foreground-to-white-v1','mainProductionPolicy':'original-source-main-v1','apparelSuite':{'counts':{'white':1,'seller':0,'ins':0,'model':0,'size':0}},'references':['/uploads/real.jpg'],'referenceSha256':['a'*64],'sourceVariant':{'productId':'p','referenceType':'supplier_product_image','children':['original-S'],'sourceUpload':'/uploads/real.jpg','sourceSha256':'a'*64,'receiptId':'b'*64}}}

class FreshForegroundTests(unittest.TestCase):
    def test_explicit_actual_source_and_commercial_authorization(self):
        t=fixture();before=copy.deepcopy(t);self.assertTrue(fresh_authorized(t));self.assertEqual(t,before)
    def test_missing_or_wrong_source_sku_market_policy_and_nonmain_are_rejected(self):
        for kind in ['policy','source','sha','children','AI','product','slots','refs','receipt']:
            t=fixture();r=t['request'];v=r['sourceVariant']
            if kind=='policy':r.pop('sourceMainFramingPolicyAuthorization')
            if kind=='source':v['sourceUpload']='/uploads/other.jpg'
            if kind=='sha':v['sourceSha256']='c'*64
            if kind=='children':v['children']=[]
            if kind=='AI':v['referenceType']='supplier_ai_preview'
            if kind=='product':v['productId']='other'
            if kind=='slots':r['apparelSuite']['counts']['seller']=1
            if kind=='refs':r['references']=[]
            if kind=='receipt':v['receiptId']='z'*64
            self.assertFalse(fresh_authorized(t),kind)
    def test_native_freeze_still_rejects_new_id_for_an_existing_same_photo(self):
        import source_main_cutout as cutout
        task=fixture();recipe=task['request'];recipe['sourceDetailPolicy']='source-grounded-details-v1';auth=recipe['commercialImageReviewPolicy']
        data={'requestId':'new-id','sourceMainBackgroundPolicy':cutout.POLICY,'apparelSuite':{'sourceMainFramingPolicy':VERSION}}
        with tempfile.TemporaryDirectory()as directory:
            path=Path(directory)/'tasks.sqlite3'
            class Engine:db=staticmethod(lambda:sqlite3.connect(path))
            with closing(sqlite3.connect(path))as db:db.execute('create table tasks(body text)');db.commit()
            with patch('commercial_image_review.authorization',return_value=auth):
                cutout.freeze_request(data,copy.deepcopy(recipe),'p',Engine())
                with closing(sqlite3.connect(path))as db:db.execute('insert into tasks values(?)',(json.dumps({'requestId':'original-id','productId':'p','request':recipe,'status':'failed'}),));db.commit()
                with self.assertRaisesRegex(ValueError,'同原图已有'):
                    cutout.freeze_request(data,copy.deepcopy(recipe),'p',Engine())

if __name__=='__main__':unittest.main()
