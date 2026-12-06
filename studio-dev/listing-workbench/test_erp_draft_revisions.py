import copy,hashlib,tempfile,unittest
from pathlib import Path
from erp_draft_revisions import verify_actual

class ActualDraftRevision(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  assets=[];urls={};remote=[]
  for i in range(8):
   path=Path(self.tmp.name)/str(i);path.write_bytes(('original-image-'+str(i)).encode());sha=hashlib.sha256(path.read_bytes()).hexdigest();assets.append({'path':str(path),'sha256':sha});urls[sha]='https://example.com/'+sha;remote.append({'sha256':sha,'url':urls[sha],'remote':{'sha256':sha}})
  goods={'parentSku':'P','title':'Top set','brand':'Brand','manufacturer':'Maker','description':'Description','bullets':['a','b','c','d','e'],'terms':'terms'}
  rows=[{'sku':'P-R-S','color':'Red','size':'S','price':'33.33','quantity':'88','imageIndices':list(range(7))},{'sku':'P-B-S','color':'Blue','size':'S','price':'33.33','quantity':'82','imageIndices':[7,1,2,3,4,5,6]}]
  self.source={'goods':goods,'goodsItems':rows,'assets':assets,'store':'Store'}
  self.prepared={'urls':urls,'destination':{'draftId':'100','erpUserId':1,'marketId':'2','marketplaceId':'US','schemaHash':'schema','sizeValues':{'S':'S'},'variationFields':{'color':'color.0.value','size':'size.0.value'}}}
  self.proof={'productAttributes':{'fixture':True},'schemaObservation':{'hash':'schema','country_code':'US','schema_content':{'type':'object','required':['fixture'],'properties':{'fixture':{'const':True}}}},'remoteImageChecks':remote,'response':{'code':0},'submitted':{'with_publish':False,'publish':False}}
  items=[]
  for i,v in enumerate(rows):
   images=[urls[assets[j]['sha256']]for j in v['imageIndices']]
   items.append({'id':i+101,'sku':v['sku'],'pid':100,'variation':{'color.0.value':v['color'],'size.0.value':'S'},'price':'33.33','quantity':int(v['quantity']),'main_image':images[0],'extra':{'images':images,'attributes':{'fixture':True,'main_product_image_locator':[{'media_location':images[0],'marketplace_id':'US'}],'fulfillment_availability':[{'quantity':int(v['quantity'])}]}}})
  self.actual={'code':0,'data':{'id':100,'uid':1,'market_id':2,'country_code':'US','market':{'alias':'Store'},'sku':'P','title':'Top set','brand':'Brand','manufacturer':'Maker','items':items,'extra':{'product_description':'Description','bullet_point':goods['bullets'],'keywords':'terms','attributes':{'fixture':True}}}}
 def check(self):return verify_actual(self.source,self.prepared,self.proof,self.actual)
 def test_actual_sku_prices_stock_and_shared_images_pass(self):self.assertEqual(len(self.check()),2)
 def test_wrong_stock_cannot_be_adopted(self):
  self.actual['data']['items'][1]['quantity']=88
  with self.assertRaises(ValueError):self.check()
 def test_changed_child_gallery_cannot_be_adopted(self):
  self.actual['data']['items'][1]['extra']['images'][0]=self.actual['data']['items'][0]['main_image']
  with self.assertRaises(ValueError):self.check()
 def test_wrong_store_cannot_be_adopted(self):
  self.actual['data']['market_id']=3
  with self.assertRaises(ValueError):self.check()
 def test_publish_request_cannot_be_adopted_as_draft(self):
  self.proof['submitted']['publish']=True
  with self.assertRaises(ValueError):self.check()
 def test_changed_media_hash_cannot_be_adopted(self):
  Path(self.source['assets'][0]['path']).write_bytes(b'changed')
  with self.assertRaises(ValueError):self.check()
