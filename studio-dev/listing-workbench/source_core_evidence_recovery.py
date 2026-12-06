"""One new source-attribution proof, reusing exhausted plans and unchanged mask."""
import copy,hashlib,json,time,uuid
from pathlib import Path
from contextlib import closing
from PIL import Image
from image_engine_suite_revision import digest,passed
import source_core_witnesses as witnesses
POLICY='source-main-once-independent-core-attribution-v1'
ATTRIBUTION='''Independently classify actual ORIGINAL-SOURCE pixels for the pictured sellable cardigan. The first image is the unchanged full original photograph. Subsequent diagnostic panels show the exact same original region unmarked on the left and a RED hypothesis region on the right, identified by its immutable Rxx ID. Red is a category-model disagreement HYPOTHESIS, not confirmed clothing or a desired result. Decide solely from visible source material and object boundaries. For EVERY supplied ID return classification garment / non_product / uncertain, nonProductType null for garment or uncertain and one of background/inner_top/other_clothing/skin/hair/accessory for non_product, plus concrete evidence. A mixed region containing ANY actual cardigan fabric must be garment or uncertain, never non_product. Trousers, a separate inner shirt and staircase/wall are not the cardigan. Do not invent new coordinates, extend a region, combine IDs, rely on the absence of blue/red selection or try to satisfy a score; no numeric acceptance target is supplied. Return exactly {regions:[{id,classification,nonProductType,evidence}]} with all supplied IDs once each. Uncertain attribution stays unchanged. This classification neither edits nor approves an image or a garment mask.'''
def freeze(parent,engine):
 req=parent.get('request')or{};receipt=parent.get('sourceMainInstanceSelection')or{}
 if(parent.get('status')!='failed'or parent.get('pending')or parent.get('providerJobId')or parent.get('results')or parent.get('attempts')
  or parent.get('error')!='自动选区在2次有界分析后仍未通过，未交付未核实蒙版'
  or req.get('count')!=1 or req.get('mode')!='suite'or req.get('sourceMainBackgroundPolicy')!='source-foreground-to-white-v1'
  or req.get('sourceMainSelectionPurpose')!='conservative-countable-source-garment-only-v1'
  or req.get('sourceCoreEvidenceRecovery')or len(parent.get('plan',{}).get('shots',[]))!=1
  or not parent.get('sourceDetailContract')or parent.get('sourceMainArtifacts')
  or parent.get('sourceMainProductionStarted')!={'0':True}
  or [r.get('ordinal')for r in parent.get('sourceMainInstanceVision',[])]!=[1,2,3,4]or any(r.get('state')!='returned'for r in parent['sourceMainInstanceVision'])):raise ValueError('仅复用原两轮均已返回、未交付原片主图的唯一核心数值分歧，不重试未知或新增全局分析')
 for attempt in receipt.get('attempts',[]):
  review=attempt.get('independentReview')or{}
  if attempt.get('quality',{}).get('issues')!=['independent_cloth_core_not_covered']or review.get('leaks')!=[]or review.get('misses')!=[]:raise ValueError('存在实际选区归属/漏选缺陷，不以核心证据澄清代替修图')
 engine.assert_assets(parent);engine.require_codex();source,mask,protection,evidence,proof=witnesses.load(receipt)
 import app_paths
 folder=Path(receipt['runPath']).resolve();account=(app_paths.DATA/'source-main-instance-selection').resolve()
 if not folder.is_relative_to(account):raise ValueError('原选区缓存不属于当前账号')
 original,sha=engine.asset(req['references'][0])
 if sha!=req['referenceSha256'][0]or witnesses.pixel_sha(__import__('numpy').asarray(original.convert('RGBA')))!=proof['sourcePixelSha256']:raise ValueError('原片与原任务SHA不同')
 value,_,_=witnesses.build(source,mask,protection,evidence,proof)
 if not value['regions']:raise ValueError('没有完整可核实的源类别分歧块，不追加复核')
 return {'version':POLICY,'sourceTaskId':parent['id'],'parentDigest':digest(parent),'witnessDigest':digest(value),
  'originalMaskPixelSha256':proof['originalMaskPixelSha256'],'originalReceiptSha256':proof['originalReceiptSha256'],
  'originalGlobalPlans':2,'newGlobalPlans':0,'newLocalMasks':0,'additionalAttributionCalls':1,'additionalIndependentMaskReviews':1,
  'mainImageGenerations':0,'sourceAnalysesRepeated':0,'planningRepeated':False,'thresholdsChanged':False,'oldFailuresAndCountersPreserved':True}
def start(data,product,engine):
 if set(data)!={'productId','sourceCoreEvidenceRecovery'}or data['productId']!=product['id']or not isinstance(data['sourceCoreEvidenceRecovery'],dict)or set(data['sourceCoreEvidenceRecovery'])!={'sourceTaskId'}:raise ValueError('来源核心复核只绑定原任务，不接收手工蒙版/坐标/阈值')
 parent_id=data['sourceCoreEvidenceRecovery']['sourceTaskId'];rid=hashlib.sha256((POLICY+':'+parent_id).encode()).hexdigest()
 with engine.LOCK,closing(engine.db())as db:
  old=db.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
  if old:return json.loads(old[0])
  parent=engine.get(parent_id)
  if parent.get('productId')!=product['id']:raise ValueError('原失败不属于当前商品')
  scope=freeze(parent,engine);req=copy.deepcopy(parent['request']);req['sourceCoreEvidenceRecovery']=scope
  task={k:copy.deepcopy(parent[k])for k in('productId','productName','plannerProposal','plan','sourceDetailContract')}
  task.update(id=uuid.uuid4().hex,requestId=rid,signature=digest(req),version=POLICY,status='queued',created=time.time(),request=req,results=[],humanReviewed=False,usage='creative_candidate',skuBinding=None,
   sourceCoreOriginalFailure={'taskId':parent['id'],'error':parent['error'],'globalVisionCalls':copy.deepcopy(parent['sourceMainInstanceVision']),'receipt':copy.deepcopy(parent['sourceMainInstanceSelection'])})
  engine.save(task)
 engine.launch(task['id']);return engine.get(task['id'])
def select(task,source,kind,engine):
 state=task.get('sourceCoreEvidenceState')or{};receipt=task.get('sourceCoreReclassifiedSelection')or{}
 if state.get('phase')!='mask_independently_verified'or not receipt.get('accepted')or not receipt.get('verified')or kind!='upper':raise ValueError('新核心归属和原蒙版尚未独立通过')
 original=engine.get(task['request']['sourceCoreEvidenceRecovery']['sourceTaskId']);old=original['sourceMainInstanceSelection'];stored_source,mask,_,_,proof=witnesses.load(old)
 if proof['originalMaskPixelSha256']!=receipt.get('originalMaskPixelSha256')or witnesses.pixel_sha(__import__('numpy').asarray(source.convert('RGBA')))!=proof['sourcePixelSha256']:raise ValueError('通过后原片或原mask像素变化')
 return mask,copy.deepcopy(receipt)
def execute(task,engine):
 import automatic_garment_selection as automatic,source_main_cutout
 scope=task['request']['sourceCoreEvidenceRecovery'];parent=engine.get(scope['sourceTaskId'])
 if digest(parent)!=scope['parentDigest']or task.get('sourceCoreEvidenceState'):raise ValueError('原失败改变或复核已有意图，仅对账，不重复付费')
 source,mask,protection,evidence,proof=witnesses.load(parent['sourceMainInstanceSelection']);value,masks,montage=witnesses.build(source,mask,protection,evidence,proof)
 if digest(value)!=scope['witnessDigest']:raise ValueError('来源分歧区域不是原冻结证据')
 source_url=task['request']['references'][0];pages=[]
 for y in range(0,montage.height,1400):pages.append(engine.cache(montage.crop((0,y,montage.width,min(y+1400,montage.height))))['url'])
 task['sourceCoreWitnesses']=value;task['sourceCoreWitnessPages']=pages;task['sourceCoreEvidenceState']={'phase':'attribution_intent','attributionCalls':1,'newGlobalPlans':0};engine.save(task)
 classification=engine.json_model(ATTRIBUTION,{'subject':{'productName':task['productName'],'role':'source_garment'},'sourcePixelSha256':proof['sourcePixelSha256'],'regions':value['regions'],'imageOrder':['unmodified_full_source','numbered_source_region_diagnostic_pages'],'allRegionsRequired':True},[source_url]+pages,'independent_source_core_object_attribution')
 task['sourceCoreAttributionResponse']=classification;task['sourceCoreEvidenceState']['phase']='attribution_returned';engine.save(task)
 corrected_protection,audit=witnesses.apply_classification(value,masks,classification,mask,protection);quality=automatic._quality(mask,source,parent['sourceMainInstanceSelection']['attempts'][-1]['points'],corrected_protection,evidence)
 task['sourceCoreEvidenceAudit']=audit;task['sourceCoreNewNumericGate']=quality;engine.save(task)
 if not quality['accepted']:raise ValueError('独立非商品核实后仍未通过原数值门槛，停止，不补全局计划或降低门槛')
 task['sourceCoreEvidenceState']['phase']='independent_mask_review_intent';task['sourceCoreEvidenceState']['additionalMaskReviews']=1;engine.save(task)
 overlay=engine.cache(automatic._overlay(source,mask))['url'];instruction=automatic.REVIEW_INSTRUCTION.replace('{kind}',kind if(kind:=parent['request']['fidelityPolicy']['garmentKind'])else'upper');context={'kind':kind,'numericGate':quality,'sourceCoreAttribution':audit,'sourcePixelSha256':proof['sourcePixelSha256'],'originalMaskPixelSha256':proof['originalMaskPixelSha256'],'maskPixelsChanged':0,'subject':{'productName':task['productName'],'role':'source_garment'}}
 instruction,context=__import__('source_main_measurement_purpose').adapt(instruction,context);review=automatic._review(engine.json_model(instruction,context,[source_url,overlay],'independent_source_core_original_mask_review'));task['sourceCoreIndependentMaskReview']=review;engine.save(task)
 if review.get('accepted')is not True:raise ValueError('原蒙版的新独立核实未通过，保留全部失败，不追加分析')
 task['sourceCoreReclassifiedSelection']={'version':POLICY,'accepted':True,'verified':True,'originalMaskPixelSha256':proof['originalMaskPixelSha256'],'sourcePixelSha256':proof['sourcePixelSha256'],'originalReceiptSha256':proof['originalReceiptSha256'],'originalGlobalPlans':2,'newGlobalPlans':0,'newLocalMasks':0,'maskPixelsChanged':0,'attributionAudit':audit,'numericGate':quality,'independentReview':review,'oldFailuresAndCountersPreserved':True}
 task['sourceCoreEvidenceState']['phase']='mask_independently_verified';engine.save(task)
 shot=task['plan']['shots'][0];row=source_main_cutout.produce(task,shot,source_url,engine);task['results']=[row];engine.save(task);engine.review(task,row,source_url);engine.save(task)
 task['sourceCoreEvidenceState']['phase']='completed';task.update(status='completed'if passed(row)else'needs_revision',completed=time.time());task.pop('pending',None);engine.save(task)
