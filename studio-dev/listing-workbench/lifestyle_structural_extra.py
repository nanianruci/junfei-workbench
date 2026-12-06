"""One explicit third edit of a returned C23 coat's incorrect rear vent.

Keep the original two-attempt ledger. The existing artwork is editing context,
never garment truth. No automatic retry or inherited pass follows this edit.
"""
import copy,json,time
from contextlib import closing
from image_engine_suite_revision import digest,passed

TEMPLATE='2039997667505086464'
FIELD='authorizedLifestyleStructuralEdit'
COLOUR_FIELD='authorizedLifestyleColourEdit'
COLOUR_TEMPLATE='2015994698176430080'

def validate(task,grant,kind='structure'):
    rows=task.get('results',[]);old=rows[0]if len(rows)==1 else{};review=old.get('review')or{}
    prior=task.get('attempts',[]);corrections=task.get('automaticCorrections',[])
    if(set(grant)!={'sourceTaskId','confirmed','maximumTotalAttempts','userInstruction'}or grant['sourceTaskId']!=task['id']
       or grant['confirmed']is not True or type(grant['maximumTotalAttempts'])is not int or grant['maximumTotalAttempts']!=3
       or not isinstance(grant['userInstruction'],str)or not 10<=len(grant['userInstruction'])<=2000
       or task['status']!='needs_revision'or task.get('pending')or task['request'].get('count')!=1
       or task['request'].get('sourceDetailPolicy')!='source-grounded-details-v1'or old.get('index')!=0
       or old.get('automaticAttempt')!=2 or len(prior)!=1 or prior[0].get('automaticAttempt',1)!=1
       or len(corrections)!=1 or corrections[0].get('slot')!=0 or old.get('derivedFromFailedProviderJobId')!=prior[0].get('providerJobId')
       or kind not in ('structure','colour')
       or old.get('shot',{}).get('apparelKind')!='ins'or old['shot'].get('officialTemplate',{}).get('id')!=(TEMPLATE if kind=='structure'else COLOUR_TEMPLATE)
       or review.get('blocking')is not True or review.get('sourceStructureMatched'if kind=='structure'else'sourceColourMatched')is not False
       or any(review.get(k)is not True for k in ('identityPreserved','modelConsistencyPreserved','sourceColourMatched'if kind=='structure'else'sourceStructureMatched','patternPlacementMatched','templateFollowed'))
       or not any(('vent'if kind=='structure'else'coat shell')in text.lower()and 'source'in text.lower()for text in review.get('issues',[]))
       or old.get('compositionReview',{}).get('pass')is not True):
        raise ValueError('仅对同模特C23已返回两次、唯一后开衩结构失败追加一次明确编辑')

def start(data,product,engine):
    import image_provider,image_engine_gallery as gallery,source_detail_contract as details,image_correction_prompt,image_input_contract
    field=COLOUR_FIELD if COLOUR_FIELD in data else FIELD;kind='colour'if field==COLOUR_FIELD else'structure'
    if set(data)!={'productId',field}or data['productId']!=product['id']or not isinstance(data[field],dict):raise ValueError('须绑定原场景及一次明确编辑')
    grant=data[field]
    with engine.LOCK:
        task=engine.get(grant.get('sourceTaskId',''))
        if task['productId']!=product['id']:raise ValueError('原场景不属于当前商品')
        if task.get('lifestyleStructuralExtra'):
            if task['lifestyleStructuralExtra']['grant']!=grant or task['lifestyleStructuralExtra'].get('kind','structure')!=kind:raise ValueError('原唯一编辑意图不能改变')
            return task
        if task['id']in engine.ACTIVE:raise ValueError('原图仍在执行')
        validate(task,grant,kind);engine.assert_assets(task);details.assert_contract(task['sourceDetailContract'],task['request']['referenceSha256'])
        jobs={j['id']:j for j in image_provider.jobs()['jobs']};old=task['results'][0];first=task['attempts'][0];slot='image-engine-'+task['id']+'-0'
        for row in [first,old]:gallery.provider_checked(row,jobs)
        with closing(image_provider.storage())as db:records=db.execute('SELECT slot,state,body FROM submission_attempts WHERE product_id=? AND slot LIKE ?',(product['id'],slot+'%')).fetchall()
        expected={slot:first['providerJobId'],slot+'-automatic-quality-correction-1':old['providerJobId']}
        if len(records)!=2 or any(state!='recorded'or json.loads(body).get('externalId')!=expected.get(name)for name,state,body in records):raise ValueError('原两次生成未完整对账或已有其他/未知请求')
        refs=old['references']+[old['image']]
        directive=('\n[ONE LOCAL STRUCTURAL EDIT; CURRENT FINISHED ARTWORK IS THE LAST REFERENCE]\n'
          'Edit the LAST reference artwork, retaining its exact full canvas, same selected man, pose, face, hair, garden, '
          'C23 text/icon layout, large coat scale, already-correct pale-gray plush hood interior, neutral beige-taupe shell, '
          'sleeve ends and full hem. Correct ONLY the erroneous long rear opening: close the excess split UP THE BACK so '
          'the center-back seam stays sewn down almost to the bottom hem. Leave only the SHORT NARROW opening right at '
          'the hem, exactly as the actual flat-lay BACK source photograph shows. Do not leave a vent starting a third of '
          'the way up the coat. Do not shorten the coat, remove the true small vent, add a yoke, recolour the hood or '
          'redesign seams. Earlier real supplier photographs establish garment truth; the last artwork establishes '
          'editing placement only and its long vent is explicitly wrong. Preserve all unrelated content and typography.')
        if kind=='colour':
            measured=old.get('fidelity',{}).get('colour',{});source_lab=measured.get('sourceLab');before_lab=measured.get('beforeLab')
            if any(not isinstance(v,list)or len(v)!=3 or any(type(n)not in (int,float)for n in v)for v in (source_lab,before_lab)):
                raise ValueError('同色编辑缺少原片和当前成图的真实Lab测量')
            directive=('\n[ONE SAME-COLOUR LIGHTING EDIT; CURRENT FINISHED ARTWORK IS LAST REFERENCE]\n'
              'Edit the LAST reference artwork, not a new scene. Preserve the exact selected man/face/hair, walking pose, '
              'C15 garden, layout/copy, prominent coat scale, complete hem/wrist/hood edges and ALREADY-CORRECT '
              'pocket geometry. Correct ONLY the coat shell colour to match the ACTUAL PRIMARY SUPPLIER '
              'photograph and its measured colour, retaining natural local texture/shadows under neutral daylight. '
              'Do not import the current failed shell colour. Avoid colour spill or washout. '
              'Actual source median Lab='+json.dumps(source_lab)+'; current failed garment median Lab='+json.dumps(before_lab)+'. '
              'Source appearance description='+json.dumps(task['sourceDetailContract']['appearance'],ensure_ascii=False)+'. '
              'These are colour references, not a request to flatten texture. Keep the ALREADY-CORRECT hood lining '
              'surface and colour unchanged; edit the exterior shell only. Keep skin, hair, '
              'underlayer, trousers, greenery, typography and all non-shell content unchanged. No new parts, pocket '
              'tilt, seams, cuff band, changed posture or invented claims. Actual supplier photographs are garment '
              'truth; the last artwork supplies editing placement only and its current shell colour is wrong.')
        prompt,policy=image_correction_prompt.compile_correction(first['prompt']+details.prompt(task['sourceDetailContract'])+directive,old['review'],max_chars=image_input_contract.current()['maxPromptCharacters'])
        engine.require_codex();task['lifestyleStructuralExtra']={'kind':kind,'grant':copy.deepcopy(grant),'phase':'queued','originalResultsDigest':digest(task['results']),
            'originalAttemptsDigest':digest(task['attempts']),'originalCorrectionsDigest':digest(task['automaticCorrections']),
            'editBaseUrl':old['image'],'editBaseSha256':engine.asset(old['image'])[1],'prompt':prompt,'references':refs,'promptFormatPolicy':policy,
            'originalGenerationCount':2,'newImageGenerationsAllowed':1,'maximumTotalGenerations':3,'furtherAutomaticRetryAllowed':False,
            'qualityThresholdsChanged':False,'actualSupplierSourcesUnchanged':True}
        task['status']='queued';engine.save(task);engine.launch(task['id']);return task

def execute(task,engine):
    scope=task['lifestyleStructuralExtra']
    if(scope['phase']!='queued'or digest(task['results'])!=scope['originalResultsDigest']or digest(task['attempts'])!=scope['originalAttemptsDigest']
       or digest(task['automaticCorrections'])!=scope['originalCorrectionsDigest']or engine.asset(scope['editBaseUrl'])[1]!=scope['editBaseSha256']):raise ValueError('原明确编辑已开始或已返回记录改变，只能对账')
    old=copy.deepcopy(task['results'][0]);scope['phase']='edit_intent';task.setdefault('attempts',[]).append({**old,'candidateRole':'superseded_explicit_structural_edit'})
    task.setdefault('explicitCorrections',[]).append({'slot':0,'attempt':3,'kind':scope.get('kind','structure'),'grant':copy.deepcopy(scope['grant']),'reason':copy.deepcopy(old['review'])});engine.save(task)
    operation='explicit-colour-edit-attempt-3'if scope.get('kind')=='colour'else'explicit-structural-edit-attempt-3'
    row=engine.paid_image(task,scope['prompt'],scope['references'],scope=operation,result_index=0)
    row.update(automaticAttempt=3,totalAttempt=3,explicitUserAuthorizedExtraAttempt=True,derivedFromFailedProviderJobId=old['providerJobId'],shot=copy.deepcopy(old['shot']),templateExecution=copy.deepcopy(old['templateExecution']))
    task['results'][0]=row;engine.save(task);engine.review(task,row,task['request']['references'][row['shot']['sourceIndex']]);engine.save(task)
    scope.update(phase='completed',completed=time.time());task.update(status='completed'if passed(row)else'needs_revision',completed=time.time());task.pop('pending',None);engine.save(task)
