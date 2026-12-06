"""Spend the original second selection attempt after a background-only rejection.

No source/plan regeneration, caller pixels or extra selection allowance. The
first accepted mask can be rejected by the later composite inspection; that
inspection becomes feedback for the one still-unused original attempt.
"""
import copy,re,time
import app_paths
from image_engine_suite_revision import digest,passed

FIELD='foregroundBoundarySelectionRecovery'
ENTRY='resumeForegroundBoundarySelection'
POLICY='remaining-original-foreground-boundary-selection-v1'
BAD={'maskOnlyTargetGarment','maskExcludesBackground','selectedPixelsSupportedBySource',
     'whiteBackgroundCorrect','backgroundRemovedCleanly'}

def eligible(task):
 import source_main_cutout as cutout
 req=task.get('request')or{};sel=task.get('sourceMainInstanceSelection')or{};qa=(task.get('sourceMainMaskReviews')or{}).get('0')or{};a=(task.get('sourceMainArtifacts')or{}).get('0')or{}
 attempts=sel.get('attempts')or[];vision=task.get('sourceMainInstanceVision')or[]
 return (task.get('status')=='failed'and not task.get(FIELD)
  and req.get('mode')=='suite'and req.get('count')==7
  and req.get('sourceMainBackgroundPolicy')==cutout.POLICY
  and req.get('foregroundSelectionPolicy')=='source-main-product-instance-selection-v1'
  and req.get('sourceMainSelectionPurpose')=='conservative-countable-source-garment-only-v1'
  and not any(req.get(k)for k in('foregroundInstanceSelectionRecovery','foregroundInstanceExtraRecovery','sourceMainBackgroundRecovery','sourceMainMeasurementHandoff','sourceMainMeasurementOwnershipRecovery','sourceMainMatteEdgeRecovery'))
  and not any(task.get(k)for k in('results','attempts','pending','providerJobId','automaticCorrections','sourceSuiteFidelityResume','sourceMainInstanceHistory'))
  and task.get('sourceMainProductionStarted')=={'0':True}and set(task.get('sourceMainArtifacts')or{})=={'0'}and not a.get('geometry')
  and set(a.get('files')or{})=={'sourceMask','overlay','foregroundAlpha','whiteComposite'}
  and sel.get('maxAttempts')==sel.get('identity',{}).get('maxAttempts')==2
  and sel.get('accepted')is True and sel.get('verified')is True and len(attempts)==1
  and attempts[0].get('quality',{}).get('accepted')is True and attempts[0].get('independentReview',{}).get('accepted')is True
  and len(vision)==2 and all(x.get('state')=='returned'for x in vision)
  and all(qa.get(k)is(k not in BAD)for k in cutout.FLAGS)
  and isinstance(qa.get('issues'),list)and len(qa['issues'])==2 and all(isinstance(s,str)and s.strip()for s in qa['issues'])
  and cutout.valid_box(qa.get('garmentBox'))
  and len(task.get('plan',{}).get('shots',[]))==len(task.get('plannerProposal',{}).get('shots',[]))==7
  and bool(task.get('sourceDetailContract'))
  and str(task.get('error','')).startswith('原片前景/衣料/白底独立核实未通过：'))

def start(data,product,engine):
 scope=data.get(ENTRY)
 if (set(data)!={'productId',ENTRY}or data['productId']!=product['id']or not isinstance(scope,dict)
  or set(scope)!={'sourceTaskId','confirmed','userInstruction'}or scope['confirmed']is not True
  or not re.fullmatch('[a-f0-9]{32}',str(scope['sourceTaskId']))
  or not isinstance(scope['userInstruction'],str)or not 1<=len(scope['userInstruction'].strip())<=1000):raise ValueError('须明确绑定原任务和已授权接续，不接受坐标、蒙版或替换原图')
 with engine.LOCK:
  task=engine.get(scope['sourceTaskId'])
  if task['productId']!=product['id']:raise ValueError('原任务不属于当前商品')
  if task.get(FIELD):return task
  if task['id']in engine.ACTIVE or not eligible(task):raise ValueError('不是仍有原第2次选区额度的背景误计失败；未知、已耗尽或其他损伤不接续')
  engine.assert_assets(task)
  from source_main_foreground_context import checked_artifacts
  checked_artifacts(task,engine) # exact original source/mask/worker/alpha/white replay, no approval
  engine.require_codex();old=copy.deepcopy(task)
  task[FIELD]={'phase':'queued','policy':POLICY,'originalSnapshot':old,'originalDigest':digest(old),
   'requestDigest':digest(task['request']),'planDigest':digest(task['plan']),
   'originalSelectionLimit':2,'usedSelectionAttemptsBefore':1,'maximumAdditionalSelectionAttempts':1,
   'maximumAdditionalSelectionVisionCalls':2,'maximumAdditionalForegroundReviews':1,
   'maximumAdditionalMainReviews':1,'newSourceAnalyses':0,'newSuitePlans':0,'newMainImageGenerations':0,
   'originalFailuresAndCountsPreserved':True,'qualityThresholdsChanged':False,'authorization':copy.deepcopy(scope)}
  task.pop('error',None);task.update(status='queued',updated=time.time());engine.save(task)
 engine.launch(task['id']);return engine.get(task['id'])

def ensure_main(task,engine):
 scope=task[FIELD]
 if scope['phase']=='suite_resuming':return True
 old=scope['originalSnapshot']
 if (scope['phase']!='queued'or not eligible(old)or digest(old)!=scope['originalDigest']
  or digest(task['request'])!=scope['requestDigest']or digest(task['plan'])!=scope['planDigest']
  or task.get('sourceMainInstanceVision')!=old.get('sourceMainInstanceVision')
  or task.get('results')!=old.get('results')or task.get('attempts')!=old.get('attempts')
  or task.get('automaticCorrections')!=old.get('automaticCorrections')):raise ValueError('原证据已变或接续已经开始；只核对原意图，不重复调用')
 import automatic_garment_selection as auto
 from source_main_measurement_purpose import adapt
 import source_main_cutout as cutout
 shot=task['plan']['shots'][0];url=task['request']['references'][shot['sourceIndex']];source,sha=engine.asset(url)
 if sha!=old['sourceMainArtifacts']['0']['sourceSha256']:raise ValueError('真实原片变化')
 scope['phase']='selection_intent';task['status']='processing';engine.save(task)
 def vision(instruction,context,images):
  if len(task['sourceMainInstanceVision'])>=4:raise ValueError('原2次选区的4次视觉调用已用完')
  row={'ordinal':len(task['sourceMainInstanceVision'])+1,'phase':POLICY,'state':'intent'};task['sourceMainInstanceVision'].append(row);engine.save(task)
  instruction,context=adapt(instruction,context)
  result=engine.json_model(instruction,context,[engine.cache(im)['url']for im in images],'source_main_remaining_boundary_'+str(row['ordinal']))
  row.update(state='returned',resultDigest=digest(result));engine.save(task);return result
 feedback={'independentSourceMaskReview':copy.deepcopy(old['sourceMainMaskReviews']['0']),
  'previousPlan':copy.deepcopy(old['sourceMainInstanceSelection']['attempts'][0]['plan']),
  'purpose':'Later original-source/white-composite inspection rejected pale BACKGROUND counted beside the garment. Use only the remaining second original attempt. Re-evaluate actual garment boundaries from source; do not treat the prior acceptance as truth, expand into background, remove actual knit or change any safety gate.'}
 try:
  mask,receipt=auto.prepare(source,old['sourceMainArtifacts']['0']['kind'],vision=vision,
   cache_root=app_paths.DATA/'source-main-instance-selection',
   vision_metadata={'provider':'current_account_codex_tools','taskId':task['id'],'policy':POLICY,'purpose':task['request']['sourceMainSelectionPurpose']},
   subject={'productName':task['productName'],'role':'source_garment'},initial_feedback=feedback,max_attempts=1)
 except auto.SelectionRejected as error:
  scope.update(phase='selection_rejected',secondSelection=copy.deepcopy(error.receipt),totalSelectionAttemptsUsed=1+len(error.receipt.get('attempts',[])));engine.save(task);raise
 scope.update(secondSelection=copy.deepcopy(receipt),totalSelectionAttemptsUsed=1+len(receipt.get('attempts',[])))
 if (scope['totalSelectionAttemptsUsed']!=2 or receipt.get('accepted')is not True or receipt.get('verified')is not True):raise ValueError('原第2次选区未完整独立通过')
 task.setdefault('sourceMainInstanceHistory',[]).append({'selection':copy.deepcopy(old['sourceMainInstanceSelection']),'vision':copy.deepcopy(old['sourceMainInstanceVision']),'postCompositeReview':copy.deepcopy(old['sourceMainMaskReviews']['0']),'originalError':old['error']})
 task['sourceMainInstanceSelection']=copy.deepcopy(receipt)
 task.setdefault('sourceMainMaskReviewHistory',[]).append({'response':copy.deepcopy(old['sourceMainMaskReviews']['0']),'originalError':old['error'],'scope':POLICY})
 scope['phase']='foreground_review_intent';engine.save(task)
 # The unchanged fixed matte is reused, with its opaque-core protection now
 # supplied by the independently checked second automatic selection.
 row=cutout.render_source(task,shot,url,engine,source,sha,old['sourceMainArtifacts']['0']['kind'],mask,receipt)
 task['results']=[row];scope['phase']='main_review_intent';engine.save(task)
 engine.review(task,row,url);scope['mainReviewReturned']=True;engine.save(task)
 if not passed(row):scope['phase']='main_needs_revision';task.update(status='needs_revision',completed=time.time());engine.save(task);return False
 from source_main_candidate_proof import preserved_main_proof
 preserved_main_proof(task,row,engine)
 task['sourceSuiteFidelityResume']={'slot':1,'failedSourceIndex':old['plan']['shots'][1]['sourceIndex'],
  'originalTaskDigest':scope['originalDigest'],'originalError':old['error'],'retainedResultsDigest':digest(task['results']),
  'providerSlots':[],'originalCorrectionCount':len(old.get('automaticCorrections',[])),
  'localAnalysisScope':POLICY,'useVerifiedMainSourceMask':True,'newMainImageGenerations':0,'originalPlanAndRequestsUnchanged':True}
 scope['phase']='suite_resuming';engine.save(task);return True
