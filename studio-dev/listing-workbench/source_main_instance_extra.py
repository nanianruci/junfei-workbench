"""One explicit extra instance correction, retaining the previous independent evidence."""
import copy,hashlib,json,time,uuid
from contextlib import closing
from pathlib import Path
import app_paths
POLICY='source-main-authorized-extra-instance-once-v1'

def eligible(base):
 req=base.get('request')or{};receipt=base.get('sourceMainInstanceSelection')or{};attempts=receipt.get('attempts')or[]
 return(base.get('status')=='failed'and 'foregroundInstanceExtraRecovery'not in req
  and req.get('foregroundSelectionPolicy')=='source-main-product-instance-selection-v1'
  and req.get('foregroundInstanceSelectionRecovery',{}).get('maximumSelectionAttempts')==1
  and req.get('sourceMainBackgroundPolicy')=='source-foreground-to-white-v1'and req.get('count')==7
  and not base.get('pending')and not base.get('results')and not base.get('attempts')and not base.get('automaticCorrections')
  and receipt.get('state')=='rejected'and receipt.get('verified')is False and receipt.get('accepted')is False
  and receipt.get('subject')=={'productName':base.get('productName'),'role':'source_garment'}
  and len(attempts)==1 and attempts[0].get('quality',{}).get('accepted')is True
  and attempts[0].get('independentReview',{}).get('accepted')is False
  and bool(attempts[0]['independentReview'].get('issues'))and bool(attempts[0]['independentReview'].get('leaks'))
  and all(x.get('kind')=='other_garment'for x in attempts[0]['independentReview']['leaks'])
  and len(base.get('sourceMainInstanceVision',[]))==2 and all(x.get('state')=='returned'for x in base['sourceMainInstanceVision'])
  and len(base.get('plan',{}).get('shots',[]))==7 and bool(base.get('sourceDetailContract')))

def evidence(base,engine):
 import automatic_garment_selection as auto
 receipt=base['sourceMainInstanceSelection'];folder=Path(receipt['runPath']).resolve();root=(app_paths.DATA/'source-main-instance-selection').resolve()
 if not folder.is_relative_to(root):raise ValueError('原实例选区不属于当前账号')
 from PIL import Image
 source=Image.open(folder/'source.png').convert('RGBA')
 if auto._pixels(source,'RGBA')!=receipt['sourcePixelSha256']:raise ValueError('原选区源像素摘要变化')
 url=base['request']['references'][base['plan']['shots'][0]['sourceIndex']];actual,sha=engine.asset(url)
 if sha!=base['request']['referenceSha256'][base['plan']['shots'][0]['sourceIndex']]or auto._pixels(actual,'RGBA')!=receipt['sourcePixelSha256']:raise ValueError('原任务源图与选区不符')
 attempt=receipt['attempts'][0]
 for name,key in [('plan','plan'),('review','independentReview')]:
  saved=json.loads((folder/'attempt-01'/(name+'.json')).read_text('utf8'))
  if saved.get('state')!='completed'or saved.get('signature')!=auto._sha(auto._json(saved.get('request')).encode()):raise ValueError('原模型选点/复核未完整返回或摘要不符')
  raw=saved.get('raw');result=raw.get('result')if isinstance(raw,dict)and isinstance(raw.get('result'),dict)else raw
  if result!=attempt[key]:raise ValueError('原模型返回与任务证据不一致')
 return copy.deepcopy(attempt['independentReview'])

def start(data,product,engine):
 from image_engine_suite_revision import digest
 import source_detail_contract as details
 if set(data)!={'productId','sourceMainSelectionRecovery'}or data['productId']!=product['id']:raise ValueError('额外实例纠正参数无效')
 scope=data['sourceMainSelectionRecovery']
 if set(scope)!={'sourceTaskId','authorizedExtra'}or scope['authorizedExtra']is not True:raise ValueError('额外纠正须明确授权且仅引用原任务')
 rid=hashlib.sha256((POLICY+':'+product['id']+':'+scope['sourceTaskId']).encode()).hexdigest()
 with engine.LOCK,closing(engine.db())as conn:
  old=conn.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
  if old:return json.loads(old[0])
  base=engine.get(scope['sourceTaskId'])
  if base.get('productId')!=product['id']or not eligible(base):raise ValueError('只接续已完整返回的原一次实例纠正失败，未知/递归/已产图不重试')
  engine.require_codex();engine.assert_assets(base);details.assert_contract(base['sourceDetailContract'],base['request']['referenceSha256']);evidence(base,engine)
  for(raw,)in conn.execute('SELECT body FROM tasks'):
   t=json.loads(raw);r=t.get('request')or{}
   if t.get('productId')==product['id']and r.get('referenceSha256',[])[:1]==base['request']['referenceSha256'][:1]and r.get('foregroundInstanceExtraRecovery'):raise ValueError('该原片已使用额外实例纠正，只能对账')
  req=copy.deepcopy(base['request']);req['foregroundInstanceExtraRecovery']={'version':POLICY,'sourceTaskId':base['id'],'baseDigest':digest(base),
   'maximumAdditionalSelectionAttempts':1,'priorInstanceSelectionAttempts':1,'newSourceAnalyses':0,'newSuitePlanningCalls':0,
   'qualityThresholdsChanged':False,'originalFailuresAndCountsPreserved':True,'explicitUserAuthorization':True}
  omitted={'id','requestId','request','signature','status','error','created','updated','completed','leaseUntil','sourceMainProductionStarted',
   'sourceMainArtifacts','sourceMainMaskReviews','sourceMainMaskReviewContextVersion','sourceMainInstanceSelection','sourceMainInstanceVision'}
  task={k:copy.deepcopy(v)for k,v in base.items()if k not in omitted};task.setdefault('sourceMainInstanceHistory',[]).append({'sourceTaskId':base['id'],
   'selection':copy.deepcopy(base['sourceMainInstanceSelection']),'vision':copy.deepcopy(base['sourceMainInstanceVision']),'error':base['error']})
  task.update(id=uuid.uuid4().hex,requestId=rid,signature=digest(req),request=req,status='queued',created=time.time());engine.save(task)
 engine.launch(task['id']);return engine.get(task['id'])

def select(task,source,kind,engine):
 import automatic_garment_selection as auto
 from image_engine_suite_revision import digest
 scope=task['request']['foregroundInstanceExtraRecovery'];base=engine.get(scope['sourceTaskId'])
 if not eligible(base)or digest(base)!=scope['baseDigest']:raise ValueError('原失败或追加纠正身份变化')
 previous=evidence(base,engine)
 class Backend(auto.LocalBackend):
  def prior_independent_review(self):return copy.deepcopy(previous)
 def vision(instruction,context,images):
  index=len(task.setdefault('sourceMainInstanceVision',[]))+1;row={'ordinal':index,'state':'intent'};task['sourceMainInstanceVision'].append(row);engine.save(task)
  urls=[engine.cache(im)['url']for im in images];result=engine.json_model(instruction,context,urls,'source_main_extra_instance_'+str(index));row.update(state='returned',resultDigest=digest(result));engine.save(task);return result
 try:
  mask,receipt=auto.prepare(source,kind,vision=vision,cache_root=app_paths.DATA/'source-main-instance-selection',local_backend=Backend(),
   vision_metadata={'provider':'current_account_codex_tools','taskId':task['id'],'policy':POLICY},
   subject={'productName':task['productName'],'role':'source_garment'},initial_feedback={'priorIndependentReview':previous,'previousPlan':base['sourceMainInstanceSelection']['attempts'][0]['plan']},max_attempts=1)
 except auto.SelectionRejected as error:
  task['sourceMainInstanceSelection']=copy.deepcopy(error.receipt);engine.save(task);raise
 task['sourceMainInstanceSelection']=copy.deepcopy(receipt);engine.save(task)
 if receipt.get('accepted')is not True or receipt.get('verified')is not True:raise ValueError('额外选区未独立通过')
 return mask,receipt
