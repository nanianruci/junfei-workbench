"""Explicit user commercial tolerances, backed by fresh byte-bound visual reviews.

Historical strict reviews stay unchanged. Approximate layout/crops and mask
edges are warnings; wrong merchandise, colour, wearer, text or sizes still fail.
"""
import copy,hashlib,io,json,sqlite3,time
from contextlib import closing
from pathlib import Path
from PIL import Image
import app_paths
from image_engine_suite_revision import digest,passed
POLICY='user-commercial-image-review-v1'
METHOD='commercially-reviewed-original-photo-v1'
FIELD='commercialImageReviewResume'
ENTRY='reviewImagesForCommercialUse'
STATEMENT='图片检查 差不多就行。不要这么严格'
RULE=''' USER-AUTHORIZED CURRENT ACCEPTANCE STANDARD: commercially usable product images.
This supersedes older pixel-perfect, exact-spacing and complete-edge aims for minor defects.
Require the recognizable correct product, reasonable actual source colour and material,
no serious missing/added garment part or distortion, legible correct public text and real
size values, and the same recognizable source-visible wearer. Main backgrounds must be
suitable for a product main photo. A small collar-edge crop, modest source-resolution
limitation, minor edge/mask artifacts, approximate template spacing or small natural
pose/perspective differences are WARNINGS, not blocking defects. Masks are internal
measurement aids, not delivered edits: do not reject a good photograph for mask perfection.
TemplateFollowed means recognizable assigned photo/text hierarchy, not exact geometry.
Source fidelity means commercially consistent actual merchandise, not pixel identity
for generated lifestyle artwork. Do not approve wrong colour, wrong item/model, seriously
cut-off merchandise, unreadable/incorrect numbers or misleading text. In addition to the
normal review schema return commerciallyUsable:bool, subjectClear:bool,
noMaterialProductError:bool, readableCorrectInformation:bool. Evaluate charts as information
subjects. Explain minor accepted defects in warnings. Do not overwrite or call an earlier
strict failed review passed. No human review is claimed.'''


def authorization(product_id):
    path=app_paths.DATA/'continuous-production-controller.json'
    if not path.exists():return None
    c=json.loads(path.read_text('utf-8-sig'));p=c.get('imageReviewPolicy')or{}
    if not(c.get('enabled')and p.get('version')==POLICY and p.get('enabled')is True
        and p.get('source')=='user_message'and p.get('statement')==STATEMENT and p.get('accountId')==1):return None
    backlog=Path(c['batchCheckpoint']).parent/'backlog-with-original-jobs.json'
    if product_id not in {x['id']for x in json.loads(backlog.read_text('utf-8-sig'))}:return None
    return {**copy.deepcopy(p),'productId':product_id}


def policy(task):
    value=(task.get(FIELD)or{}).get('policy')or task.get('request',{}).get('commercialImageReviewPolicy')or{}
    return value if (value.get('version')==POLICY and value.get('enabled')is True
        and value.get('source')=='user_message'and value.get('statement')==STATEMENT
        and value.get('accountId')==1 and value.get('productId')==task.get('productId'))else None


def freeze(data,product,engine):
    with closing(engine.db())as db:row=db.execute('select body from tasks where request_id=?',(data.get('requestId'),)).fetchone()
    if row:return json.loads(row[0]).get('request',{}).get('commercialImageReviewPolicy')
    return authorization(product['id'])


def accepted(review):
    return(isinstance(review,dict)and review.get('blocking')is False and review.get('identityPreserved')is True
        and all(review.get(k)is True for k in('commerciallyUsable','subjectClear','noMaterialProductError','readableCorrectInformation'))
        and isinstance(review.get('issues'),list)and not review['issues'])


def role(result):
    kind=result.get('shot',{}).get('apparelKind')
    return'main'if kind=='white'else'size_chart'if kind=='size'else'detail'if kind=='seller'else'supporting'


def storage():
    db=sqlite3.connect(app_paths.DATA/'commercial-image-reviews.sqlite3',timeout=20)
    db.execute('create table if not exists reviews(sha text,product_id text,role text,body text,primary key(sha,product_id,role))')
    db.execute('create table if not exists review_history(digest text primary key,body text)');return db


def attach(task,result):
    import image_provider
    raw=image_provider.local_image(result['image']);sha=hashlib.sha256(raw).hexdigest();p=policy(task)
    if not p:raise ValueError('缺少用户商用图片标准授权')
    if any(type(result.get('review',{}).get(k))is not bool for k in('commerciallyUsable','subjectClear','noMaterialProductError','readableCorrectInformation')):
        raise ValueError('商用图片复核缺少明确结论；保留原图，不重发生成')
    ok=accepted(result.get('review'))
    report={'policy':POLICY,'method':'fresh_user_authorized_visual_review','sha256':sha,'role':role(result),'pass':ok,
        'numericPixelThresholdsApplied':False,'userAuthorization':copy.deepcopy(p),'humanReviewed':False,
        'issues':[]if ok else[{'code':'COMMERCIAL_VISUAL_REVIEW_FAILED','message':'实际商品、颜色、主体或文字检查未通过'}]}
    result['compositionReview']=report;result['reviewPolicy']=POLICY
    if ok:
        record={'productId':task['productId'],'taskId':task['id'],'resultIndex':result['index'],'imageSha256':sha,
            'review':copy.deepcopy(result['review']),'reviewDigest':digest(result['review']),'authorization':copy.deepcopy(p),'report':report}
        with closing(storage())as db:
            db.execute('insert or ignore into review_history values(?,?)',(digest(record),json.dumps(record,ensure_ascii=False)))
            db.execute('insert or replace into reviews values(?,?,?,?)',(sha,task['productId'],role(result),json.dumps(record,ensure_ascii=False)));db.commit()
    else:
        result['review']['blocking']=True
        result['review'].setdefault('issues',[]).append('商用可用性复核未通过')


def composition(raw,product_id,role_name):
    path=app_paths.DATA/'commercial-image-reviews.sqlite3'
    if not product_id or not path.exists():return None
    sha=hashlib.sha256(raw).hexdigest()
    with closing(storage())as db:row=db.execute('select body from reviews where sha=?and product_id=?and role=?',(sha,product_id,role_name)).fetchone()
    if not row:return None
    r=json.loads(row[0]);a=r['authorization']
    if(r['imageSha256']!=sha or r['productId']!=product_id or r['reviewDigest']!=digest(r['review'])or not accepted(r['review'])
        or not policy({'productId':product_id,'request':{'commercialImageReviewPolicy':a}})):
        raise ValueError('商用图片实际回执、账号或文件摘要不符')
    return copy.deepcopy(r['report'])


def bind_delivery(task,result,raw,delivered,delivery):
    if not policy(task):return
    report=composition(raw,task['productId'],role(result))
    if not report:raise ValueError('未取得当前图片的真实商用复核')
    sha=hashlib.sha256(delivered).hexdigest()
    if sha==report['sha256']:return
    import generated_gallery
    expected,_=generated_gallery.prepare_delivery(raw,profile=delivery.get('transformation',{}).get('profile'))
    if expected!=delivered:raise ValueError('交付字节不是已核实图片的原生编码')
    with closing(storage())as db:
        old=json.loads(db.execute('select body from reviews where sha=?and product_id=?and role=?',(report['sha256'],task['productId'],role(result))).fetchone()[0])
        old['encodingParentSha256']=old['imageSha256'];old['imageSha256']=sha;old['report']['sha256']=sha
        db.execute('insert or ignore into review_history values(?,?)',(digest(old),json.dumps(old,ensure_ascii=False)))
        db.execute('insert or replace into reviews values(?,?,?,?)',(sha,task['productId'],role(result),json.dumps(old,ensure_ascii=False)));db.commit()


def photo(source):
    source=source.convert('RGB');side=max(source.size);canvas=Image.new('RGB',(side,side),'white')
    offset=((side-source.width)//2,(side-source.height)//2);canvas.paste(source,offset)
    return canvas.resize((1600,1600),Image.Resampling.LANCZOS),{'method':'full_original_photo_uniform_square','sourceSize':list(source.size),
        'squareSize':side,'offset':list(offset),'outputSize':[1600,1600],'sourcePhotoCropped':False,'sourcePhotoRetouched':False,'stretched':False}


def produce(task,shot,source_url,engine):
    if not policy(task):raise ValueError('原片商用标准未授权')
    key=str(shot['index'])
    if task.setdefault('commercialPhotoIntents',{}).get(key):raise ValueError('原片商用排版已执行，不重做未知请求')
    task['commercialPhotoIntents'][key]={'source':source_url,'at':time.time()};engine.save(task)
    source,sha=engine.asset(source_url);image,geometry=photo(source);file=engine.cache(image)
    return {'index':shot['index'],'image':file['url'],'raw':source_url,'rawSha256':sha,'sourceSha256':sha,'references':[source_url],
        'width':1600,'height':1600,'aspectValid':True,'shot':copy.deepcopy(shot),'productionMethod':METHOD,'providerJobId':None,
        'sourceMainTaskId':task['id'],'sourcePhotoProof':{'sourceUrl':source_url,'sourceSha256':sha,'imageSha256':file['sha256'],
            'geometry':geometry,'authorization':copy.deepcopy(policy(task))},'humanReviewed':False,
        'warnings':['沿用真实原片，等比放大不增加原始清晰度；按用户商用可用标准检查。']}


def verify_photo(result,engine):
    task=engine.get(result['sourceMainTaskId']);proof=result['sourcePhotoProof'];source,sha=engine.asset(proof['sourceUrl'])
    if proof.get('backgroundRemoval'):
        import commercial_foreground_photo as foreground
        removal=proof['backgroundRemoval'];scope=task.get(FIELD)or{}
        if removal.get('version')!=foreground.VERSION or not(foreground.fresh_authorized(task)or foreground.eligible(scope.get('originalSnapshot')or{})):
            raise ValueError('原片前景商用来源未绑定原失败')
        foreground.require_review(result)
        output,geometry,_=foreground.render(source,removal['receipt'])
    elif proof.get('garmentFraming'):
        frame=__import__('commercial_garment_photo_frame');scope=task.get(FIELD)or{};framing=proof['garmentFraming']
        if (not(frame.fresh_authorized(task)or frame.eligible(scope.get('originalSnapshot')or{}))or framing.get('version')!=frame.VERSION
            or task.get('commercialPhotoIntents',{}).get(str(result['index']),{}).get('response')!=framing['response']):
            raise ValueError('原片取景未绑定真实原失败和实际取景复核')
        __import__('commercial_foreground_photo').require_review(result)
        output,geometry=frame.render(source,framing['response'])
    else:output,geometry=photo(source)
    actual,file_sha=engine.asset(result['image'])
    if(not policy(task)or proof['authorization']!=policy(task)or result.get('providerJobId')is not None
        or result.get('productionMethod')!=METHOD or sha!=proof['sourceSha256']or sha!=result['rawSha256']
        or geometry!=proof['geometry']or file_sha!=proof['imageSha256']or actual.convert('RGB').tobytes()!=output.tobytes()
        or sha not in task['request']['referenceSha256']or not accepted(result.get('review'))):
        raise ValueError('原片商用交付未绑定实际原图、真实复核及同一任务')
    return True


def eligible(task):
    return(task.get('status')=='failed'and not task.get(FIELD)and not task.get('pending')and not task.get('results')
        and not task.get('attempts')and not task.get('automaticCorrections')and bool(task.get('plan'))
        and bool(task.get('sourceDetailContract'))and (bool(task.get('sourceMainArtifacts'))
            or __import__('commercial_foreground_photo').eligible(task)or __import__('commercial_garment_photo_frame').eligible(task)
            or __import__('commercial_garment_photo_frame').initial_count_format_failure(task))
        and task.get('request',{}).get('mainProductionPolicy')=='original-source-main-v1')


def start(data,product,engine):
    if 'resumeCommercialPhotoFramingFormat'in data:
        if set(data)!={'productId','resumeCommercialPhotoFramingFormat'}or data['productId']!=product['id']:raise ValueError('仅接受原商品原取景任务')
        with engine.LOCK:
            task=engine.get(data['resumeCommercialPhotoFramingFormat']);scope=task.get(FIELD)or{}
            if task['productId']!=product['id']:raise ValueError('原取景账号商品不符')
            if scope.get('reuseKnownFraming'):return task
            intent=task.get('commercialPhotoIntents',{}).get('0')or{};frame=__import__('commercial_garment_photo_frame')
            if(task['id']in engine.ACTIVE or task['status']!='failed'or scope.get('phase')!='photo_review_intent'
                or intent.get('phase')!='framing_review_returned'or not frame.returned_styling_only(intent.get('response')or{})
                or not authorization(product['id'])or task.get('results')or task.get('pending')):raise ValueError('不是已返回且仅造型提示的本地取景接续')
            original,sha=engine.asset(intent['source'])
            if sha!=intent['sourceSHA256']:raise ValueError('真实原片变化')
            frame.render(original,intent['response'])
            scope['returnedFramingLocalRecovery']={'originalFailedSnapshot':copy.deepcopy(task),'actualFramingResponseUnchanged':True,
                'newSourceAnalyses':0,'newMainGenerations':0,'oldFailureAndAllCountsPreserved':True}
            scope.update(reuseKnownFraming=True,phase='queued');task.update(status='queued');task.pop('error',None);engine.save(task)
        engine.launch(task['id']);return engine.get(task['id'])
    if set(data)!={'productId',ENTRY}or data['productId']!=product['id']:raise ValueError('商用标准接续须绑定当前原图片任务')
    with engine.LOCK:
        task=engine.get(data[ENTRY])
        if task['productId']!=product['id']:raise ValueError('原图片账号或商品不符')
        if task.get(FIELD):return task
        p=authorization(product['id'])
        if not p or task['id']in engine.ACTIVE or not eligible(task):raise ValueError('没有可接续的原图片和用户商用标准授权')
        engine.assert_assets(task);old=copy.deepcopy(task)
        task[FIELD]={'phase':'queued','policy':p,'originalSnapshot':old,'originalDigest':digest(old),
            'requestDigest':digest(task['request']),'planDigest':digest(task['plan']),'oldFailuresAndCountsPreserved':True,
            'mainImageGenerations':0,'newSourceAnalyses':0,'newSuitePlanningCalls':0}
        task['status']='queued';task.pop('error',None);engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])


def ensure_main(task,engine):
    scope=task[FIELD]
    if scope['phase']=='suite_resuming':return True
    old=scope['originalSnapshot']
    if(scope['phase']!='queued'or not eligible(old)or digest(old)!=scope['originalDigest']
        or digest(task['request'])!=scope['requestDigest']or digest(task['plan'])!=scope['planDigest']or task.get('results')):
        raise ValueError('商用标准接续已提交或原证据变化，只核对原记录')
    scope['phase']='photo_review_intent';engine.save(task)
    shot=task['plan']['shots'][0];source=task['request']['references'][shot['sourceIndex']]
    producer=(__import__('commercial_garment_photo_frame').produce if (__import__('commercial_garment_photo_frame').eligible(old)
                or __import__('commercial_garment_photo_frame').initial_count_format_failure(old))else
              __import__('commercial_foreground_photo').produce if __import__('commercial_foreground_photo').eligible(old)else produce)
    row=producer(task,shot,source,engine);task['results']=[row];engine.save(task);engine.review(task,row,source)
    scope['mainReview']=copy.deepcopy(row['review']);engine.save(task)
    if not passed(row):scope['phase']='main_needs_revision';task['status']='needs_revision';engine.save(task);return False
    verify_photo(row,engine)
    task['sourceSuiteFidelityResume']={'slot':1,'failedSourceIndex':shot['sourceIndex'],'originalTaskDigest':scope['originalDigest'],
        'originalError':old['error'],'retainedResultsDigest':digest(task['results']),'providerSlots':[],
        'originalCorrectionCount':len(old.get('automaticCorrections',[])),'localAnalysisScope':POLICY,'useVerifiedMainSourceMask':True,
        'newMainImageGenerations':0,'originalPlanAndRequestsUnchanged':True}
    scope['phase']='suite_resuming';engine.save(task);return True


def correct_until_usable(task,result,prompt,refs,source,engine):
    """Serial, known-output repairs under the user's uncapped repair authorization."""
    import production_quality_policy as quality
    from image_correction_prompt import compile_correction
    while result.get('review',{}).get('blocking')or result.get('review',{}).get('identityPreserved')is not True:
        if not result.get('providerJobId'):return result
        quality.assert_business_enabled()
        snapshot=__import__('image_provider').poll({'id':result['providerJobId']})
        if snapshot.get('status')!='completed'or(task.get('pending')and task.get('providerJobId')!=result['providerJobId']):
            raise ValueError('原图片提交尚未完整核对，不重复生成')
        # paid_image already returned the complete original provider asset; its hash remains bound below.
        if engine.asset(result['raw'])[1]!=result['rawSha256']:raise ValueError('原失败图片字节变化，不继续修订')
        ordinal=int(result.get('automaticAttempt',1))+1
        corrected,format_policy=compile_correction(prompt,result['review'],max_chars=__import__('image_input_contract').current()['maxPromptCharacters'])
        failed=copy.deepcopy(result);failed['candidateRole']='superseded_user_authorized_attempt'
        task.setdefault('attempts',[]).append(failed);task['results']=[r for r in task['results']if r is not result]
        task.setdefault('automaticCorrections',[]).append({'slot':result['index'],'attempt':ordinal,'reason':copy.deepcopy(result['review']),
            'maximumRetries':None,'authorization':quality.current(),'sourceReferencesUnchanged':True,'promptFormatPolicy':format_policy,
            'priorSubmission':copy.deepcopy(task.get('pending'))})
        engine.save(task)
        retry=engine.paid_image(task,corrected,refs,scope='user-quality-correction-'+str(ordinal),result_index=result['index'])
        retry.update(automaticAttempt=ordinal,derivedFromFailedProviderJobId=result['providerJobId'])
        if result.get('shot'):retry['shot']=copy.deepcopy(result['shot'])
        if result.get('templateExecution'):retry['templateExecution']=copy.deepcopy(result['templateExecution'])
        retry['fidelity']={'nativePixelsRetained':True,'colourCorrectionApplied':False,'qualityApproved':False,'reviewRequired':True}
        task['results'].append(retry);engine.save(task);engine.review(task,retry,source);engine.save(task);result=retry
    return result
