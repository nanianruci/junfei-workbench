"""Continue unspent main-image checks with an unchanged conservative candidate.

Colour-edit completeness rejection remains false. A measurement candidate
becomes evidence only after the original independent main-mask and full image QA.
"""
import copy,hashlib,json,time,uuid
from contextlib import closing
from pathlib import Path
import app_paths
POLICY='source-main-conservative-measurement-handoff-v1'

def eligible(base):
 req=base.get('request')or{};receipt=base.get('sourceMainInstanceSelection')or{};rows=receipt.get('attempts')or[]
 if not(base.get('status')=='failed'and req.get('foregroundInstanceExtraRecovery')
  and 'sourceMainMeasurementHandoff'not in req and req.get('sourceMainBackgroundPolicy')=='source-foreground-to-white-v1'
  and req.get('foregroundSelectionPolicy')=='source-main-product-instance-selection-v1'and req.get('count')==7
  and not base.get('pending')and not base.get('results')and not base.get('attempts')and not base.get('automaticCorrections')
  and not base.get('sourceMainArtifacts')and not base.get('sourceMainMaskReviews')
  and receipt.get('state')=='rejected'and receipt.get('verified')is False and receipt.get('accepted')is False
  and len(rows)==1 and len(base.get('sourceMainInstanceVision',[]))==2
  and all(x.get('state')=='returned'for x in base['sourceMainInstanceVision'])and len(base.get('plan',{}).get('shots',[]))==7):return False
 row=rows[0];review=row.get('independentReview')or{};quality=row.get('quality')or{}
 return(quality.get('accepted')is True and quality.get('protectedChangedPixels')==0 and quality.get('backgroundPointHits')==0
  and review.get('accepted')is False and review.get('leaks')==[]and bool(review.get('misses'))and bool(review.get('issues'))
  and isinstance(row.get('plan'),dict)and bool(row.get('compiled'))and bool(base.get('sourceDetailContract')))


def component_eligible(base):
 req=base.get('request')or{}
 return(base.get('status')=='failed'and base.get('error')=='服装主体证据不足'
  and req.get('sourceMainMeasurementHandoff',{}).get('version')==POLICY and 'sourceMainComponentReplay'not in req
  and not base.get('pending')and not base.get('results')and not base.get('attempts')and not base.get('sourceMainArtifacts')
  and not base.get('sourceMainMaskReviews')and bool(base.get('sourceMainMeasurementCandidate'))
  and base['sourceMainMeasurementCandidate'].get('measurementOwnershipApproved')is False
  and base['sourceMainMeasurementCandidate'].get('originalRecolourCompletenessAccepted')is False)

def candidate(base,engine):
 import automatic_garment_selection as auto
 from PIL import Image
 receipt=base['sourceMainInstanceSelection'];folder=Path(receipt['runPath']).resolve();root=(app_paths.DATA/'source-main-instance-selection').resolve()
 if not folder.is_relative_to(root):raise ValueError('测量候选不属于当前账号')
 source=Image.open(folder/'source.png').convert('RGBA');mask=Image.open(folder/'attempt-01/mask.png').convert('L')
 if source.size!=mask.size or auto._pixels(source,'RGBA')!=receipt['sourcePixelSha256']:raise ValueError('测量候选源像素/尺寸变化')
 idx=base['plan']['shots'][0]['sourceIndex'];actual,sha=engine.asset(base['request']['references'][idx])
 if sha!=base['request']['referenceSha256'][idx]or auto._pixels(actual,'RGBA')!=receipt['sourcePixelSha256']:raise ValueError('原任务真实源图变化')
 old=receipt['attempts'][0]
 for name,field in [('plan','plan'),('review','independentReview')]:
  saved=json.loads((folder/'attempt-01'/(name+'.json')).read_text('utf8'))
  if(saved.get('state')!='completed'or saved.get('signature')!=auto._sha(auto._json(saved.get('request')).encode())
     or saved.get('result')!=old[field]):raise ValueError('原实例选点或完整复核回执变化')
  if name=='review':
   expected=[source,auto._overlay(source,mask)]
   actual_images=saved['request']['images']
   if actual_images!=[{'size':list(im.size),'rgbaSha256':auto._pixels(im,'RGBA')}for im in expected]:raise ValueError('候选不是原独立复核实际查看的相同选区字节')
 return mask,{'version':POLICY,'sourceTaskId':base['id'],'candidatePixelSha256':auto._pixels(mask,'L'),
  'candidateFileSha256':hashlib.sha256((folder/'attempt-01/mask.png').read_bytes()).hexdigest(),
  'originalRecolourCompletenessAccepted':False,'originalNumericGate':copy.deepcopy(old['quality']),
  'originalIndependentReview':copy.deepcopy(old['independentReview']),'measurementOwnershipApproved':False,
  'maskAndSourcePixelsUnchanged':True,'newSelectionAttempts':0,'newSourceAnalyses':0,'newPlanningCalls':0,
  'requiresOriginalIndependentMainMaskReview':True,'requiresCompleteOriginalFinalQA':True,'humanReviewed':False}

def start(data,product,engine):
 from image_engine_suite_revision import digest
 import source_detail_contract as detail
 if set(data)!={'productId','sourceMainContextRecovery'}or data['productId']!=product['id']:raise ValueError('测量用途接续参数无效')
 scope=data['sourceMainContextRecovery']
 if not isinstance(scope,dict)or set(scope)!={'sourceTaskId'}:raise ValueError('测量用途接续不接受点、蒙版或新图')
 rid=hashlib.sha256((POLICY+':'+product['id']+':'+scope['sourceTaskId']).encode()).hexdigest()
 with engine.LOCK,closing(engine.db())as conn:
  row=conn.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
  if row:return json.loads(row[0])
  base=engine.get(scope['sourceTaskId'])
  component_replay=component_eligible(base)
  if base.get('productId')!=product['id']or not(eligible(base)or component_replay):raise ValueError('仅接续无误选、数值通过且主图独立核实尚未提交的保守测量候选')
  origin=engine.get(base['request']['sourceMainMeasurementHandoff']['sourceTaskId'])if component_replay else base
  if component_replay and not eligible(origin):raise ValueError('原衣料候选或失败范围已变化')
  engine.require_codex();engine.assert_assets(base);detail.assert_contract(base['sourceDetailContract'],base['request']['referenceSha256']);_,proof=candidate(origin,engine)
  req=copy.deepcopy(base['request'])
  if component_replay:
   if base['sourceMainMeasurementCandidate']['candidatePixelSha256']!=proof['candidatePixelSha256']:raise ValueError('原测量候选字节变化')
   req['sourceMainComponentReplay']={'sourceTaskId':base['id'],'baseDigest':digest(base),'sameMaskPixelSha256':proof['candidatePixelSha256'],'newSelectionAttempts':0,'newSourceAnalyses':0,'newPlanningCalls':0,'qualityThresholdsChanged':False}
  else:
   req['sourceMainMeasurementHandoff']={'version':POLICY,**scope,'baseDigest':digest(base),
    'candidatePixelSha256':proof['candidatePixelSha256'],'newSelectionAttempts':0,'newSourceAnalyses':0,'newSuitePlanningCalls':0,
    'oldRejectedRecolourReviewPreserved':True,'qualityThresholdsChanged':False}
  omitted={'id','requestId','signature','request','status','error','created','updated','completed','leaseUntil','sourceMainProductionStarted',
   'sourceMainArtifacts','sourceMainMaskReviews','sourceMainInstanceSelection','sourceMainInstanceVision'}
  task={k:copy.deepcopy(v)for k,v in base.items()if k not in omitted};task.setdefault('sourceMainInstanceHistory',[]).append({'sourceTaskId':base['id'],
   'selection':copy.deepcopy(base.get('sourceMainInstanceSelection')),'vision':copy.deepcopy(base.get('sourceMainInstanceVision')),'measurementCandidate':copy.deepcopy(base.get('sourceMainMeasurementCandidate')),'error':base['error']})
  task.update(id=uuid.uuid4().hex,requestId=rid,signature=digest(req),request=req,status='queued',created=time.time());engine.save(task)
 engine.launch(task['id']);return engine.get(task['id'])

def select(task,source,kind,engine):
 from image_engine_suite_revision import digest
 import automatic_garment_selection as auto
 replay=task['request'].get('sourceMainComponentReplay')
 if replay:
  prior=engine.get(replay['sourceTaskId'])
  if not component_eligible(prior)or digest(prior)!=replay['baseDigest']:raise ValueError('原组件本地失败改变，不能接续')
 scope=task['request']['sourceMainMeasurementHandoff'];base=engine.get(scope['sourceTaskId'])
 if not eligible(base)or digest(base)!=scope['baseDigest']or kind!=base['request']['fidelityPolicy']['garmentKind']:raise ValueError('原用途接续身份或类别变化')
 mask,proof=candidate(base,engine)
 if auto._pixels(source,'RGBA')!=base['sourceMainInstanceSelection']['sourcePixelSha256']or proof['candidatePixelSha256']!=scope['candidatePixelSha256']:raise ValueError('原候选选区或源像素已变化')
 task['sourceMainMeasurementCandidate']=proof;engine.save(task)
 return mask,proof
