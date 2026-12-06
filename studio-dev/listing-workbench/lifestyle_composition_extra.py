"""One explicitly authorised third lifestyle attempt; original seven-task ledger."""
import copy,time
from contextlib import closing
from image_engine_suite_revision import digest,passed,ORDER
DIRECTIVE='\n[OVERRIDE ONLY THE FAILED LEAD-PHOTO FRAMING, PRESERVE COMPLETE ORIGINAL C37 TEMPLATE AND PRODUCT TRUTH]\nWithin the same original C37 visual hierarchy make the PRIMARY cardigan view substantially larger, with the actual cardigan occupying at least 20 percent of the WHOLE canvas by itself. Use a close head-to-upper-thigh lead photograph, with complete tall collar, both cuffs, plain hem and both original zip sliders clearly visible. Preserve the original stone-wall street scene, short-haired woman, original clothing colour, template navy headline, actual supporting garment views, curved composition and bottom factual detail row. Do not satisfy the area requirement by repeating small copies. Subordinate the secondary views and prevent text/decorative areas from crowding the lead garment. Do not crop source-visible garment edges, stretch it, alter structure or remove mandatory original template elements. This override supersedes the failed distant framing only.'
POLICY='explicit-one-lifestyle-composition-third-attempt-v1'
from source_main_candidate_proof import preserved_main_proof

PROFILES={
 (5,'2095034513703776257'):(
  '\n[OVERRIDE ONLY FAILED LEAD-PHOTO FRAMING; KEEP ORIGINAL C51 AND SAME SELECTED MAN]\n'
  'Keep the original woodland lifestyle template hierarchy, factual copy and meaningful turning hood/back presentation. '
  'Frame a closer head-to-just-below-coat-hem main portrait, with the actual coat alone covering at least 20 percent of the whole '
  'square. Reduce surrounding woodland and subordinate any secondary views; do not count duplicated small garments as the lead. '
  'Keep the complete hood, both plain narrow sleeve ends and full hem, source-supported center-back seam and short vent. '
  'Use the identical selected Asian man, face, short black hair and build throughout, natural turn and visible identity. '
  'Preserve the exact muted light beige-taupe faux-suede shell, gray pile hood lining and black zip/drawstrings under neutral daylight. '
  'No golden filter, darker pink shell, invented yokes/pockets/ribbed cuffs, stretched garment, clipped edge or second person.',
  'Close woodland turning hood/back portrait with complete coat and hem, actual lead garment at least 20 percent of whole canvas.'),
 (3,'2095034508465090561'):(
  '\n[OVERRIDE ONLY FAILED LEAD-PHOTO FRAMING; KEEP ORIGINAL C42 AND SAME SELECTED MAN]\n'
  'Keep the original urban hero-card and two subordinate lower photo-card hierarchy, factual copy and icons. '
  'Enlarge the PRIMARY coat itself to at least 20 percent of the whole square, independently of the supporting repeats. '
  'Use a closer head-to-just-below-the-coat-hem lead portrait with the complete hood, both sleeve ends and full hem visible. '
  'Give the lead coat more width, keep the text column narrower, and subordinate the two lower cards. Preserve neutral daylight, '
  'the original selected Asian man face, short black hair and build in EVERY panel, original street setting and actual pale '
  'beige-taupe faux-suede shell, gray hood lining, dark zipper/drawstrings and long nearly vertical rectangular welt pockets. '
  'No extra people, beard-man substitution, new trim, diagonal short pockets, bulky fleece exterior, colour shift, stretched '
  'fabric or clipped garment edge. Preserve the original template hierarchy; change only the failed distant lead framing.',
  'Closer urban head-to-just-below-coat-hem lead portrait; complete coat occupies at least 20 percent of entire canvas, two lower panels subordinate.'),
 (5,'2095034505403248641'):(DIRECTIVE,'Large primary head-to-upper-thigh cardigan view within original C37 hierarchy, complete collar/cuffs/hem, original supporting views subordinate.'),
 (3,'2015994698176430080'):(
  '\n[OVERRIDE ONLY THE FAILED LEAD-PHOTO FRAMING; PRESERVE ORIGINAL C15 TEMPLATE AND PRODUCT TRUTH]\n'
  'Keep the same single garden photograph, model on the right, and original upper-left white serif title and smaller copy. '
  'Replace the distant full-body view with a head-to-upper-thigh portrait. Frame the actual top at roughly 20 percent of the whole '
  'square by itself, with the complete neckline, both sleeves and cuffs, and full hem visible. Retain the same adult model, walking '
  'presentation, actual fabric colours and transparency, original source structure, garden setting and copy. Let the path, foliage '
  'and styling sit behind and around the product. Do not add duplicate views, panels, new claims, changed trim, stretched fabric, '
  'or extra styling objects. Do not crop any visible part of the garment. Preserve the original scene, model and display distinctions.',
  'Head-to-upper-thigh lead portrait in the original right-hand C15 garden layout, with complete cuffs, neckline and full hem.'),
}


def composition_profile(row):
    key=(row.get('index'),row.get('shot',{}).get('officialTemplate',{}).get('id'))
    if key not in PROFILES:raise ValueError('该原图位与模板没有对应的受限构图纠正方案')
    return PROFILES[key]


def freeze(task,grant,engine,jobs):
 import image_engine_gallery as gallery,image_correction_prompt as correction,image_input_contract
 if (set(grant)!={'sourceTaskId','slot','maximumTotalAttempts','confirmed','userInstruction'}
  or grant['sourceTaskId']!=task['id']or type(grant['slot'])is not int or grant['slot'] not in (3,5)
  or type(grant['maximumTotalAttempts'])is not int or grant['maximumTotalAttempts']!=3
  or grant['confirmed']is not True or not isinstance(grant['userInstruction'],str)or not 10<=len(grant['userInstruction'])<=2000):raise ValueError('须明确只追加该种草图一次、累计三次并保留原门槛')
 req=task.get('request')or{};rows=task.get('results')or[];slot=grant['slot']
 if (task.get('status')!='needs_revision'or task.get('pending')or task.get('lifestyleCompositionExtra')
  or req.get('mode')!='suite'or req.get('count')!=7 or req.get('preserveSourcePixels')
  or len(rows)!=7 or [r.get('index')for r in rows]!=list(range(7))
  or [s.get('apparelKind')for s in task.get('plan',{}).get('shots',[])]!=ORDER
  or [i for i,r in enumerate(rows)if not passed(r)]!=[slot]):raise ValueError('仅原七图唯一失败的种草图可使用此授权')
 old=rows[slot];first=[r for r in task.get('attempts',[])if r.get('index')==slot];corrections=[r for r in task.get('automaticCorrections',[])if r.get('slot')==slot]
 if (old.get('automaticAttempt')!=2 or len(first)!=1 or len(corrections)!=1
  or first[0].get('automaticAttempt',1)!=1 or old.get('references')!=first[0].get('references')
  or old.get('providerJobId')==first[0].get('providerJobId')
  or old.get('review',{}).get('semanticReview',{}).get('blocking')is not False
  or {i.get('code')for i in old.get('compositionReview',{}).get('issues',[])}!={'GARMENT_TOO_SMALL'}):raise ValueError('原两次生成、完整质检或唯一构图缺陷未核实')
 directive,_=composition_profile(old)
 for row in rows+[first[0]]:
  if row.get('productionMethod')=='verified-source-pixel-main-v1':preserved_main_proof(task,row,engine)
  elif row.get('productionMethod')!='verified-size-data-typesetting':gallery.provider_checked(row,jobs)
  if row['index']in(1,2,3,4,5):gallery.template_checked(row)
 if image_input_contract.current()['maxPromptCharacters']!=32000:raise ValueError('当前非已验证自有Codex完整输入接口')
 engine.require_codex();engine.assert_assets(task)
 prompt,policy=correction.compile_correction(first[0]['prompt']+directive,old['review'],max_chars=32000)
 return {'version':POLICY,'authorization':copy.deepcopy(grant),'slot':slot,'priorResultsDigest':digest(rows),
  'priorAttemptsDigest':digest(task.get('attempts',[])),'priorAutomaticCorrectionsDigest':digest(task.get('automaticCorrections',[])),
  'compiledPrompt':prompt,'promptFormatPolicy':policy,'oldFailuresPreserved':True,'maximumTotalAttempts':3,
  'newImageModels':1,'newIndependentImageReviews':1,'newSetPairReview':1,'thresholdsChanged':False,'furtherAutomaticRetryAllowed':False}
def resume(data,product,engine):
 import image_provider
 if set(data)!={'productId','authorizedLifestyleCompositionExtra'}or data['productId']!=product['id']:raise ValueError('额外种草纠正须绑定原商品')
 grant=data['authorizedLifestyleCompositionExtra'];task=engine.get(grant.get('sourceTaskId'))
 if task.get('productId')!=product['id']:raise ValueError('原任务不属于当前商品')
 if task.get('lifestyleCompositionExtra'):
  if task['lifestyleCompositionExtra']['authorization']!=grant:raise ValueError('原唯一授权已冻结，不能换指令重发')
  return task
 key='image-engine-'+task['id']+'-'+str(grant.get('slot'))+'-explicit-lifestyle-composition-attempt-3'
 with closing(image_provider.storage())as db:existing=db.execute('SELECT id FROM submission_attempts WHERE slot=?',(key,)).fetchall()
 if existing:raise ValueError('原额外提交已存在，仅对账，不重发')
 jobs={j['id']:j for j in image_provider.jobs()['jobs']};scope=freeze(task,grant,engine,jobs)
 task['lifestyleCompositionExtra']=scope;task.update(status='queued',error=None);engine.save(task);engine.launch(task['id']);return engine.get(task['id'])
def execute(task,engine):
 scope=task['lifestyleCompositionExtra'];slot=scope['slot']
 if(scope.get('executionStarted')or digest(task['results'])!=scope['priorResultsDigest']or digest(task.get('attempts',[]))!=scope['priorAttemptsDigest']or digest(task.get('automaticCorrections',[]))!=scope['priorAutomaticCorrectionsDigest']):raise ValueError('额外一次已开始或原回执变化，仅对账')
 scope['executionStarted']=True;old=copy.deepcopy(task['results'][slot]);old['candidateRole']='superseded_explicit_extra_attempt';task.setdefault('attempts',[]).append(old);task.setdefault('explicitCorrections',[]).append({'slot':slot,'attempt':3,'authorization':copy.deepcopy(scope['authorization']),'actualPriorReview':copy.deepcopy(old['review'])});engine.save(task)
 result=engine.paid_image(task,scope['compiledPrompt'],old['references'],scope='explicit-lifestyle-composition-attempt-3',result_index=slot)
 directive,framing=composition_profile(old)
 card=copy.deepcopy(old['shot']);card['scene']+=directive;card['camera']+=directive;card['lifestylePresentation']['framing']=framing
 result.update(automaticAttempt=3,totalAttempt=3,derivedFromFailedProviderJobId=old['providerJobId'],shot=card,explicitUserAuthorizedExtraAttempt=True)
 if old.get('templateExecution'):result['templateExecution']=copy.deepcopy(old['templateExecution'])
 task['results'][slot]=result;task['plan']['shots'][slot]=copy.deepcopy(card);engine.save(task)
 source=task['request']['references'][old['shot']['sourceIndex']]
 if task['request'].get('fidelityPolicy'):
  import image_fidelity as fidelity
  truth,_=engine.asset(source);mask,receipt=fidelity.selection(truth,task['request']['fidelityPolicy']['garmentKind']);generated,_=engine.asset(result['raw']);result_mask,result_receipt=fidelity.selection(generated,task['request']['fidelityPolicy']['garmentKind']);corrected,colour=fidelity.measure_native(truth,generated,mask,result_mask)
  native=engine.cache(corrected);from PIL import Image
  delivered=engine.cache(corrected.resize((1600,1600),Image.Resampling.LANCZOS))if result['aspectValid']else native
  result.update(rawModelOutput=result['raw'],raw=native['url'],image=delivered['url'],fidelity={'colour':colour,'sourceMask':engine.cache(mask),'resultMask':engine.cache(result_mask),'sourceSelection':receipt,'resultSelection':result_receipt});engine.save(task)
 engine.review(task,result,source);engine.save(task)
 set_module='consistent_lifestyle'if task['request'].get('lifestyleModelPolicy')=='same-model-distinct-scenes-v1'else'lifestyle_variety'
 task['lifestyleSetReview']=__import__(set_module).review_set(task,engine.json_model);engine.save(task)
 task.update(status='completed'if all(passed(r)for r in task['results'])and task['lifestyleSetReview'].get('blocking')is False else'needs_revision',completed=time.time());task.pop('pending',None);engine.save(task)
