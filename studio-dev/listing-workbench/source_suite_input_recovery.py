"""Resume an unsent suite slot; recompute only a proven source-mask counting bug."""
import copy,json
from image_engine_suite_revision import digest

def reconstruct(task,engine):
 import apparel_suite,image_engine_prompts as prompts,source_detail_contract as details,source_pattern_anchor
 req=task['request'];plan=apparel_suite.normalize_plan(copy.deepcopy(task['plan']),req['apparelSuite']);shot=plan['shots'][1]
 anchor=shot.get('constructionAnchor')
 if not anchor:raise ValueError('原未提交图位缺少已保存真实结构参考')
 truth=engine.asset(req['references'][shot['sourceIndex']])[0]
 if req.get('sourcePatternAnchor')and shot['layout']=='detail':pixels,box,_=source_pattern_anchor.extract(truth,shot)
 else:
  import image_fidelity
  mask,_=image_fidelity.selection(truth,req['fidelityPolicy']['garmentKind']);pixels,box=image_fidelity.construction_anchor(truth,mask)
 saved,sha=engine.asset(anchor['url'])
 if sha!=anchor['sha256']or saved.size!=pixels.size or saved.convert('RGBA').tobytes()!=pixels.convert('RGBA').tobytes():raise ValueError('原真实结构参考像素变化')
 records=apparel_suite.render_references(req['apparelSuite'],shot,construction_anchor=anchor);shot['apparelReferenceRoles']=records;refs=[r['url']for r in records]
 prompt=prompts.compile_shot(plan,shot,req['brief'],no_text=req['noText'])+details.prompt(task['sourceDetailContract'])
 extras=[r for r in req['apparelSuite']['references']if r['sameProduct']and r['role']in('primary','same_sku','detail')and r['url']not in refs]
 for extra in extras:
  refs.append(extra['url']);shot['apparelReferenceRoles'].append({**extra,'referenceImageIndex':len(refs),'purpose':'additional actual same-product structure truth; not layout or a second panel'})
 if extras:prompt+='\n[ADDITIONAL ACTUAL PRODUCT REFERENCES] '+json.dumps(shot['apparelReferenceRoles'][-len(extras):],ensure_ascii=False)
 return prompt,refs,shot['officialTemplate']

def recheck_main(task,engine):
 import image_composition,image_provider,source_main_measurement as measured,source_detail_contract as details
 old=task['results'][0];review=old.get('review')or{};semantic=review.get('semanticReview')or{};before=old.get('compositionReview')or{}
 if(old.get('index')!=0 or old.get('productionMethod')!='verified-source-pixel-main-v1'or old.get('providerJobId')is not None
  or review.get('blocking')is not True or before.get('policy')!='product-composition-v9-verified-source-pixel-geometry'
  or {r.get('code')for r in before.get('issues',[])}!={'GARMENT_TOO_SMALL'}
  or semantic.get('blocking')is not False or semantic.get('identityPreserved')is not True or semantic.get('issues')!=[]
  or any(semantic.get(k)is not True for k in details.FLAGS)
  or review.get('issues')!=['Technical composition gate: '+r['message']for r in before['issues']]):raise ValueError('仅可重算已独立通过、唯原已核实mask最大单片统计偏小的主图')
 measured.verify(old['sourcePixelMainProof'],engine)
 raw=image_provider.local_image(old['image']);report=image_composition.check(raw,slot=0,product={'name':task['productName']},native_input=True)
 if(report.get('policy')!='product-composition-v10-verified-owned-source-union'or report.get('pass')is not True
  or report.get('sha256')!=before.get('sha256')or report.get('garment',{}).get('coverageAggregation')!='all_independently_owned_verified_source_pixels_v1'):raise ValueError('相同主图按全部已核实衣料像素重算仍未通过原门禁')
 row=copy.deepcopy(old);row['review']=copy.deepcopy(semantic);row['compositionReview']=report
 proof={'method':'recompute_all_independently_owned_source_mask_components','oldComposition':copy.deepcopy(before),'newComposition':report,
  'originalSemanticReviewUnchanged':True,'imageBytesUnchanged':True,'newModelReviewCalls':0,'qualityThresholdsChanged':False}
 row['technicalCompositionRecheck']=proof
 return row,proof

def freeze(task,product_id,engine,attempts):
 import render_prompt_format as wire,source_detail_contract as details,image_input_contract
 req=task.get('request')or{}
 if(task.get('productId')!=product_id or task.get('status')!='failed'or task.get('error')!=wire.ERROR
  or task.get('pending')or attempts or task.get('attempts')or task.get('automaticCorrections')or task.get('localSourcePromptFormatRecovery')
  or req.get('count')!=7 or len(task.get('results',[]))!=1 or len(task.get('plan',{}).get('shots',[]))!=7
  or not req.get('sourceMainMeasurementOwnershipRecovery')or req.get('sourceDetailPolicy')!=details.POLICY):raise ValueError('没有证明是原完整七图第二图的首次提交前长度故障')
 engine.assert_assets(task);details.assert_contract(task['sourceDetailContract'],req['referenceSha256']);config=engine.require_codex();limits=image_input_contract.limits('openai',config['model'],config)
 if limits['maxPromptCharacters']!=32000:raise ValueError('当前同账号模型不支持已核对的Codex GPT Image输入协议')
 prompt,refs,template=reconstruct(task,engine)
 if not 12000<len(prompt)<=32000 or len(refs)>limits['maxReferences']:raise ValueError('原完整模板渲染不能在真实接口上限内提交')
 compiled,receipt=wire.compile_prompt(prompt,req['brief'],template['prompt'],max_chars=limits['maxPromptCharacters'])
 row,recheck=recheck_main(task,engine)
 return {'slot':1,'originalError':task['error'],'originalStatus':task['status'],'originalTaskDigest':digest(task),
  'originalPending':{'references':refs,'prompt':prompt,'origin':'reconstructed_saved_original_suite_slot1_before_provider'},
  'originalPendingWasAbsent':True,'reconstructedFromSavedPlan':True,'compiledPrompt':compiled,'formatReceipt':receipt,
  'providerInputContract':limits,'updatedPriorResults':[row],'technicalMainRecheck':recheck,
  'priorResultsDigest':digest([row]),'priorAttemptsDigest':digest(task.get('attempts',[])),
  'priorCorrectionsDigest':digest(task.get('automaticCorrections',[])),'imageSubmissionProvenAbsent':True,'retryCountersReset':False}
