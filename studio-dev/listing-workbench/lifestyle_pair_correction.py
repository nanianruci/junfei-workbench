"""Use only unused original per-slot corrections for actual pairwise defects."""
import copy,re,time
from contextlib import closing
from image_engine_suite_revision import digest,passed

FIELD='lifestylePairCorrection'
ENTRY='correctLifestylePairDifferences'
DIRECTIVES={
 3:'Correct the actual repeated frontal stance, crop and bag placement against the studio image. Keep the assigned C15 original artwork and garden setting, but depict a clear three-quarter walking stride along the garden path, with one boot forward and the bag held slightly behind the hip. Preserve the complete actual waistband and hem, true diagonal front seam, smooth black finish and SAME source woman. Keep neck-down crop; never invent a face. Do not change the official typography hierarchy or product facts.',
 4:'Correct the actual duplicated flowering-garden scene. Keep the assigned C23 original artwork grouping, subject-right/text-left hierarchy and actual same-source woman, but use a clearly architectural URBAN CAFE INTERIOR with stone walls, window and cafe table. No flowers, garden, foliage or outdoor courtyard. Preserve a distinct slight side-on standing presentation and complete skirt, source-visible diagonal seams and smooth black colour. Keep the source neck-down crop and original template text; no new face or extra person.'}

def slots(task):
    rows=task.get('results')or[];review=task.get('lifestyleSetReview')or{}
    if (task.get('status')!='needs_revision'or task.get('pending')or len(rows)!=7
            or task.get(FIELD)or task['request'].get('lifestyleModelPolicy')!='same-model-distinct-scenes-v1'
            or any(not passed(row)for row in rows[:6])or review.get('blocking')is not True):
        raise ValueError('仅接续完整七图的真实整组场景/展示差异问题')
    pairs={(r.get('left'),r.get('right')):r for r in review.get('pairs',[])}
    if (set(pairs)!={(3,4),(3,5),(4,5)}or any(r.get('modelSame')is not True for r in pairs.values())
            or pairs[(3,4)].get('presentationDistinct')is not True
            or pairs[(3,5)].get('sceneDistinct')is not True
            or any(pairs[(4,5)].get(k)is not True for k in ('sceneDistinct','presentationDistinct'))):
        raise ValueError('整组存在其他身份或场景问题，不追加未核实纠正')
    targets=sorted(([4]if pairs[(3,4)].get('sceneDistinct')is False else[])+([3]if pairs[(3,5)].get('presentationDistinct')is False else[]))
    if not targets:raise ValueError('并非已核实的场景3/4或展示3/5冲突')
    for slot in targets:
        row=rows[slot]
        if (row.get('automaticAttempt',1)!=1 or not row.get('providerJobId')or not row.get('prompt')
                or not row.get('references')or not row.get('shot',{}).get('officialTemplate')
                or any(r.get('slot')==slot for r in task.get('automaticCorrections',[]))
                or any(r.get('index')==slot for r in task.get('attempts',[]))):
            raise ValueError('指定图位没有原一次自动纠正额度，不追加第三次')
    return targets

def start(data,product,engine):
    if set(data)!={'productId',ENTRY}or data['productId']!=product['id']or not re.fullmatch('[a-f0-9]{32}',str(data[ENTRY])):raise ValueError('须绑定当前商品原七图')
    with engine.LOCK:
        task=engine.get(data[ENTRY])
        if task['productId']!=product['id']:raise ValueError('原任务不属于当前商品')
        if task.get(FIELD):return task
        if task['id']in engine.ACTIVE:raise ValueError('原任务仍在执行，只查原ID')
        targets=slots(task);engine.assert_assets(task)
        import image_provider,image_engine_gallery as gallery
        with closing(image_provider.storage())as db:
            journal=list(db.execute('select slot,state from submission_attempts where product_id=? and slot like ?',
                (product['id'],'image-engine-'+task['id']+'-%')))
        if not journal or any(state!='recorded'for _,state in journal):raise ValueError('原图片回执尚有未知，不能接续')
        jobs={j['id']:j for j in image_provider.jobs()['jobs']};compiled={}
        from image_correction_prompt import compile_correction
        for slot in targets:
            row=task['results'][slot];gallery.provider_checked(row,jobs);gallery.template_checked(row)
            # Real aggregate findings are correction reasons, never a fabricated
            # per-image independent QA result. Preserve the passed row verbatim.
            reasons={'blocking':True,'identityPreserved':True,'issues':[DIRECTIVES[slot]]}
            prompt,policy=compile_correction(row['prompt'],reasons,max_chars=__import__('image_input_contract').current()['maxPromptCharacters'])
            compiled[str(slot)]={'prompt':prompt,'policy':policy,'references':copy.deepcopy(row['references'])}
        engine.require_codex()
        task[FIELD]={'phase':'queued','slots':targets,'compiled':compiled,'priorResultsDigest':digest(task['results']),
            'originalResults':copy.deepcopy(task['results']),'originalSetReview':copy.deepcopy(task['lifestyleSetReview']),
            'originalAutomaticCorrections':copy.deepcopy(task.get('automaticCorrections',[])),
            'originalAttempts':copy.deepcopy(task.get('attempts',[])),
            'maximumTotalAttemptsPerTargetSlot':2,'maximumNewImagesPerTargetSlot':1,'thresholdsChanged':False,'intents':{}}
        task['status']='queued';engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def execute(task,engine):
    scope=task[FIELD]
    if scope['phase']!='queued'or digest(task['results'])!=scope['priorResultsDigest']:raise ValueError('整组纠正已开始或原图改变，只能对账')
    scope['phase']='generating';engine.save(task)
    for slot in scope['slots']:
        old=copy.deepcopy(task['results'][slot]);wire=scope['compiled'][str(slot)]
        scope['intents'][str(slot)]={'at':time.time(),'originalAttempt':1,'newAttempt':2};engine.save(task)
        row=engine.paid_image(task,wire['prompt'],wire['references'],scope='automatic-quality-correction-1',result_index=slot)
        row.update(shot=copy.deepcopy(old['shot']),automaticAttempt=2,derivedFromFailedProviderJobId=old['providerJobId'],templateExecution=copy.deepcopy(old['templateExecution']))
        old['candidateRole']='superseded_actual_pairwise_failure_correction';task.setdefault('attempts',[]).append(old)
        task.setdefault('automaticCorrections',[]).append({'slot':slot,'reason':{'scope':'actual_pairwise_review','priorSetReview':copy.deepcopy(scope['originalSetReview']),'directive':DIRECTIVES[slot]},'maximumRetries':1,'sourceReferencesUnchanged':True,'promptFormatPolicy':wire['policy']})
        task['results'][slot]=row;task['status']='reviewing';engine.save(task)
        source=task['request']['references'][row['shot']['sourceIndex']]
        engine.review(task,row,source);engine.save(task)
    task['lifestyleSetReview']=__import__('consistent_lifestyle').review_set(task,engine.json_model)
    retained=[i for i in range(7)if i not in scope['slots']]
    if any(task['results'][i]!=scope['originalResults'][i]for i in retained):raise ValueError('整组纠正改动了非目标图片')
    scope.update(phase='completed',completed=time.time(),retainedSlots=retained)
    task.update(status='completed'if all(map(passed,task['results']))and task['lifestyleSetReview'].get('blocking')is False else'needs_revision',completed=time.time());engine.save(task)
