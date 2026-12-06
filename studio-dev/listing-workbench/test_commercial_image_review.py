import copy,hashlib,io,json,tempfile
from pathlib import Path
import unittest
from contextlib import closing
from unittest.mock import patch
from PIL import Image
import app_paths,commercial_image_review as c,image_composition


class CommercialReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);p=patch.object(app_paths,'DATA',self.root);p.start();self.addCleanup(p.stop)
        self.auth={'version':c.POLICY,'enabled':True,'source':'user_message','statement':c.STATEMENT,'accountId':1,'productId':'p'}
        self.task={'id':'t','productId':'p','request':{'commercialImageReviewPolicy':self.auth,'referenceSha256':[]},'results':[]}
        self.review={'blocking':False,'issues':[],'warnings':['minor edge crop accepted'],'identityPreserved':True,
            'commerciallyUsable':True,'subjectClear':True,'noMaterialProductError':True,'readableCorrectInformation':True}
        self.raw=self.png(Image.new('RGB',(1600,1600),'white'))
        self.row={'index':0,'image':'image','shot':{'apparelKind':'white'},'review':copy.deepcopy(self.review)}

    def png(self,image):
        output=io.BytesIO();image.save(output,'PNG');return output.getvalue()

    def test_no_authorization_means_no_relaxation(self):
        self.assertIsNone(c.policy({'productId':'p','request':{}}))
        self.assertIsNone(c.policy({**self.task,'productId':'other'}))
        self.assertIsNone(c.composition(self.raw,'p','main'))

    def test_exact_review_and_image_bound_registry_used_at_export_boundary(self):
        with patch('image_provider.local_image',return_value=self.raw):c.attach(self.task,self.row)
        report=image_composition.require(self.raw,slot=0,product={'id':'p'})
        self.assertTrue(report['pass']);self.assertFalse(report['numericPixelThresholdsApplied'])
        self.assertEqual(report['sha256'],hashlib.sha256(self.raw).hexdigest())
        self.assertIsNone(c.composition(self.raw,'other','main'))
        self.assertIsNone(c.composition(self.raw+b'changed','p','main'))

    def test_real_critical_failure_and_missing_explicit_findings_do_not_register(self):
        for key in ['commerciallyUsable','noMaterialProductError','readableCorrectInformation','identityPreserved']:
            row=copy.deepcopy(self.row);row['review'][key]=False
            with patch('image_provider.local_image',return_value=self.raw):c.attach(self.task,row)
            self.assertTrue(row['review']['blocking']);self.assertIsNone(c.composition(self.raw,'p','main'))

    def test_whole_original_retained_without_crop_or_stretch(self):
        source=Image.new('RGB',(600,800),'red');output,geometry=c.photo(source)
        self.assertFalse(geometry['sourcePhotoCropped']);self.assertFalse(geometry['sourcePhotoRetouched'])
        self.assertEqual(geometry['offset'],[100,0]);self.assertEqual(output.size,(1600,1600))
        self.assertEqual(output.getpixel((0,0)),(255,255,255));self.assertEqual(output.getpixel((800,800)),(255,0,0))

    def test_native_delivery_encoding_keeps_original_review_history(self):
        import generated_gallery
        with patch('image_provider.local_image',return_value=self.raw):c.attach(self.task,self.row)
        wire,delivery=generated_gallery.prepare_delivery(self.raw,profile='jpeg85-no-resize-v1')
        c.bind_delivery(self.task,self.row,self.raw,wire,delivery)
        self.assertTrue(c.composition(wire,'p','main')['pass'])
        self.assertTrue(c.composition(self.raw,'p','main')['pass'])
        with closing(c.storage())as db:self.assertEqual(db.execute('select count(*)from review_history').fetchone()[0],2)

    def test_source_photo_proof_verifies_actual_pixels_not_fake_provider(self):
        source=Image.new('RGB',(800,800),'white');output,geometry=c.photo(source);sha='a'*64;outsha='b'*64
        row={**self.row,'productionMethod':c.METHOD,'providerJobId':None,'sourceMainTaskId':'t','rawSha256':sha,
            'sourcePhotoProof':{'sourceUrl':'source','sourceSha256':sha,'imageSha256':outsha,'geometry':geometry,'authorization':self.auth}}
        self.task['request']['referenceSha256']=[sha]
        class Engine:
            def get(inner,tid):return self.task
            def asset(inner,url):return (source,sha)if url=='source'else(output,outsha)
        c.verify_photo(row,Engine())
        row['providerJobId']='fake-provider'
        with self.assertRaises(ValueError):c.verify_photo(row,Engine())

    def test_incomplete_review_cannot_trigger_generation_or_register(self):
        row=copy.deepcopy(self.row);row['review'].pop('subjectClear')
        with patch('image_provider.local_image',return_value=self.raw):
            with self.assertRaises(ValueError):c.attach(self.task,row)
        self.assertIsNone(c.composition(self.raw,'p','main'))

    def test_serial_repairs_keep_failed_images_and_cumulative_ordinals(self):
        row=copy.deepcopy(self.row);row.update(providerJobId='original',raw='raw',rawSha256=hashlib.sha256(self.raw).hexdigest())
        row['review'].update(blocking=True,issues=['wrong actual colour'])
        task=copy.deepcopy(self.task);task['results']=[row];calls=[]
        parent=self
        class Engine:
            def save(self,value):pass
            def asset(self,url):return Image.open(io.BytesIO(parent.raw)),hashlib.sha256(parent.raw).hexdigest()
            def paid_image(self,task,prompt,refs,scope,result_index):
                calls.append(scope);return {'index':result_index,'providerJobId':'new'+str(len(calls)),'raw':'raw','rawSha256':hashlib.sha256(parent.raw).hexdigest(),'image':'image'}
            def review(self,task,result,source):
                result['review']=copy.deepcopy(parent.review)
                if len(calls)==1:result['review'].update(blocking=True,issues=['still wrong'])
        with patch('image_provider.poll',return_value={'status':'completed'}),patch('image_correction_prompt.compile_correction',return_value=('source-bound correction',{})):
            final=c.correct_until_usable(task,row,'original prompt',['same source'],'source',Engine())
        self.assertEqual(final['automaticAttempt'],3);self.assertEqual(calls,['user-quality-correction-2','user-quality-correction-3'])
        self.assertEqual(len(task['attempts']),2);self.assertEqual(task['attempts'][0]['providerJobId'],'original')

    def test_unknown_provider_is_only_reconciled_never_repaired(self):
        row={**self.row,'providerJobId':'unknown','raw':'raw','rawSha256':'a'*64,'review':{**self.review,'blocking':True}}
        class Engine:
            def paid_image(self,*a,**kw):raise AssertionError('must never submit')
        with patch('image_provider.poll',return_value={'status':'submission_unknown'}):
            with self.assertRaises(ValueError):c.correct_until_usable(self.task,row,'prompt',['same source'],'source',Engine())


if __name__=='__main__':unittest.main()
