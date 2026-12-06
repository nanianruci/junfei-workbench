import copy,io,json,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from test_image_engine_gallery import GalleryTests
import image_engine_gallery as gallery
import erp_collection as erp

class SharedSecondaryTests(GalleryTests):
 def setUp(self):
  super().setUp()
  self.shared=copy.deepcopy(self.data)
  self.shared['variantImagePolicy']=gallery.SHARED_SECONDARY
  self.shared['variants'][0]['slots']=self.shared['variants'][0]['slots'][:1]

 def test_shared_assets_have_exact_original_bytes_and_true_main_colour(self):
  record,resolved=gallery.freeze(self.shared,self.product)
  blue,red=(resolved['selected'][k]for k in ('blue','red'))
  self.assertNotEqual(blue[0][0],red[0][0])
  for i in range(1,7):self.assertIs(blue[i],red[i])
  self.assertEqual(len({info['sha256']for rows in resolved['selected'].values()for _,info in rows}),8)
  self.assertEqual(len(record['proofs']),8)
  self.assertEqual(record['sharedSecondarySlots'],list(range(1,7)))
  self.assertFalse(record['automaticRecolour']);self.assertFalse(record['humanReviewed']);self.assertFalse(record['publicationAuthorized'])
  # A previously failed coloured auxiliary is not selected or relabelled.
  self.tasks['red-3']['status']='needs_revision'
  record2,_=gallery.freeze(self.shared,self.product);self.assertEqual(record,record2)
  self.assertEqual(self.tasks['red-3']['status'],'needs_revision')

 def test_default_recorded_order_reuses_original_receipts_in_delivery_order(self):
  results=self.task['results']
  self.task['results']=[copy.deepcopy(results[index]) for index in (0,3,4,5,1,2,6)]
  for index,result in enumerate(self.task['results']):result['index']=index
  self.task['plan']['shots']=[result['shot'] for result in self.task['results']]
  original=copy.deepcopy(self.task)
  record,resolved=gallery.freeze(self.shared,self.product)
  self.assertEqual([row['resultIndex'] for row in record['proofs'][:7]], [0,4,5,1,2,3,6])
  self.assertEqual([image for image,_ in resolved['selected']['blue']],
                   [('blue'+str(index)).encode() for index in range(7)])
  self.assertEqual(self.task,original)
  self.product['engineGallerySelection']=record
  self.assertEqual(gallery.resolve(self.product)['chartHash'],record['sharedSizeChartSha256'])
  self.task['results'][4]['review']['blocking']=True
  with self.assertRaises(ValueError):gallery.freeze(self.shared,self.product)

 def native_main(self):
  import source_detail_contract as details
  from test_source_detail_contract import observations
  task=self.tasks['red-0'];task['request']={'mode':'suite','count':1,'references':['/source/red'],'referenceSha256':['b'*64],
      'apparelSuite':{'counts':{'white':1,'ins':0,'seller':0}},'sourceDetailPolicy':details.POLICY}
  task['plan']={'shots':[{'apparelKind':'white'}]}
  task['sourceDetailContract']=details.observe(['/source/red'],['b'*64],lambda *_:observations())
  task['results'][0]['review'].update(dict.fromkeys(details.FLAGS,True));self.hashes['/source/red']='b'*64
  return task

 def test_independent_real_colour_white_main_needs_no_recolour_job(self):
  task=self.native_main();record,resolved=gallery.freeze(self.shared,self.product)
  main=resolved['selected']['red'][0][1]
  self.assertEqual(main['nativeMainProvenance']['version'],'native-colour-source-white-v1')
  self.assertNotIn('generatedColourVariant',task['request']);self.assertEqual(len(record['proofs']),8)

 def test_independent_main_changed_source_structure_failure_or_wrong_colour_blocks(self):
  task=self.native_main()
  changes=[(task['request'],'referenceSha256',['a'*64]),(task['results'][0]['review'],'sourceColourMatched',False),
      (task['results'][0]['review'],'sourceStructureMatched',False),(task['results'][0]['shot'],'apparelKind','ins'),
      (task,'status','submission_unknown')]
  for holder,key,value in changes:
   old=holder[key];holder[key]=value
   with self.assertRaises(ValueError):gallery.freeze(self.shared,self.product)
   holder[key]=old
  self.hashes['/source/red']='9'*64
  with self.assertRaises(ValueError):gallery.freeze(self.shared,self.product)

 def test_failed_main_or_master_still_blocks_without_exceptions(self):
  self.tasks['red-0']['results'][0]['review']['colourPlausible']=False
  # Every real required flag remains binding (use the actual existing required set).
  from generated_colour_variant import REQUIRED
  self.tasks['red-0']['results'][0]['review'][REQUIRED[0]]=False
  with self.assertRaises(ValueError):gallery.freeze(self.shared,self.product)
  self.tasks['red-0']['results'][0]['review'][REQUIRED[0]]=True
  self.task['results'][4]['review']['blocking']=True
  with self.assertRaises(ValueError):gallery.freeze(self.shared,self.product)

 def test_no_unknown_policy_extra_slots_or_release(self):
  for change in ({'variantImagePolicy':'anything'},{'qualityAcceptance':{}},{'variants':[]}):
   bad=copy.deepcopy(self.shared);bad.update(change)
   with self.assertRaises(ValueError):gallery.freeze(bad,self.product)
  bad=copy.deepcopy(self.shared);bad['variants'][0]['slots'].append({'taskId':'red-1','resultIndex':0})
  with self.assertRaises(ValueError):gallery.freeze(bad,self.product)

 def test_shared_source_mutation_invalidates_signature(self):
  record,_=gallery.freeze(self.shared,self.product);self.product['engineGallerySelection']=record
  gallery.resolve(self.product)
  self.raw['/image/blue2']=b'changed source'
  with self.assertRaises(ValueError):gallery.resolve(self.product)

 def test_export_deduplicates_files_but_keeps_seven_per_original_sku(self):
  record,_=gallery.freeze(self.shared,self.product);self.product['engineGallerySelection']=record
  children=[('P-blue-S','blue','Blue','S','source','ready','B000000000'),('P-red-S','red','Red','S','source','ready','B000000001')]
  with patch('delivery_export.export_variant_scope',return_value=(self.product,[])),patch('delivery_export.variant_rows',return_value=children):
   raw=gallery.build_export(self.product,{'title':'A factual title'})
  if isinstance(raw,tuple):raw=raw[0]
  with zipfile.ZipFile(io.BytesIO(raw))as z:
   images=[n for n in z.namelist()if n.endswith(('.png','.jpg'))]
   self.assertEqual(len(images),8);self.assertEqual(len(images),len(set(images)))
   import csv
   name=next(n for n in z.namelist()if n.endswith('variants.csv'))
   rows=list(csv.DictReader(io.StringIO(z.read(name).decode('utf-8-sig'))))
   lists=[x['generated_images'].split('|')for x in rows]
   self.assertEqual([len(x)for x in lists],[7,7]);self.assertEqual(lists[0][1:],lists[1][1:]);self.assertNotEqual(lists[0][0],lists[1][0])

 def test_erp_explicit_child_indices_share_unique_remote_assets(self):
  # Real encoded files exercise transport deduplication while native resolve is isolated.
  record,resolved=gallery.freeze(self.shared,self.product);self.product['engineGallerySelection']=record
  selected={}
  encoded={}
  for colour,rows in resolved['selected'].items():
   selected[colour]=[]
   for i,(raw,info)in enumerate(rows):
    sha=info['sha256']
    if sha not in encoded:
     output=io.BytesIO();Image.new('RGB',(1600,1600),(len(encoded)*20,10,30)).save(output,format='PNG');encoded[sha]=output.getvalue()
    selected[colour].append((encoded[sha],info))
  resolved={**resolved,'selected':selected,'chartHash':None}
  listing={'title':'A factual product title','bullets':'one\ntwo\nthree\nfour\nfive','description':'Real product description','terms':'cardigan'}
  destination={'store':'US','marketplace':'US','handlingDays':3,'quantity':10,'variantPrices':{'P-blue-S':'20','P-red-S':'20'},'variantQuantities':{'P-blue-S':10,'P-red-S':4},'pricingBasis':{}}
  children=[('P-blue-S','blue','Blue','S','source','ready','B000000000'),('P-red-S','red','Red','S','source','ready','B000000001')]
  with tempfile.TemporaryDirectory()as tmp,patch.object(gallery,'resolve',return_value=resolved),patch.object(erp.image_composition,'require',return_value={'pass':True}),patch.object(erp.delivery_export,'variant_rows',return_value=children),patch.object(erp.delivery_export,'export_variant_scope',return_value=(self.product,[])),patch.object(erp.inputs,'commerce',return_value=destination),patch.object(erp.inputs,'category_hints',return_value={}),patch.object(erp.inputs,'transport',return_value={}),patch.object(erp.inputs,'source_url',return_value='http://localhost/product'):
   snapshot=erp.finished_snapshot(1,self.product,listing,destination,Path(tmp))
  self.assertEqual(len(snapshot['assets']),8)
  indices=[c['imageIndices']for c in snapshot['goodsItems']]
  self.assertEqual([len(x)for x in indices],[7,7]);self.assertEqual(indices[0][1:],indices[1][1:]);self.assertNotEqual(indices[0][0],indices[1][0])
  self.assertEqual([row['quantity']for row in snapshot['goodsItems']],['10','4'])

if __name__=='__main__':unittest.main()
