"""One separately bounded main correction, retaining the complete original ledger."""
import copy,json,time,uuid
from contextlib import closing
from image_engine_suite_revision import digest,passed
VERSION='explicit-one-extra-single-colour-main-v1'

def freeze(grant,product,engine,gallery,jobs):
 import image_engine_extra_correction as extra
 extra.validate_grant(grant)
 base=engine.get(grant['sourceTaskId']);req=base.get('request')or{};rows=base.get('results')or[];prior=base.get('attempts')or[]
 ordinal=grant['maximumTotalAttempts']
 previous=req.get('authorizedExtraCorrection')or{}
 if ordinal>=4 and(previous.get('version')!=VERSION or previous.get('maximumTotalAttempts')!=ordinal-1
    or base.get('extraCorrectionAudit',{}).get('totalMainAttempts')!=ordinal-1
    or [x.get('attempt')for x in base.get('sourceGenerationLedger',[])]!=list(range(1,ordinal))):
  raise ValueError('第四次须明确绑定已对账的三次完整原回执，不能重置或跳过次数')
 if ordinal==5 and(not req.get('correctedMainContext')or not base.get('correctedMainContextAudit',{}).get('oldFailuresAndFourGenerationsPreserved')):
  raise ValueError('第五次仅接续已修正质检上下文、完整保留四次历史且仍有真实缺陷的原图')
 if(base.get('productId')!=product['id']or base.get('status')!='needs_revision'or base.get('pending')
    or req.get('mode')!='suite'or req.get('count')!=1 or req.get('preserveSourcePixels')
    or (ordinal==3 and 'authorizedExtraCorrection'in req)or 'automaticMainFramingRecovery'in req
    or req.get('sourceDetailPolicy')!='source-grounded-details-v1'
    or len(rows)!=1 or len(prior)!=ordinal-2 or [x.get('index')for x in rows+prior]!=[0]*(ordinal-1)
    or rows[0].get('automaticAttempt')!=ordinal-1 or [x.get('automaticAttempt',1)for x in prior]!=list(range(1,ordinal-1))
    or rows[0].get('providerJobId')==prior[0].get('providerJobId')
    or len(base.get('automaticCorrections',[]))!=1 or base['automaticCorrections'][0].get('slot')!=0
    or rows[0].get('review',{}).get('blocking')is not True or not rows[0]['review'].get('issues')
    or any(x.get('shot',{}).get('apparelKind')!='white'for x in rows+prior)
    or rows[0].get('references')!=prior[0].get('references')):
  raise ValueError('单色主图原次数、完整失败或真实同色来源不符，不能追加')
 if len({x.get('providerJobId')for x in rows+prior})!=ordinal-1:raise ValueError('历史提供方回执重复或缺失')
 engine.assert_assets(base)
 groups=gallery.variant_colours.catalog(product)
 if not 1<=len(req.get('referenceSha256',[]))<=3 or req['referenceSha256'][0]not in{sha for key in groups for sha in gallery.source_hash(product,key,groups)}:raise ValueError('真实同款颜色原图已变化')
 for row in rows+prior:gallery.provider_checked(row,jobs)
 import source_detail_contract as details
 details.assert_contract(base.get('sourceDetailContract'),req['referenceSha256'])
 from image_correction_prompt import compile_correction
 defects={'blocking':True,'identityPreserved':rows[0]['review'].get('identityPreserved'),'issues':list(dict.fromkeys(rows[0]['review']['issues']))}
 defects['issues'].append('User-authorized final correction, source evidence has priority over unsupported earlier descriptions: '+grant['userInstruction'])
 prompt,policy=compile_correction(prior[0]['prompt'],defects,max_chars=__import__('image_input_contract').current()['maxPromptCharacters'])
 recipe=copy.deepcopy(req)
 for name in('sourceAnalysisServiceRetry','reusedGeneration','reusedPlan','reusedPlates'):recipe.pop(name,None)
 recipe['nativeMainFraming']=True;recipe['nativeMainMeasurementPolicy']='original-parser-input-v1'
 if ordinal==5:
  recipe['inheritedCorrectedMainContext']=recipe.pop('correctedMainContext')
  recipe['brief']+='\n\n[CURRENT SINGLE REPAIR, USER CONTINUED AFTER FOUR RETURNED ATTEMPTS]\n'+grant['userInstruction']
  prompt=('Edit the LAST reference image only. The first references are actual same-colour product truth; '
   'the last reference is the exact current candidate to repair, not a new source or recolour target. '
   'Keep all correct garment colour, fine ribs, physical three buttons and empty buttonholes, narrow wrists, '
   'leg length, drape, neutral white background and complete safe margins unchanged. '
   'Do not reinterpret the garment or regenerate a different outfit. '+grant['userInstruction']+
   '\nActual same-colour source construction contract: '+json.dumps(base['sourceDetailContract'],ensure_ascii=False))
  if len(prompt)>__import__('image_input_contract').current()['maxPromptCharacters']:raise ValueError('实际局部修图指令超长')
  policy='source-bound-last-candidate-local-arrangement-repair-v1'
 for row in rows+prior:
  for url in(row.get('image'),row.get('raw'),row.get('rawModelOutput')):
   if url:recipe['assetSha256'][url]=engine.asset(url)[1]
 recipe['authorizedExtraCorrection']={'version':VERSION,**copy.deepcopy(grant),'baseDigest':digest(base),'compiledPrompt':prompt,'promptFormatPolicy':policy,'failedProviderJobId':rows[0]['providerJobId'],'additionalImageSubmissions':1,'newSourceAnalyses':0,'qualityThresholdsChanged':False,'furtherAutomaticCorrectionAllowed':False,'productTruthSha256':digest(gallery.product_truth(product))}
 if ordinal==5:
  recipe['authorizedExtraCorrection'].update(repairBaseUrl=rows[0]['image'],repairBaseSha256=engine.asset(rows[0]['image'])[1])
 return recipe,base

def start(data,product):
 import image_engine as engine,image_engine_gallery as gallery,image_provider,image_engine_extra_correction as extra
 grant=data['authorizedExtraCorrection'];extra.validate_grant(grant)
 with engine.LOCK,closing(engine.db())as connection:
  base=engine.get(grant['sourceTaskId'])
  if base.get('productId')!=product['id']or len(base.get('results',[]))!=1:raise ValueError('原任务商品或单图不符')
  rid=extra.request_id(product['id'],base['results'][0].get('providerJobId',''))
  old=connection.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
  if old:
   task=json.loads(old[0]);saved=task['request']['authorizedExtraCorrection']
   if any(saved.get(k)!=v for k,v in grant.items()):raise ValueError('已有唯一追加纠正，不能换指令或父任务重发')
   return task
  engine.require_codex();recipe,base=freeze(grant,product,engine,gallery,{j['id']:j for j in image_provider.jobs()['jobs']})
  task={'id':uuid.uuid4().hex,'productId':product['id'],'productName':product.get('name',''),'requestId':rid,'signature':digest(recipe),'version':VERSION,'status':'queued','created':time.time(),'request':recipe,'results':[],'humanReviewed':False,'usage':'creative_candidate','skuBinding':None,'sourceDetailContract':copy.deepcopy(base['sourceDetailContract'])}
  engine.save(task)
 engine.launch(task['id']);return engine.get(task['id'])

def execute(task,engine):
 scope=task['request']['authorizedExtraCorrection'];base=engine.get(scope['sourceTaskId'])
 if digest(base)!=scope['baseDigest']or task.get('extraCorrectionSubmitConsumed'):raise ValueError('原回执变化或追加提交已开始，只能对账')
 task.update(plan=copy.deepcopy(base['plan']),results=copy.deepcopy(base['results']),attempts=copy.deepcopy(base['attempts']),automaticCorrections=copy.deepcopy(base['automaticCorrections']),sourceAnalysisAttemptHistory=copy.deepcopy(base.get('sourceAnalysisAttemptHistory',[])),extraCorrectionSubmitConsumed=True)
 old=copy.deepcopy(task['results'][0]);task['attempts'].append(old)
 ordinal=scope['maximumTotalAttempts']
 task['explicitCorrections']=copy.deepcopy(base.get('explicitCorrections',[]))+[{'slot':0,'attempt':ordinal,'authorization':copy.deepcopy(scope),'actualPriorReview':copy.deepcopy(old['review'])}];engine.save(task)
 refs=old['references']+([scope['repairBaseUrl']]if ordinal==5 else[])
 result=engine.paid_image(task,scope['compiledPrompt'],refs,scope='explicit-user-authorized-attempt-'+str(ordinal),result_index=0)
 result.update(automaticAttempt=ordinal,totalAttempt=ordinal,derivedFromFailedProviderJobId=old['providerJobId'],shot=copy.deepcopy(old['shot']),explicitUserAuthorizedExtraAttempt=True)
 if ordinal==5:result['shot']['scene']=scope['userInstruction']
 task['results'][0]=result;engine.save(task)
 from image_main_framing import apply
 apply(result,engine,task['request']['fidelityPolicy']['garmentKind'],native_input=True);engine.save(task)
 engine.review(task,result,task['request']['references'][old['shot']['sourceIndex']]);engine.save(task)
 task['extraCorrectionAudit']={'imageSubmissions':1,'totalMainAttempts':ordinal,'newSourceAnalyses':0,'oldFailuresPreserved':True,'originalAutomaticCorrectionsUnchanged':True,'furtherRetryAllowed':False,'manualRetouch':0,'qualityThresholdsChanged':False}
 task['sourceGenerationLedger']=[{'providerJobId':x['providerJobId'],'attempt':i+1}for i,x in enumerate(task['attempts']+[result])]
 task.update(status='completed'if passed(result)else'needs_revision',completed=time.time());task.pop('pending',None);engine.save(task)
