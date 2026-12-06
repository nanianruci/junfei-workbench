import copy,json,tempfile,unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
import image_composition_unworn as u

class UnwornEvidenceTests(unittest.TestCase):
 def test_every_independent_flag_must_explicitly_pass(self):
  good={**dict.fromkeys(u.FLAGS,True),'issues':[],'observations':'Actual source and counted pixels checked.'}
  self.assertTrue(u.verified(good))
  for k in u.FLAGS:
   for bad in (False,None,1,'true'):
    v=copy.deepcopy(good);v[k]=bad;self.assertFalse(u.verified(v))
  for issues in (['background counted'],None,''):
   v=copy.deepcopy(good);v['issues']=issues;self.assertFalse(u.verified(v))

 def test_no_evidence_does_not_waive_original_detector(self):
  with tempfile.TemporaryDirectory()as t,patch.object(u,'DB',Path(t)/'evidence.sqlite3'):
   self.assertIsNone(u.measurement('a'*64,'upper','main'))
   self.assertIsNone(u.measurement('a'*64,'lower','main'))
   self.assertIsNone(u.measurement('a'*64,'upper','supporting'))

 def test_forged_or_failed_proof_cannot_measure_pixels(self):
  with tempfile.TemporaryDirectory()as t,patch.object(u,'DB',Path(t)/'evidence.sqlite3'):
   proof={'version':u.VERSION,'state':'completed','imageSha256':'a'*64,
    'response':{**dict.fromkeys(u.FLAGS,True),'issues':[],'observations':'review'},'digest':'fake'}
   with closing(u.storage())as db,db:db.execute('INSERT INTO measurements VALUES(?,?)',('a'*64,json.dumps(proof)))
   self.assertIsNone(u.measurement('a'*64,'upper','main'))
   proof['state']='failed';proof['digest']=u.digest({k:v for k,v in proof.items()if k!='digest'})
   with closing(u.storage())as db,db:db.execute('UPDATE measurements SET body=?',(json.dumps(proof),))
   self.assertIsNone(u.measurement('a'*64,'upper','main'))

 def test_actual_numeric_coverage_is_not_lowered(self):
  import numpy as np
  from PIL import Image
  import garment_auto
  class Parser:
   manifest={'sha256':'pinned'}
   def predict(self,image):
    a=np.zeros((image.height,image.width),dtype='uint8');a[:20,:20]=7;return a
  with patch.object(garment_auto,'human_parser',return_value=Parser()):
   with self.assertRaisesRegex(ValueError,'原主图占比'):u.candidate(Image.new('RGB',(256,256),'white'))

 def test_connected_white_carrier_is_never_counted_as_product(self):
  import numpy as np
  from PIL import Image
  mask=u.carrier(Image.new('RGB',(256,256),'white'))
  self.assertTrue(np.all(mask))

 def test_revision_rejects_unbound_inputs(self):
  import image_engine_worn_main_revision as revision
  with self.assertRaises(ValueError):revision.freeze({}, {'id':'p'},None,None,{})

 def test_size_layout_context_inherits_only_the_original_hash_bound_source_contract(self):
  import image_engine_size_table_revision as revision,source_detail_contract as details
  contract={'parts':[{'part':'body','surfacePattern':'ribs','edgeFinish':'bound','construction':'pullover','sourceIndices':[0]}],
   'appearance':{'ground':'white','motifs':'none'},'uncertainties':[],'conflicts':[],'policy':details.POLICY,'sourceSha256':['a'*64]}
  contract['digest']=details.digest(contract)
  class Engine:
   def get(self,key):return {'id':'original','productId':'p','sourceDetailContract':contract}if key=='original'else {'request':{'sourceWornMainRevision':{'baseTaskId':'original'}}}
  task={'productId':'p','request':{'referenceSha256':['a'*64],'brief':'Use editorial-split-v1 and the current passed product preview.',
   'apparelSuite':{'sizeChart':{'style':'measurement-table-v1'}},'sizeTableLayoutRevision':{'sourceTaskId':'parent'}}}
  revision.align_context(task,Engine());self.assertEqual(task['sourceDetailContract'],contract);self.assertIsNot(task['sourceDetailContract'],contract)
  self.assertIn('measurement-table-v1',task['request']['brief']);self.assertIn('editorial-split-v1',task['sizeLayoutPriorBrief'])
  broken=copy.deepcopy(task);broken['request']['referenceSha256']=['b'*64]
  with self.assertRaises(ValueError):revision.align_context(broken,Engine())

 def test_pale_sleeve_box_uses_existing_clothing_evidence_without_reducing_threshold(self):
  import image_composition as composition,io
  from PIL import Image,ImageDraw
  image=Image.new('RGB',(256,256),'white');ImageDraw.Draw(image).rectangle((80,20,180,230),fill='grey');out=io.BytesIO();image.save(out,'PNG')
  frame={'detected':True,'contentBox':[.1771,.1302,.8229,1.0],'allContentBox':[.10,0,.90,1],
   'carrierBackground':{'fraction':.3},'largestRegionFraction':.28,'blankFraction':.57}
  garment={'coverage':.3112,'box':[.1679,.0625,.8359,.8633],'kind':'upper'}
  with patch.object(composition,'_neutral_frame',return_value=frame),patch.object(composition,'_garment',return_value=garment):
   report=composition.inspect(out.getvalue(),role='main',garment_kind='upper');self.assertTrue(report['pass']);self.assertGreaterEqual(report['contentEnvelope']['width'],.65)
  composition._CACHE.clear()
  with patch.object(composition,'_neutral_frame',return_value=frame),patch.object(composition,'_garment',return_value={**garment,'coverage':.1}):
   report=composition.inspect(out.getvalue(),role='main',garment_kind='upper');self.assertFalse(report['pass']);self.assertFalse(report.get('frameEnvelopeRefinement'))
  composition._CACHE.clear()

if __name__=='__main__':unittest.main()
