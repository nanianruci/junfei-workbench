"""One native-output/size-compiler recovery, preserving all old retry counts.

No failed history is rewritten. Already exhausted slots cannot submit another
image. New native QA and set QA must pass; native output is never a quality pass.
"""
import copy,hashlib,json,time

def freeze(parent,recipe,product_id,asset):
    previous=parent.get('request')or{}
    if (parent.get('productId')!=product_id or parent.get('status')!='needs_revision'
        or parent.get('pending') or parent.get('postprocessRecoveryFrom') or len(parent.get('results',[]))!=7
        or previous.get('mode')!='suite' or previous.get('preserveSourcePixels')):
        raise ValueError('只能接续已完整返回的七图本地后处理故障，未知任务不接续')
    fields=('mode','brief','count','noText','referenceSha256','apparelSuite','officialTemplates','templateExecutionPolicy')
    def identity(value):
        if isinstance(value,list):return [identity(v)for v in value]
        if isinstance(value,dict):return {k:identity(v)for k,v in value.items()if k!='url'}
        return value
    if any(identity(recipe.get(k))!=identity(previous.get(k))for k in fields):raise ValueError('原模板、策划事实或输入已变化')
    rows=parent['results']
    if [r.get('index')for r in rows]!=list(range(7)):raise ValueError('原图位不完整')
    native_slots=[]
    for row in rows:
        if row.get('review',{}).get('blocking')is not True:continue
        if row['index']==6 and row.get('productionMethod')=='verified-size-data-typesetting':continue
        if ((row.get('fidelity')or{}).get('colour',{}).get('method')!='source_measured_Lab_offset_keep_local_light_contrast'
            or not row.get('rawModelOutput')or row['rawModelOutput']==row.get('raw')):
            raise ValueError('失败图不是明确的本地校色故障，不能以本入口重置生图次数')
        if asset(row['rawModelOutput'])[1]!=row.get('rawSha256'):raise ValueError('原模型回执文件SHA已改变')
        native_slots.append(row['index'])
    if not native_slots:raise ValueError('没有可核对的本地校色故障')
    if rows[0].get('review',{}).get('blocking')is not False:raise ValueError('尺码预览缺少过检白底图')
    return {'parentTaskId':parent['id'],'nativeSlots':native_slots,'parentContentSha256':
        hashlib.sha256(json.dumps(parent,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),
        'paidImageRetriesReset':False,'qualityThresholdsChanged':False}

def execute(task,parent):
    import image_engine as engine
    import image_fidelity as fidelity
    import shared_size_chart
    from PIL import Image
    req=task['request'];scope=req['postprocessRecovery'];source=req['references'][0]
    if hashlib.sha256(json.dumps(parent,sort_keys=True,ensure_ascii=False).encode()).hexdigest()!=scope['parentContentSha256']:
        raise ValueError('原任务回执已变化，停止接续')
    task.update(plan=copy.deepcopy(parent['plan']),results=copy.deepcopy(parent['results']),
        attempts=copy.deepcopy(parent.get('attempts',[])),automaticCorrections=copy.deepcopy(parent.get('automaticCorrections',[])),
        postprocessRecoveryFrom=parent['id'],status='reviewing')
    for row in task['results']:row['reusedFromTaskId']=parent['id']
    engine.save(task)
    for slot in scope['nativeSlots']:
        row=task['results'][slot];task.setdefault('postprocessAttempts',[]).append(copy.deepcopy(row))
        native,sha=engine.asset(row['rawModelOutput']);original=copy.deepcopy(row['review'])
        row.update(raw=row['rawModelOutput'],image=engine.cache(native.resize((1600,1600),Image.Resampling.LANCZOS))['url'],
            fidelity={'nativePixelsRetained':True,'colourCorrectionApplied':False,'localPostprocessRecovery':True,
                'nativeSha256':sha,'previousFidelity':copy.deepcopy(row.get('fidelity')),'reviewRequired':True},
            previousBlockedReview=original)
        engine.save(task);engine.review(task,row,source);engine.save(task)
        # No new image even if this slot's one correction was already exhausted.
    slot=6;previous=copy.deepcopy(task['results'][slot]);chart=req['apparelSuite']['sizeChart']
    preview=task['results'][0];picture,sha=engine.asset(preview['image'])
    card=copy.deepcopy(task['plan']['shots'][slot]);shared_size_chart.apply_layout(card,chart)
    task['plan']['shots'][slot]=card
    row=shared_size_chart.render_candidate(chart,picture,slot,engine.cache)
    row.update(shot=card,renderPreview={'sourceTaskId':parent['id'],'sourceResultIndex':0,'url':preview['image'],'sha256':sha,'reviewVerified':True},
        reusedFromTaskId=parent['id'],previousBlockedReview=previous.get('review'))
    task.setdefault('postprocessAttempts',[]).append(previous);task['results'][slot]=row
    engine.save(task);engine.review(task,row,source);engine.save(task)
    # A group may reveal a defect missed by a single-image review. Recheck the
    # actual group findings once; an actual remaining image correction is still
    # subject to the original per-slot allowance and original reference order.
    prior=parent.get('lifestyleSetReview')or{}
    if prior.get('blocking')is True:
        for row in list(task['results']):
            if row.get('shot',{}).get('apparelKind')!='ins':continue
            row['priorSetFindings']=copy.deepcopy(prior)
            engine.review(task,row,source);engine.save(task)
            if row.get('review',{}).get('blocking')is True:
                truth,_=engine.asset(source);mask,receipt=fidelity.selection(truth,req['fidelityPolicy']['garmentKind'])
                engine.automatic_image_correction(task,row,row['prompt'],row['references'],source,fidelity_source=(truth,mask,receipt))
                task['results'].sort(key=lambda row:row['index']);engine.save(task)
    from lifestyle_variety import review_set
    task['lifestyleSetReview']=review_set(task,engine.json_model);engine.save(task)
    blocking=task['lifestyleSetReview'].get('blocking')or any(r.get('review',{}).get('blocking')is not False
        or r.get('review',{}).get('identityPreserved')is not True or r.get('aspectValid')is not True for r in task['results'])
    task.update(status='needs_revision'if blocking else'completed',completed=time.time());task.pop('pending',None);engine.save(task)
