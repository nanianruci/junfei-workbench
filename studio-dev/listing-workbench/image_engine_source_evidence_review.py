"""One independent review of unchanged bytes against newly registered real views."""
import copy,hashlib,json,time,uuid
from contextlib import closing
from image_engine_suite_revision import digest,passed
VERSION='new-real-source-evidence-review-v1'

def freeze(scope,product,engine,gallery,jobs):
 if not isinstance(scope,dict)or set(scope)!={'sourceTaskId','evidenceId'}:raise ValueError('新原图证据复核参数无效')
 base=engine.get(scope['sourceTaskId']);req=base.get('request')or{};rows=base.get('results')or[]
 if(base.get('productId')!=product['id']or base.get('status')!='needs_revision'or base.get('pending')
    or req.get('sourceEvidenceReview')or req.get('count')!=1 or req.get('mode')!='suite'
    or req.get('preserveSourcePixels')or len(rows)!=1 or rows[0].get('index')!=0
    or rows[0].get('shot',{}).get('apparelKind')!='white'
    or rows[0].get('review',{}).get('blocking')is not True or not rows[0]['review'].get('issues')
    or rows[0].get('compositionReview',{}).get('pass')is not True
    or rows[0].get('automaticAttempt')not in(2,3)):
  raise ValueError('只复核有明确失败及新同款证据的原单色主图，不重试未知结果')
 evidence=next((x for x in product.get('supplementarySupplierImageEvidence',[])if x.get('id')==scope['evidenceId']),None)
 if(not evidence or evidence.get('sourceUrl')!=product.get('sourceUrl')or evidence.get('primarySourceSha256')!=req['referenceSha256'][0]
    or evidence.get('purpose')!='additional_same_colour_construction_views'or evidence.get('sameOfferAndColourObserved')is not True
    or not 1<=len(evidence.get('photos',[]))<=2):raise ValueError('未登记有效同款同色原图证据')
 engine.assert_assets(base);gallery.provider_checked(rows[0],jobs)
 import source_detail_contract as details
 details.assert_contract(base.get('sourceDetailContract'),req['referenceSha256'])
 groups=gallery.variant_colours.catalog(product)
 if req['referenceSha256'][0]not in{sha for key in groups for sha in gallery.source_hash(product,key,groups)}:raise ValueError('真实主原图已变化')
 for photo in evidence['photos']:
  if photo.get('sourceUrl')!=product['sourceUrl']or engine.asset(photo['url'])[1]!=photo.get('sha256')or photo['sha256']in req['referenceSha256']:raise ValueError('新增原片字节或来源无效')
 recipe=copy.deepcopy(req)
 for photo in evidence['photos']:recipe['assetSha256'][photo['url']]=photo['sha256']
 image_sha=engine.asset(rows[0]['image'])[1];recipe['assetSha256'][rows[0]['image']]=image_sha
 recipe['sourceEvidenceReview']={'version':VERSION,**copy.deepcopy(scope),'baseDigest':digest(base),'evidence':copy.deepcopy(evidence),'evidenceDigest':digest(evidence),'imageSha256':image_sha,'failedProviderJobId':rows[0]['providerJobId'],'maximumAdditionalReviewRequests':1,'newImageGenerations':0,'newSourceAnalyses':0,'qualityThresholdsChanged':False}
 return recipe,base

def start(data,product):
 import image_engine as engine,image_engine_gallery as gallery,image_provider
 if set(data)!={'productId','additionalSourceEvidenceReview'}or data['productId']!=product['id']:raise ValueError('新证据复核字段无效')
 scope=data['additionalSourceEvidenceReview']
 with engine.LOCK,closing(engine.db())as connection:
  recipe,base=freeze(scope,product,engine,gallery,{j['id']:j for j in image_provider.jobs()['jobs']});frozen=recipe['sourceEvidenceReview']
  rid=hashlib.sha256((VERSION+':'+product['id']+':'+base['results'][0]['providerJobId']).encode()).hexdigest()
  old=connection.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
  if old:
   task=json.loads(old[0]);saved=task['request']['sourceEvidenceReview']
   if saved['baseDigest']!=frozen['baseDigest']or saved['evidenceDigest']!=frozen['evidenceDigest']:raise ValueError('该成图已有唯一新证据复核，不可换证据重刷')
   return task
  engine.require_codex()
  task={k:copy.deepcopy(v)for k,v in base.items()if k not in('id','requestId','signature','request','status','error','created','updated','completed','leaseUntil')}
  task.update(id=uuid.uuid4().hex,requestId=rid,signature=digest(recipe),request=recipe,version=VERSION,status='queued',created=time.time());engine.save(task)
 engine.launch(task['id']);return engine.get(task['id'])

def execute(task,engine):
 scope=task['request']['sourceEvidenceReview'];base=engine.get(scope['sourceTaskId'])
 if digest(base)!=scope['baseDigest']or task.get('sourceEvidenceReviewStarted'):raise ValueError('原回执变化或新证据复核已开始，只能对账')
 row=task['results'][0]
 if engine.asset(row['image'])[1]!=scope['imageSha256']:raise ValueError('原成图字节改变')
 task['sourceEvidenceReviewStarted']=True
 task['evidenceReviewHistory']=[{'sourceTaskId':base['id'],'result':copy.deepcopy(base['results'][0]),'newEvidence':copy.deepcopy(scope['evidence'])}]
 row.pop('review',None);row.pop('compositionReview',None);engine.save(task)
 engine.review(task,row,task['request']['references'][row['shot']['sourceIndex']]);engine.save(task)
 task['sourceEvidenceReviewAudit']={'additionalIndependentReviewRequests':1,'newImageGenerations':0,'newSourceAnalyses':0,'imageBytesUnchanged':True,'allOriginalFailuresRetained':True,'qualityThresholdsChanged':False,'manualRetouch':0,'furtherReviewAllowed':False}
 task.update(status='completed'if passed(row)else'needs_revision',completed=time.time());task.pop('pending',None);engine.save(task)

def review_references(task,engine):
 scope=task['request'].get('sourceEvidenceReview')
 if not scope:return [],''
 if scope.get('version')!=VERSION or digest(scope['evidence'])!=scope['evidenceDigest']:raise ValueError('新增原图证据签名变化')
 photos=scope['evidence']['photos']
 for photo in photos:
  if engine.asset(photo['url'])[1]!=photo['sha256']:raise ValueError('新增原片改变')
 return [p['url']for p in photos],(' Additional references explicitly labelled supplementary_same_colour_source are real same-offer same-colour product photographs from other angles. Use them to resolve visibility uncertainties in the primary source only where construction is actually visible; do not assume the prior failure is mistaken. The primary source remains the neutral colour, fine plaid repeat and appearance anchor; supplementary scene lighting cannot justify a darker, redder or warmer output. All original independent structure/pattern/colour and technical checks remain required. Prior source observations describe only their own source view; do not invent hidden seams. No pass is implied by adding evidence. ')
