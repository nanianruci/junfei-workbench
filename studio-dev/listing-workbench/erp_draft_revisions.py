"""Verified revisions of an existing draft; original collection receipts stay immutable."""
import copy,hashlib,json,re,time
from decimal import Decimal
from pathlib import Path
import app_paths

VERSION='verified-existing-native-draft-revision-v1'

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def write(path,value):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 temp=path.with_suffix(path.suffix+'.tmp');temp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8');temp.replace(path)
def folder(job):
 if not re.fullmatch('[a-f0-9]{32}',str(job.get('id',''))):raise ValueError('原采集任务编号无效')
 return app_paths.DATA/'erp-collection'/job['id']
def text(value):return re.sub(r'<br\s*/?\s*>','\n',str(value or ''),flags=re.I).replace('\r\n','\n')
def contains(actual,expected):
 if isinstance(expected,dict):return isinstance(actual,dict)and all(k in actual and contains(actual[k],v)for k,v in expected.items())
 if isinstance(expected,list):return isinstance(actual,list)and len(actual)==len(expected)and all(contains(a,b)for a,b in zip(actual,expected))
 return actual==expected

def verify_actual(source,prepared,proof,actual):
 """Validate the captured native draft response, never client approval flags."""
 import jsonschema
 d=actual.get('data')or{};dest=prepared['destination'];g=source['goods'];rows=source['goodsItems']
 if(actual.get('code')!=0 or str(d.get('id'))!=str(dest['draftId'])or str(d.get('uid'))!=str(dest['erpUserId'])
  or str(d.get('market_id'))!=str(dest['marketId'])or d.get('country_code')!='US'or d.get('market',{}).get('alias')!=source['store']
  or d.get('sku')!=g['parentSku']or any(d.get(k)!=g[k]for k in('title','brand','manufacturer'))):raise ValueError('实际原草稿身份或文案不符')
 extra=d.get('extra')or{}
 if(text(extra.get('product_description'))!=text(g['description'])or extra.get('bullet_point')!=g['bullets']or extra.get('keywords')!=g['terms']):raise ValueError('原草稿实际文案不符')
 items=d.get('items')or[];by={r['sku']:r for r in items};urls=prepared['urls'];attrs=proof['productAttributes'];fields=dest['variationFields']
 if len(by)!=len(items)or set(by)!={r['sku']for r in rows}:raise ValueError('原草稿实际SKU集合不符')
 all_urls=set();secondaries=set();checks=[]
 for v in rows:
  r=by[v['sku']];images=[urls[source['assets'][i]['sha256']]for i in v['imageIndices']];a=r.get('extra',{}).get('attributes')or{}
  if(str(r.get('pid'))!=str(d['id'])or r.get('variation',{}).get(fields['color'])!=v['color']or r.get('variation',{}).get(fields['size'])!=dest['sizeValues'][v['size']]
   or Decimal(str(r.get('price')))!=Decimal(str(v['price']))or str(r.get('quantity'))!=str(v['quantity'])
   or r.get('main_image')!=images[0]or r.get('extra',{}).get('images')!=images or len(images)!=7
   or not contains(a,attrs)or a.get('main_product_image_locator')!=[{'media_location':images[0],'marketplace_id':dest['marketplaceId']}]
   or a.get('fulfillment_availability',[{}])[0].get('quantity')!=int(v['quantity'])):raise ValueError('原草稿实际规格、属性或七图不符 '+v['sku'])
  all_urls.update(images);secondaries.add(tuple(images[1:]));checks.append({'sku':v['sku'],'itemId':r['id'],'images':images})
 if len(secondaries)!=1 or len(all_urls)!=len(source['assets']):raise ValueError('实际共用附图或唯一文件集合不符')
 remote={r['sha256']:r for r in proof.get('remoteImageChecks',[])}
 if set(remote)!={a['sha256']for a in source['assets']}:raise ValueError('实际远程文件回执不齐')
 for a in source['assets']:
  r=remote[a['sha256']]
  if sha(a['path'])!=a['sha256']or r.get('url')!=urls[a['sha256']]or r.get('remote',{}).get('sha256')!=a['sha256']:raise ValueError('原成品文件或远程内容哈希不符')
 schema=proof['schemaObservation'];content=schema['schema_content'];content=json.loads(content)if isinstance(content,str)else content
 if schema['hash']!=dest['schemaHash']or schema['country_code']!='US':raise ValueError('当前实际类目schema不符')
 validator=jsonschema.Draft202012Validator(content)
 for a in [extra.get('attributes'),*[r.get('extra',{}).get('attributes')for r in items]]:validator.validate(a)
 if proof.get('response',{}).get('code')!=0 or proof.get('submitted',{}).get('with_publish')is not False or proof['submitted'].get('publish')is not False:raise ValueError('仅接收实际成功保存且未发布的原草稿修订')
 return checks

def register(user,workspace,job_id,source_file,input_file,proof_file,response_file):
 import erp_collection as collection,image_engine_gallery as gallery,erp_collection_inputs as inputs
 job=collection.owned(user,job_id);root=folder(job);original=read(root/'collection.json');original_receipt=read(root/'receipt.json')
 if job.get('status')!='verified'or job.get('engine')!='native-v2':raise ValueError('原采集任务尚未核验')
 collection.verified_result(copy.deepcopy(job),original_receipt,original)
 source,prepared,proof,actual=map(read,(source_file,input_file,proof_file,response_file));p=collection.product_for(workspace,job['productId'])
 if(any(source.get(k)!=original.get(k)for k in('accountId','productId','store','marketplace'))or source['accountId']!=user
  or source['goods']['parentSku']!=original['goods']['parentSku']or str(prepared['destination']['draftId'])!=str(job['draftId'])
  or proof.get('nativeGalleryContentSha256')!=p.get('engineGallerySelection',{}).get('contentSha256')):raise ValueError('修订不属于原账号、同款或原草稿')
 selection=p['engineGallerySelection']
 if selection['truthSha256']!=gallery.digest(gallery.product_truth(p)):raise ValueError('当前图库事实或SKU已变化')
 fingerprint={k:v for k,v in source.items()if k not in('sha256','destination')}
 fingerprint['assets']=[{k:v for k,v in a.items()if k!='path'}for a in source['assets']]
 if hashlib.sha256(json.dumps(fingerprint,ensure_ascii=False,sort_keys=True).encode()).hexdigest()!=source['sha256']:raise ValueError('原生快照内容哈希不符')
 current_copy=workspace.get('copy',{}).get(p['id']+'-US',{})
 for key in collection.FIELDS:
  value=current_copy.get(key,'')
  if key=='bullets'and isinstance(value,str):value=[x.strip()for x in value.splitlines()if x.strip()]
  if source['goods'].get(key)!=value:raise ValueError('原生修订与当前文案不同')
 destination=next(d for d in collection.destinations(user)if d['id']==job['destinationId'])
 commerce=inputs.commerce(user,p,destination,collection.eligible_variant_rows(p))
 expected={child['sku']:binding['imageSha256']for binding in selection['skuBindings'].values()for child in binding['children']}
 if set(expected)!={r['sku']for r in source['goodsItems']}:raise ValueError('正式图库与修订规格不符')
 for r in source['goodsItems']:
  if[source['assets'][i]['sha256']for i in r['imageIndices']]!=expected[r['sku']]:raise ValueError('修订七图未绑定正式图库')
  if r['price']!=commerce['variantPrices'][r['sku']]or int(r['quantity'])!=commerce['variantQuantities'][r['sku']]:raise ValueError('当前售价或实际规格库存改变')
 checks=verify_actual(source,prepared,proof,actual)
 original_skus={v['sku']for v in original['goodsItems']}
 if not original_skus.issubset(expected):raise ValueError('修订不能丢弃原SKU')
 old_ids={r['sku']:r['itemId']for r in original_receipt['variantChecks']}
 if any(str(next(x['itemId']for x in checks if x['sku']==sku))!=str(id)for sku,id in old_ids.items()):raise ValueError('原五个SKU ID改变')
 rid=hashlib.sha256((source['sha256']+':'+sha(response_file)).encode()).hexdigest();target=root/'draft-revisions'/rid
 files={'source':source,'prepared':prepared,'proof':proof,'actual':actual}
 hashes={}
 for name,value in files.items():
  path=target/(name+'.json')
  if path.exists()and read(path)!=value:raise ValueError('已有修订内容发生变化')
  if not path.exists():write(path,value)
  hashes[name]=sha(path)
 record={'version':VERSION,'id':rid,'jobId':job_id,'accountId':user,'productId':job['productId'],'originalSourceSha256':sha(root/'collection.json'),'originalReceiptSha256':sha(root/'receipt.json'),'files':hashes,'draftId':str(job['draftId']),'verifiedAt':time.time(),'variantCount':len(checks),'imageCount':len(source['assets']),'published':False}
 write(root/'draft-revisions/current.json',record)
 return record

def latest(job,source,receipt):
 root=folder(job);pointer=root/'draft-revisions/current.json'
 if not pointer.is_file():return source,receipt
 record=read(pointer);rid=record.get('id','')
 if(record.get('version')!=VERSION or not re.fullmatch('[a-f0-9]{64}',rid)or record.get('jobId')!=job['id']or record.get('accountId')!=job['accountId']or record.get('productId')!=job['productId']
  or record.get('originalSourceSha256')!=sha(root/'collection.json')or record.get('originalReceiptSha256')!=sha(root/'receipt.json')):raise ValueError('原草稿修订身份或历史回执已变化')
 target=root/'draft-revisions'/rid
 if set(record['files'])!={'source','prepared','proof','actual'}or any(sha(target/(name+'.json'))!=value for name,value in record['files'].items()):raise ValueError('已核验修订文件改变')
 current=read(target/'source.json');prepared=read(target/'prepared.json');proof=read(target/'proof.json')
 # Preserve the source-bound apparel preparation facts that produced the
 # verified draft. These are context, not changes to its collection contents.
 if prepared.get('usPreparation'):
  current['usPreparation']=copy.deepcopy(prepared['usPreparation'])
 envelope={'sourceType':VERSION,'accountId':job['accountId'],'productId':job['productId'],'snapshotSha256':current['sha256'],'draftId':record['draftId'],'draftUrl':job['draftUrl'],'resolvedDestination':prepared['destination'],'uploads':{r['sha256']:{'url':r['url'],'remote':r['remote'],'status':'verified'}for r in proof['remoteImageChecks']},'revisionId':rid,'published':False}
 return current,envelope

def public_fields(job):
 if not re.fullmatch('[a-f0-9]{32}',str(job.get('id',''))):return{}
 root=folder(job)
 if not(root/'draft-revisions/current.json').is_file():return{}
 source,receipt=latest(job,read(root/'collection.json'),read(root/'receipt.json'))
 return {'variantCount':len(source['goodsItems']),'imageCount':len(source['assets']),'phase':'原ERP草稿修订已保存并完整回读','draftRevisionId':receipt['revisionId']}
