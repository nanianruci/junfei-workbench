import copy,hashlib,json,unittest
from unittest.mock import patch
import image_engine_gallery as gallery
from generated_colour_variant import REQUIRED

class GalleryTests(unittest.TestCase):
 def setUp(self):
  self.groups={k:{'key':k,'color':k.title(),'ready':True,'references':[{'url':'/source/'+k}],
      'children':[{'sku':'P-'+k+'-S','size':'S','asin':'B00000000'+str(i)}]}for i,k in enumerate(('blue','red'))}
  self.product={'id':'p','sku':'P','masterColor':'Blue','supplierColorReferences':[{'url':'/source/'+k,'sha256':s*64}for k,s in(('blue','a'),('red','b'))],
      'supplierSizeEvidence':{'columns':['Size','Bust'],'rows':[['S','108']],'units':'cm','sourceUrl':'https://supplier/1','sha256':'d'*64}}
  e=self.product['supplierSizeEvidence'];chart={'columns':e['columns'],'rows':[{'size':'S','Bust':'108'}],'units':'cm','source':e['sourceUrl'],'sourceEvidence':e}
  prompt='original complete layout';psha=hashlib.sha256(prompt.encode()).hexdigest()
  template={'id':'1','url':'/template','sha256':'e'*64,'originalSha256':'f'*64,'prompt':prompt,'promptSha256':psha}
  self.task={'id':'master','productId':'p','status':'completed','request':{'mode':'suite','count':7,'references':['/source/blue'],'referenceSha256':['a'*64],
      'apparelSuite':{'sizeChart':chart},'lifestyleVarietyPolicy':'distinct-template-presentation-v1'},'plan':{'shots':[{'apparelKind':k}for k in gallery.ORDER]},
      'lifestyleSetReview':{'blocking':False,'issues':[],'pairs':[{'sceneDistinct':True,'modelDistinct':True,'presentationDistinct':True}for _ in range(3)]},'results':[]}
  self.tasks={'master':self.task};self.jobs={};self.raw={};self.hashes={'/template':'e'*64}
  def add_result(task,slot,colour):
   image='/image/'+colour+str(slot);native='/raw/'+colour+str(slot);job=colour+str(slot)
   self.raw[image]=(colour+str(slot)).encode();self.hashes[native]=hashlib.sha256(native.encode()).hexdigest()
   result={'index':slot,'image':image,'raw':native,'rawSha256':self.hashes[native],'providerJobId':job,'aspectValid':True,
       'shot':{'apparelKind':gallery.ORDER[slot]},'review':{'blocking':False,'identityPreserved':True,'issues':[],**dict.fromkeys(REQUIRED,True)}}
   self.jobs[job]={'id':job,'status':'completed','images':[native]}
   if slot in(1,2,3,4,5):
    result['shot']['officialTemplate']=copy.deepcopy(template);result['review']['templateFollowed']=True
    result['templateExecution']={'policy':'official-artwork-v1','artworkReferenceSubmitted':True,'completeOriginalPromptSubmitted':True,
        'templateId':'1','imageSha256':'e'*64,'promptSha256':psha}
   if slot==6:result.update(productionMethod='verified-size-data-typesetting',sharedAcrossAllVariants=True,
       sizeDataSha256=hashlib.sha256(json.dumps(chart,sort_keys=True,ensure_ascii=False).encode()).hexdigest())
   task['results'].append(result);return result
  for slot in range(7):add_result(self.task,slot,'blue')
  handles=[]
  for slot in range(6):
   task={'id':'red-'+str(slot),'productId':'p','status':'completed','request':{},'results':[]};result=add_result(task,slot,'red');result['index']=0
   result['review']['whiteBackgroundCorrect']=True
   task['request']['generatedColourVariant']={'sourceTaskId':'master','sourceResultIndex':slot,
      'sourceSha256':hashlib.sha256(self.raw[self.task['results'][slot]['image']]).hexdigest(),'targetColour':'Red','targetReferenceSha256':'b'*64}
   self.tasks[task['id']]=task;handles.append({'taskId':task['id'],'resultIndex':0})
  self.data={'masterTaskId':'master','masterColorKey':'blue','variants':[{'colorKey':'red','slots':handles}]}
  self.patches=[patch.object(gallery.variant_colours,'catalog',return_value=self.groups),patch.object(gallery.engine,'get',side_effect=lambda i:self.tasks[i]),
   patch.object(gallery.engine,'asset',side_effect=lambda u:(None,self.hashes[u])),patch.object(gallery.image_provider,'jobs',side_effect=lambda:{'jobs':list(self.jobs.values())}),
   patch.object(gallery.image_provider,'local_image',side_effect=lambda u:self.raw[u]),patch.object(gallery.generated_gallery,'inspect',side_effect=lambda raw:{'sha256':hashlib.sha256(raw).hexdigest(),'mime':'image/png'}),
   patch.object(gallery.generated_gallery,'prepare_delivery',side_effect=lambda raw:(raw,{'sha256':hashlib.sha256(raw).hexdigest(),'mime':'image/png'})),
   patch.object(gallery.image_composition,'require'),patch('official_image_templates.get',return_value={'asset':{'sha256':'f'*64},'modelPrompts':[prompt]})]
  for p in self.patches:p.start();self.addCleanup(p.stop)
 def test_valid_complete_gallery_shares_exact_size_bytes_and_original_children(self):
  record,result=gallery.freeze(self.data,self.product)
  self.assertEqual(result['selected']['blue'][6][0],result['selected']['red'][6][0]);self.assertFalse(record['humanReviewed'])
  self.assertFalse(record['publicationAuthorized']);self.assertEqual(record['skuBindings']['red']['children'],self.groups['red']['children'])
  self.product['engineGallerySelection']=record;self.assertEqual(gallery.resolve(self.product)['chartHash'],record['sharedSizeChartSha256'])
 def test_unknown_cross_product_failed_review_or_provider_blocks(self):
  for field,value in(('status','submission_unknown'),('productId','other')):
   old=self.task[field];self.task[field]=value
   with self.assertRaises(ValueError):gallery.freeze(self.data,self.product)
   self.task[field]=old
  self.task['results'][2]['review']['blocking']=True
  with self.assertRaises(ValueError):gallery.freeze(self.data,self.product)
  self.task['results'][2]['review']['blocking']=False;self.jobs['red0']['status']='submission_unknown'
  with self.assertRaises(ValueError):gallery.freeze(self.data,self.product)
 def test_unsupported_template_and_wrong_colour_reference_block(self):
  self.task['results'][1]['templateExecution']['completeOriginalPromptSubmitted']=False
  with self.assertRaises(ValueError):gallery.freeze(self.data,self.product)
  self.task['results'][1]['templateExecution']['completeOriginalPromptSubmitted']=True
  self.tasks['red-0']['request']['generatedColourVariant']['targetReferenceSha256']='9'*64
  with self.assertRaises(ValueError):gallery.freeze(self.data,self.product)
 def test_missing_colour_or_wrong_master_slot_blocks(self):
  data=copy.deepcopy(self.data);data['variants']=[]
  with self.assertRaises(ValueError):gallery.freeze(data,self.product)
  self.tasks['red-1']['request']['generatedColourVariant']['sourceResultIndex']=0
  with self.assertRaises(ValueError):gallery.freeze(self.data,self.product)
 def test_changed_files_facts_skus_and_review_invalidate_committed_selection(self):
  record,_=gallery.freeze(self.data,self.product);self.product['engineGallerySelection']=record
  self.product['features']='changed'
  with self.assertRaises(ValueError):gallery.resolve(self.product)
  self.product.pop('features');self.raw['/image/red0']=b'changed'
  with self.assertRaises(ValueError):gallery.resolve(self.product)
 def test_size_values_and_actual_lifestyle_checks_remain_binding(self):
  self.product['supplierSizeEvidence']['rows'][0][1]='999'
  with self.assertRaises(ValueError):gallery.freeze(self.data,self.product)
  self.product['supplierSizeEvidence']['rows'][0][1]='108';self.task['lifestyleSetReview']['pairs'][0]['modelDistinct']=False
  with self.assertRaises(ValueError):gallery.freeze(self.data,self.product)
if __name__=='__main__':unittest.main()
