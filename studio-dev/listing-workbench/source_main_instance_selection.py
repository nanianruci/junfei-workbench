"""Product-aware selection for real foreground mains, with one bounded repair.

Reuse the existing audited automatic segmentation tool. No caller points,
garment pixels, parser protection rules or quality thresholds are modified.
"""
import copy,hashlib,json,time,uuid
from contextlib import closing
from pathlib import Path
import app_paths

POLICY='source-main-product-instance-selection-v1'

def eligible(base):
 import source_main_cutout as cutout
 req=base.get('request')or{};review=(base.get('sourceMainMaskReviews')or{}).get('0')or{}
 ownership={'maskOnlyTargetGarment','maskExcludesSkinShoesBagAndOtherClothes','selectedPixelsSupportedBySource'}
 return(base.get('status')=='failed'and req.get('sourceMainBackgroundPolicy')==cutout.POLICY
  and not req.get('foregroundSelectionPolicy')and not req.get('foregroundInstanceSelectionRecovery')
  and req.get('count')==7 and not base.get('results')and not base.get('attempts')and not base.get('pending')
  and not base.get('automaticCorrections')and not base.get('providerJobId')
  and str(base.get('error','')).startswith('原片前景/衣料/白底独立核实未通过：')
  and base.get('sourceMainProductionStarted')=={'0':True}and set(base.get('sourceMainArtifacts')or{})=={'0'}
  and not base['sourceMainArtifacts']['0'].get('geometry')and len(base.get('plan',{}).get('shots',[]))==7
  and len(base.get('plannerProposal',{}).get('shots',[]))==7 and bool(base.get('sourceDetailContract'))
  and bool(review.get('issues'))and any(review.get(k)is False for k in ownership)
  and all(review.get(k)is True for k in cutout.FLAGS if k not in ownership)
  and cutout.valid_box(review.get('garmentBox')))

def start(data,product,engine):
 scope=data.get('sourceMainSelectionRecovery')
 if isinstance(scope,dict)and set(scope)=={'sourceTaskId'} and __import__('source_main_measurement_ownership').initial_eligible(engine.get(scope['sourceTaskId'])):
  return __import__('source_main_measurement_ownership').start(data,product,engine)
 if isinstance(scope,dict)and set(scope)=={'sourceTaskId','authorizedExtra'}and scope['authorizedExtra']is True and __import__('source_main_measurement_ownership').eligible(engine.get(scope['sourceTaskId'])):
  return __import__('source_main_measurement_ownership').start(data,product,engine)
 if isinstance(data.get('sourceMainSelectionRecovery'),dict)and data['sourceMainSelectionRecovery'].get('authorizedExtra')is True:
  return __import__('source_main_instance_extra').start(data,product,engine)
 from image_engine_suite_revision import digest
 import source_detail_contract as details
 if(set(data)!={'productId','sourceMainSelectionRecovery'}or data['productId']!=product['id']
    or not isinstance(data['sourceMainSelectionRecovery'],dict)or set(data['sourceMainSelectionRecovery'])!={'sourceTaskId'}):
  raise ValueError('主图实例选区接续仅接受原任务，不接收手绘坐标或蒙版')
 scope=data['sourceMainSelectionRecovery'];rid=hashlib.sha256((POLICY+':'+product['id']+':'+scope['sourceTaskId']).encode()).hexdigest()
 with engine.LOCK,closing(engine.db())as conn:
  row=conn.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
  if row:return json.loads(row[0])
  base=engine.get(scope['sourceTaskId'])
  if base.get('productId')!=product['id']or not eligible(base):raise ValueError('只接续已确认内搭/配饰误计的唯一原片主图失败，未知或已纠正拒绝')
  engine.require_codex();engine.assert_assets(base);details.assert_contract(base['sourceDetailContract'],base['request']['referenceSha256'])
  for f in base['sourceMainArtifacts']['0']['files'].values():
   if engine.asset(f['url'])[1]!=f['sha256']:raise ValueError('原失败证据字节已变化')
  # A related recovery must not obtain another paid correction for this source.
  for(raw,)in conn.execute('SELECT body FROM tasks'):
   prior=json.loads(raw);p=prior.get('request')or{}
   if(prior.get('productId')==product['id']and p.get('referenceSha256',[])[:1]==base['request']['referenceSha256'][:1]
      and p.get('foregroundSelectionPolicy')):raise ValueError('该原片已有实例选区生产或纠正，只能对账')
  req=copy.deepcopy(base['request']);req['foregroundSelectionPolicy']=POLICY
  req['foregroundInstanceSelectionRecovery']={'version':POLICY,**scope,'baseDigest':digest(base),
   'maximumSelectionAttempts':1,'oldMaskReviews':1,'newSourceAnalyses':0,'newPlanningCalls':0,
   'newImageGenerationsForMain':0,'oldFailuresAndCountsPreserved':True,'qualityThresholdsChanged':False}
  req['reusedPlan']={'proposal':copy.deepcopy(base['plannerProposal']),'sourceDetailContract':copy.deepcopy(base['sourceDetailContract']),
   'parentTaskId':base['id'],'reason':POLICY}
  omitted={'id','requestId','signature','request','status','error','created','updated','completed','leaseUntil',
   'sourceMainProductionStarted','sourceMainArtifacts','sourceMainMaskReviews','sourceMainMaskReviewContextVersion'}
  task={k:copy.deepcopy(v)for k,v in base.items()if k not in omitted}
  task['sourceMainInstanceHistory']=[{'sourceTaskId':base['id'],'artifacts':copy.deepcopy(base['sourceMainArtifacts']),
   'maskReviews':copy.deepcopy(base['sourceMainMaskReviews']),'error':base['error']}]
  task.update(id=uuid.uuid4().hex,requestId=rid,signature=digest(req),request=req,status='queued',created=time.time());engine.save(task)
 engine.launch(task['id']);return engine.get(task['id'])

def select(task,source,kind,engine):
 if task['request'].get('sourceMainMeasurementOwnershipRecovery'):
  return __import__('source_main_measurement_ownership').select(task,source,kind,engine)
 if task['request'].get('sourceMainMeasurementHandoff'):
  return __import__('source_main_measurement_handoff').select(task,source,kind,engine)
 if task['request'].get('foregroundInstanceExtraRecovery'):
  return __import__('source_main_instance_extra').select(task,source,kind,engine)
 import automatic_garment_selection as automatic
 from image_engine_suite_revision import digest
 req=task['request']
 if req.get('foregroundSelectionPolicy')!=POLICY:raise ValueError('未知主图实例选区策略')
 scope=req.get('foregroundInstanceSelectionRecovery');feedback=None
 background_recovery=req.get('sourceMainBackgroundRecovery')
 if background_recovery:
  feedback=__import__('source_main_background_recovery').selection_feedback(task,engine)
 if scope:
  base=engine.get(scope['sourceTaskId'])
  if not eligible(base)or digest(base)!=scope['baseDigest']:raise ValueError('原选区失败和证据改变，不能纠正')
  feedback={'independentSourceMaskReview':base['sourceMainMaskReviews']['0'],'purpose':'correct actual other-garment leak; preserve every safety gate'}
 def vision(instruction,context,images):
  ordinal=len(task.setdefault('sourceMainInstanceVision',[]))+1
  row={'ordinal':ordinal,'phase':context.get('phase','automatic_instance_selection'),'state':'intent'}
  task['sourceMainInstanceVision'].append(row);engine.save(task)
  urls=[engine.cache(im)['url']for im in images]
  if req.get('sourceMainSelectionPurpose')==__import__('source_main_measurement_purpose').POLICY:
   instruction,context=__import__('source_main_measurement_purpose').adapt(instruction,context)
  result=engine.json_model(instruction,context,urls,'source_main_product_instance_'+str(ordinal))
  row.update(state='returned',resultDigest=digest(result));engine.save(task)
  return result
 try:
  mask,receipt=automatic.prepare(source,kind,vision=vision,cache_root=app_paths.DATA/'source-main-instance-selection',
   vision_metadata={'provider':'current_account_codex_tools','taskId':task['id'],'policy':POLICY,'purpose':req.get('sourceMainSelectionPurpose')},
   subject={'productName':task['productName'],'role':'source_garment'},initial_feedback=feedback,max_attempts=1 if scope or background_recovery else 2)
 except automatic.SelectionRejected as error:
  task['sourceMainInstanceSelection']=copy.deepcopy(error.receipt);engine.save(task);raise
 task['sourceMainInstanceSelection']=copy.deepcopy(receipt);engine.save(task)
 if receipt.get('verified')is not True or receipt.get('accepted')is not True:raise ValueError('主图商品实例选区尚未独立通过')
 return mask,receipt
