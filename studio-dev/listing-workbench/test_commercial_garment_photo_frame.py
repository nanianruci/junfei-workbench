import copy,unittest
import sqlite3
from unittest.mock import patch
from PIL import Image
import commercial_garment_photo_frame as f


class FrameTests(unittest.TestCase):
    def test_explicit_new_colour_frame_requires_real_user_policy_and_preserves_same_source_guard(self):
        import commercial_image_review as commercial,source_main_cutout as cutout
        auth={'version':commercial.POLICY,'enabled':True,'source':'user_message','statement':commercial.STATEMENT,'accountId':1,'productId':'p'}
        data={'sourceMainBackgroundPolicy':cutout.POLICY,'apparelSuite':{'sourceMainFramingPolicy':f.VERSION}}
        recipe={'count':1,'mode':'suite','mainProductionPolicy':'original-source-main-v1','apparelSuite':{'counts':{'white':1}},'sourceDetailPolicy':'source-grounded-details-v1','fidelityPolicy':{'garmentKind':'upper'}}
        class Engine:
            @staticmethod
            def db():
                conn=sqlite3.connect(':memory:');conn.execute('create table tasks(body text)');return conn
        with patch.object(commercial,'authorization',return_value=None):
            with self.assertRaises(ValueError):cutout.freeze_request(data,copy.deepcopy(recipe),'p',Engine())
        with patch.object(commercial,'authorization',return_value=auth):cutout.freeze_request(data,recipe,'p',Engine())
        recipe['commercialImageReviewPolicy']=auth;self.assertTrue(f.fresh_authorized({'productId':'p','request':recipe}))
        recipe['apparelSuite']['counts'].update(seller=0,ins=0,model=0,size=0)
        self.assertTrue(f.fresh_authorized({'productId':'p','request':recipe}))
        recipe['sourceMainFramingPolicyAuthorization']={**auth,'accountId':2};self.assertFalse(f.fresh_authorized({'productId':'p','request':recipe}))
        bad=copy.deepcopy(recipe);bad['fidelityPolicy']['garmentKind']='lower'
        with self.assertRaises(ValueError):cutout.freeze_request(data,bad,'p',Engine())

    def failed(self):
        return {'status':'failed','request':{'mode':'suite','count':7,'sourceMainBackgroundPolicy':'source-foreground-to-white-v1','fidelityPolicy':{'garmentKind':'upper'}},
            'sourceMainInstanceVision':[{'state':'returned'}],
            'sourceMainInstanceSelection':{'state':'rejected','imageGenerationSubmitted':False,'attempts':[
                {'state':'rejected','quality':{'accepted':True},'independentReview':{'accepted':False,'misses':[],'leaks':[{'kind':'hair'},{'kind':'other_garment'}]}}for _ in range(2)]}}

    def test_internal_mask_failure_eligible_but_unknown_missing_clothing_and_other_types_rejected(self):
        task=self.failed();self.assertTrue(f.eligible(task))
        for key,value in [('pending',{'unknown':True}),('results',[{}]),('sourceMainInstanceVision',[{'state':'intent'}])]:
            changed=copy.deepcopy(task);changed[key]=value;self.assertFalse(f.eligible(changed))
        changed=copy.deepcopy(task);changed['sourceMainInstanceSelection']['attempts'][1]['independentReview']['misses']=[{'actualMissing':True}];self.assertFalse(f.eligible(changed))
        changed=copy.deepcopy(task);changed['request']['fidelityPolicy']['garmentKind']='full';self.assertFalse(f.eligible(changed))

    def response(self):return {'garmentBox':[.15,.08,.85,.88],'completeSoldGarmentInBox':True,'originalBackgroundIsWhite':True,'noWatermarkInProposedCrop':True,'sourcePersonPreserved':True,'observations':'Whole actual top above non-product watermark','issues':[]}

    def test_only_native_crop_and_white_padding_no_mask_or_new_clothing_pixels(self):
        source=Image.new('RGB',(1000,1000),'white');source.paste((20,40,60),(200,100,800,880));source.paste((200,0,0),(400,920,900,950))
        image,geometry=f.render(source,self.response());self.assertEqual(image.size,(1600,1600));self.assertEqual(geometry['sourceCrop'],[145,0,855,885])
        self.assertFalse(geometry['sourcePhotoRetouched']);self.assertFalse(geometry['garmentMeasurementMaskUsed']);self.assertFalse(geometry['stretched'])
        self.assertEqual(image.getpixel((0,0)),(255,255,255));self.assertEqual(image.getpixel((800,800)),(20,40,60))

    def test_actual_source_framing_failure_cannot_be_waived(self):
        for key,value in [('completeSoldGarmentInBox',False),('originalBackgroundIsWhite',False),('noWatermarkInProposedCrop',False),('sourcePersonPreserved',False),('issues',['wrong item']),('garmentBox',[.8,.2,.1,.9])]:
            response=self.response();response[key]=value
            with self.assertRaises(ValueError):f.render(Image.new('RGB',(1000,1000)),response)

    def test_exact_returned_nonproduct_styling_note_is_warning_and_raw_response_is_retained(self):
        response=self.response();response['issues']=['White shorts remain visible as styling context; they are not part of the sold top.'];before=copy.deepcopy(response)
        f.render(Image.new('RGB',(1000,1000),'white'),response);self.assertEqual(response,before)
        response['issues'].append('actual garment is missing')
        with self.assertRaises(ValueError):f.render(Image.new('RGB',(1000,1000)),response)


if __name__=='__main__':unittest.main()
