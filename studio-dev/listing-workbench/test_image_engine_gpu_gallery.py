import copy,hashlib,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from image_engine_gpu_gallery import verify


class GPUProofTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
  ref=Image.new('RGBA',(20,20),'red');path=Path(self.temp.name)/'reference.png';ref.save(path);sha=hashlib.sha256(path.read_bytes()).hexdigest()
  self.product={'id':'p','supplierColorReferences':[{'url':'/supplier/red','localSourceFile':str(path),'sha256':sha}]}
  image=Image.new('RGBA',(20,20),'blue');self.assets={'/original':(image,'a'*64),'/master':(image,'a'*64),'/normalized':(image,'b'*64),
   '/mask':(Image.new('L',(20,20),255),'d'*64),'/output':(Image.new('RGBA',(20,20),'red'),'c'*64),'/reference':(ref,'f'*64)}
  self.review={'passed':True,'blocking':False,'issues':[],**dict.fromkeys(('selectionComplete','protectedPartsPreserved','identityPreserved','materialPreserved','colourPlausible'),True)}
  self.task={'id':'gpu','productId':'p','status':'completed','request':{'mode':'colour','count':1,'references':['/normalized'],'options':{
   'originalSource':'/original','mask':'/mask','renderedImage':'/output','colourRenderer':'official-glsl','polish':False,
   'target':'#ff0000','shaderReceipt':{},'qualityCheckId':'qc','selectionTaskId':'sel'}},'results':[]}
  self.result={'index':0,'image':'/output','raw':'/output','sha256':'c'*64,'review':self.review};self.task['results']=[self.result]
  self.stats={'outsideChangedPixels':0,'alphaChangedPixels':0}
  selection={'id':'sel','result':{'receipt':{'accepted':True,'verified':True}}};qc={'id':'qc','garmentKind':'upper','inputs':{'reference':'/reference'}}
  self.patches=[patch('image_engine.asset',side_effect=lambda u:self.assets[u]),patch('official_colour_result.validate',return_value=self.stats),
   patch('image_tools.verified_colour',return_value=self.review),patch('image_tools.get',side_effect=lambda id:selection if id=='sel'else qc),
   patch('image_tools.selected_receipt',return_value={}),patch('variant_colours.has_reference',return_value=True)]
  for p in self.patches:p.start();self.addCleanup(p.stop)
 def call(self):return verify(self.task,self.result,{'image':'/master'},self.product,'red',{'red':{}})
 def test_checked_native_gpu_provenance_never_invents_a_provider_generation(self):
  proof=self.call();self.assertFalse(proof['newProviderImageGenerated']);self.assertEqual(proof['selectionTaskId'],'sel');self.assertFalse(proof['humanReviewed'])
 def test_unknown_or_polished_outputs_are_not_native_gpu_delivery(self):
  self.task['status']='submission_unknown'
  with self.assertRaises(ValueError):self.call()
  self.task['status']='completed';self.task['request']['options']['polish']=True
  with self.assertRaises(ValueError):self.call()
 def test_original_master_and_actual_output_bytes_are_binding(self):
  self.assets['/original']=(self.assets['/original'][0],'changed')
  with self.assertRaises(ValueError):self.call()
  self.assets['/original']=self.assets['/master'];self.result['sha256']='changed'
  with self.assertRaises(ValueError):self.call()
 def test_outside_changes_and_failed_quality_still_block(self):
  self.stats['outsideChangedPixels']=1
  with self.assertRaises(ValueError):self.call()
  self.stats['outsideChangedPixels']=0;self.review['materialPreserved']=False
  with self.assertRaises(ValueError):self.call()
 def test_real_target_reference_cannot_be_swapped(self):
  self.assets['/reference']=(Image.new('RGBA',(20,20),'green'),'f'*64)
  with self.assertRaises(ValueError):self.call()
