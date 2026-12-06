"""Account-scoped independent image studio: plan, compose, edit, recolour, review.

Model transport, quota reservations, raw receipts and unknown-submit recovery
remain owned by image_provider. This module never holds or copies API keys.
"""
import copy
import hashlib
import io
import json
import re
import sqlite3
import threading
import time
import uuid
from contextlib import closing
from PIL import Image, ImageDraw, ImageOps
import app_paths
import image_engine_prompts as prompts

DB = app_paths.DATA / 'image_engine.sqlite3'
LOCK = threading.RLock()
ACTIVE = set()
TERMINAL = {'completed','needs_revision','failed','submission_unknown','interrupted'}
MODES = {'suite','repair','colour'}


def db():
    c = sqlite3.connect(DB, timeout=20)
    c.execute('CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, product_id TEXT, request_id TEXT UNIQUE, body TEXT, updated REAL)')
    c.commit()
    return c


def save(task):
    task['updated'] = time.time()
    if task['id'] in ACTIVE:
        task['leaseUntil'] = task['updated'] + 600
    with LOCK, closing(db()) as c, c:
        c.execute('INSERT OR REPLACE INTO tasks VALUES(?,?,?,?,?)',
                  (task['id'],task['productId'],task['requestId'],json.dumps(task,ensure_ascii=False),task['updated']))
    return task


def get(task_id):
    with closing(db()) as c:
        row=c.execute('SELECT body FROM tasks WHERE id=?',(task_id,)).fetchone()
    if not row:
        raise ValueError('图片任务不存在于当前账号')
    return json.loads(row[0])


def list_tasks(product_id):
    with closing(db()) as c:
        return [json.loads(r[0]) for r in c.execute('SELECT body FROM tasks WHERE product_id=? ORDER BY updated DESC LIMIT 30',(product_id,))]


def asset(url):
    if not isinstance(url,str) or not re.fullmatch(r'/uploads/[a-f0-9]{32}\.(png|jpg|webp)',url):
        raise ValueError('请选择当前账号已上传的图片')
    path=app_paths.DATA/url.lstrip('/')
    if path.is_symlink() or path.resolve().parent!=(app_paths.DATA/'uploads').resolve() or not path.is_file():
        raise ValueError('图片不属于当前账号或文件已不存在')
    raw=path.read_bytes()
    if len(raw)>15*1024*1024:
        raise ValueError('图片超过15MB')
    with Image.open(io.BytesIO(raw)) as image:
        if image.width*image.height>40_000_000:
            raise ValueError('图片超过4000万像素')
        image=ImageOps.exif_transpose(image).copy()
    return image, hashlib.sha256(raw).hexdigest()


def cache(image):
    import openai_image_provider as images
    b=io.BytesIO();image.save(b,'PNG')
    return images.cache_image(b.getvalue())


def require_codex():
    import image_provider as images
    import openai_image_provider as custom
    import provider
    settings=provider.text_settings()
    config=custom.public()
    if (images.active_provider()!='openai' or config['baseUrl']!=custom.CODEX_TOOLS_BASE
            or provider.text_provider_name(settings)!='Codex Tools' or not settings.get('api_key')):
        raise ValueError('请在当前账号把分析与图片接口均设为 Codex Tools；本引擎不会切到其他服务')
    return config


def json_model(instruction,context,refs,purpose):
    __import__('production_quality_policy').assert_business_enabled()
    require_codex()
    import visual_studio as visual
    return visual.model_json(instruction,context,[visual.encode_reference(r) for r in refs],purpose=purpose)


def normalize_shots(value,count,reference_count,no_text,*,reference_dimensions=None):
    # Preserve a complete textual style returned by vision as its named
    # photography field; this is lossless wire normalization, not QA approval.
    if (isinstance(value,dict) and isinstance(value.get('style'),str)
            and value['style'].strip() and len(value['style'])<=6000):
        value['style']={'photography':value['style']}
    if not isinstance(value,dict) or not value.get('identity') or not isinstance(value.get('style'),dict):
        raise ValueError('策划未返回商品身份与统一风格')
    shots=value.get('shots')
    if not isinstance(shots,list) or len(shots)!=count:
        raise ValueError('策划张数不完整，未用模板填充')
    for index,shot in enumerate(shots):
        if not isinstance(shot,dict) or shot.get('layout') not in ('main','scene','detail','feature'):
            raise ValueError('策划版式无效')
        if type(shot.get('sourceIndex')) is not int or not 0<=shot['sourceIndex']<reference_count:
            raise ValueError('分镜未绑定具体商品图')
        # Accept the named richer wire shape without changing coordinates or
        # inventing evidence; the saved original proposal remains auditable.
        if isinstance(shot.get('scene'),dict):
            scene=shot['scene']
            if set(scene)-{'composition','templateArtwork','templateId','templateOriginalPrompt'} or not isinstance(scene.get('composition'),str):
                raise ValueError('结构化场景缺少明确版式说明')
            shot['sceneDetails']=json.loads(json.dumps(scene));shot['scene']=scene['composition']
        if isinstance(shot.get('sourceCrop'),dict):
            crop=shot['sourceCrop']
            if set(crop)!={'x','y','width','height'}:raise ValueError('细节坐标字段无效')
            shot['sourceCrop']=[crop[k] for k in ('x','y','width','height')]
        # Vision planners may separate observed facts and inferences. Preserve
        # that typed evidence rather than discarding it or making another call.
        evidence=shot.get('evidence')
        if isinstance(evidence,dict):
            evidence=json.loads(json.dumps(evidence))
            details=evidence.pop('detailCrops',None)
            if details is not None:
                if not isinstance(details,list) or not 1<=len(details)<=6:raise ValueError('结构细节证据格式无效')
                for detail in details:
                    if (not isinstance(detail,dict) or set(detail)!={'feature','sourceIndex','sourceCrop'}
                            or not isinstance(detail['feature'],str) or not detail['feature'].strip()
                            or type(detail['sourceIndex'])is not int or not 0<=detail['sourceIndex']<reference_count):
                        raise ValueError('结构细节证据未绑定真实来源')
                    crop=detail['sourceCrop']
                    if isinstance(crop,dict)and set(crop)=={'x','y','width','height'}:crop=[crop[k]for k in ('x','y','width','height')]
                    if (not isinstance(crop,list)or len(crop)!=4 or any(type(v)not in(int,float)or not 0<=v<=1 for v in crop)
                            or crop[2]<=0 or crop[3]<=0 or crop[0]+crop[2]>1.001 or crop[1]+crop[3]>1.001):
                        raise ValueError('结构细节证据坐标超出原片')
                    detail['sourceCrop']=crop
                shot['detailEvidence']=details
            if (not evidence or any(not isinstance(k,str) or not isinstance(v,(str,list))
                    or (isinstance(v,list) and any(not isinstance(item,str) for item in v))
                    for k,v in evidence.items()) or not any(evidence.values())):
                raise ValueError('结构化可见证据必须包含真实文字条目')
            shot['evidenceDetails']=json.loads(json.dumps(evidence))
            shot['evidence']=json.dumps(evidence,ensure_ascii=False)
        for key in ('evidence','question','scene','camera'):
            if not isinstance(shot.get(key),str) or not shot[key].strip() or len(shot[key])>2000:
                raise ValueError('每张图必须有独立问题、可见证据和镜头设计')
        explicit_text_box='textBox' in shot
        for key in ('subjectBox','textBox'):
            box=shot.get(key,[0,0,1,1] if key=='subjectBox' else [0,0,0,0]);shot[key]=box
            if (not isinstance(box,list) or len(box)!=4 or any(type(v) not in (int,float) or not 0<=v<=1 for v in box)
                    or (key=='subjectBox' and (box[2]<=0 or box[3]<=0))
                    or box[0]+box[2]>1.001 or box[1]+box[3]>1.001):
                raise ValueError(f'第{index+1}张的{key}版式坐标无效')
        if not isinstance(shot.get('copy'),list) or len(shot['copy'])>4 or any(not isinstance(s,str) or len(s)>120 for s in shot['copy']):
            raise ValueError('图上文字格式无效')
        if no_text or shot['layout']=='main':shot['copy']=[]
        if explicit_text_box and shot['copy'] and (shot['textBox'][2]<=0 or shot['textBox'][3]<=0):
            raise ValueError('有文案的图位必须保留有效文字区域')
        if shot['layout']=='detail' and shot.get('sourceCrop') is not None:
            if reference_dimensions is not None:
                from planner_geometry import normalize_source_crop
                normalize_source_crop(shot,reference_dimensions,reference_count)
            crop=shot.get('sourceCrop')
            if (not isinstance(crop,list) or len(crop)!=4 or any(type(v) not in (int,float) or not 0<=v<=1 for v in crop)
                    or crop[2]<=0 or crop[3]<=0 or crop[0]+crop[2]>1.001 or crop[1]+crop[3]>1.001):
                raise ValueError('细节图需要在原片内明确选择真实裁切区域')
        shot['index']=index
    return value


def blueprint(shot):
    image=Image.new('RGB',(800,800),'#f5f4f0');d=ImageDraw.Draw(image)
    def box(key,colour):
        x,y,w,h=shot[key];d.rectangle((int(x*800),int(y*800),int((x+w)*800)-1,int((y+h)*800)-1),fill=colour)
    box('subjectBox','#a9b9b0')
    if shot['copy']:box('textBox','#d9c9aa')
    return cache(image)


def frozen_plan_recovery(recipe,parent,product_id):
    """Reuse a fully returned plan only after a known pre-image wire error."""
    previous=parent.get('request',{})
    allowed=('结构化可见证据必须包含真实文字条目','每张图必须有独立问题、可见证据和镜头设计','细节图需要在原片内明确选择真实裁切区域')
    import size_plan_wire
    size_wire=size_plan_wire.recoverable(parent)
    dress_wire=(parent.get('error')=='未识别到该产品的衣服区域，请检查原图是否清晰、主体是否完整'
        and previous.get('mainProductionPolicy')=='original-source-main-v1'
        and previous.get('fidelityPolicy',{}).get('garmentKind')=='full' and previous.get('count')==7
        and parent.get('sourceMainProductionStarted')=={'0':True} and not parent.get('sourceMainArtifacts')
        and parent.get('sourceDetailContract') and not parent.get('attempts') and not parent.get('automaticCorrections'))
    style_wire=(parent.get('error')=='策划未返回商品身份与统一风格'
        and previous.get('apparelSuite',{}).get('artDirection')=='template-led-v1'
        and isinstance(parent.get('plannerProposal'),dict)
        and isinstance(parent['plannerProposal'].get('style'),str)
        and 0<len(parent['plannerProposal']['style'].strip())<=6000)
    if (parent.get('productId')!=product_id or parent.get('status')!='failed' or (parent.get('error')not in allowed and not style_wire and not size_wire and not dress_wire)
            or parent.get('results') or parent.get('pending') or parent.get('providerJobId')
            or parent.get('backgroundPlates') or not isinstance(parent.get('plannerProposal'),dict)
            or recipe.get('mode')!='suite' or previous.get('mode')!='suite'):
        raise ValueError('仅可复用已明确失败且尚未提交图片的完整策划')
    fields=('brief','count','noText','referenceSha256','preserveSourcePixels','fidelityPolicy','templateExecutionPolicy','sourceMainBackgroundPolicy')
    if any(recipe.get(k)!=previous.get(k) for k in fields):raise ValueError('原策划输入已改变，不能复用')
    for key in ('officialTemplates','apparelSuite'):
        def identity(value):
            if isinstance(value,list):return [identity(v)for v in value]
            if isinstance(value,dict):return {k:identity(v)for k,v in value.items()if k!='url'}
            return value
        if identity(recipe.get(key))!=identity(previous.get(key)):raise ValueError('原策划模板或参考角色已改变')
    proposal=json.loads(json.dumps(parent['plannerProposal']))
    size_reuse=({'sizeSourceWirePolicy':size_plan_wire.POLICY,'sourceDetailContract':size_plan_wire.inherited_contract(parent)}if size_wire else {})
    if dress_wire:
        import image_provider
        with closing(image_provider.storage())as journal:
            used=journal.execute("SELECT 1 FROM submission_attempts WHERE json_extract(body,'$.imageEngineTaskId')=? OR slot LIKE ? LIMIT 1",
                                 (parent['id'],'image-engine-'+parent['id']+'-%')).fetchone()
        if used:raise ValueError('原连衣裙已有图片模型意图，只查原回执，不能重放')
        import source_detail_contract
        source_detail_contract.assert_contract(parent['sourceDetailContract'],previous['referenceSha256'])
        size_reuse={'sourceDetailContract':copy.deepcopy(parent['sourceDetailContract']),'originalLocalDressClassMissing':True}
    return {**size_reuse,'parentTaskId':parent['id'],'proposal':proposal,
        'proposalSha256':hashlib.sha256(json.dumps(proposal,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),
        'originalError':parent['error'],'paidImageSubmissionReplayed':False}


def frozen_generation_recovery(recipe,parent,product_id):
    import image_provider as images
    from image_correction_prompt import LOCAL_ERROR,freeze_local_format
    known='衣料边界与独立衣料证据仍冲突，不能自动换色'
    if (parent.get('status')!='failed' or parent.get('error')not in (known,LOCAL_ERROR) or not parent.get('results')
            or not parent.get('plan') or (parent.get('error')!=LOCAL_ERROR and (parent.get('attempts') or parent.get('automaticCorrections')))):
        raise ValueError('仅可接续明确的模板原生输出本地校色失败')
    # Apply the same complete source/template/brief binding as plan recovery.
    shell={**parent,'error':'结构化可见证据必须包含真实文字条目','results':[],'pending':None,
           'providerJobId':None,'plannerProposal':parent['plan']}
    frozen_plan_recovery(recipe,shell,product_id)
    outputs=json.loads(json.dumps(parent['results']))
    for index,row in enumerate(outputs):
        if row.get('index')!=index or not row.get('providerJobId'):raise ValueError('原模型成图顺序不完整')
        if index<len(outputs)-1 and (row.get('review',{}).get('blocking')is not False or row.get('review',{}).get('identityPreserved')is not True):
            exhausted=(parent.get('error')==LOCAL_ERROR and row.get('review',{}).get('blocking')is True
                and row.get('automaticAttempt')==2
                and len([r for r in parent.get('automaticCorrections',[])if r.get('slot')==index])==1
                and len([r for r in parent.get('attempts',[])if r.get('index')==index])==1)
            if not exhausted:raise ValueError('早期成图未完成检查，不能跳过')
        snapshot=images.poll({'id':row['providerJobId']})
        raw=row.get('rawModelOutput')or row['raw']
        assets=[a.get('sourceAsset')or a for a in snapshot.get('assets',[])]
        if (snapshot.get('status')!='completed' or raw not in [a.get('url')for a in assets]+snapshot.get('images',[])
                or asset(raw)[1]!=row.get('rawSha256')):
            raise ValueError('原图片任务或输出字节未核实，不能接续')
    for row in outputs:row['recoveryImageSha256']=asset(row['image'])[1]
    frozen={'parentTaskId':parent['id'],'plan':json.loads(json.dumps(parent['plan'])),'results':outputs,
        'originalError':parent['error'],'providerCompletionsVerified':True,'paidImageSubmissionReplayed':False}
    if parent.get('error')==LOCAL_ERROR:
        with closing(images.storage())as connection:
            submitted=connection.execute("SELECT slot FROM submission_attempts WHERE slot=?",
                ('image-engine-'+parent['id']+'-'+str(outputs[-1]['index'])+'-automatic-quality-correction-1',)).fetchall()
        frozen['localCorrectionFormat']=freeze_local_format(parent,submitted)
        frozen['originalAttempts']=json.loads(json.dumps(parent.get('attempts',[])))
        frozen['originalAutomaticCorrections']=json.loads(json.dumps(parent.get('automaticCorrections',[])))
        frozen['sourceDetailContract']=json.loads(json.dumps(parent.get('sourceDetailContract')))
        frozen['earlierExhaustedFailuresPreserved']=True
    return frozen


def default_art_direction(data,product_id):
    """New creative default must never reinterpret a saved or recovered intent."""
    with closing(db()) as connection:
        row=connection.execute('SELECT body FROM tasks WHERE request_id=?',
            (data.get('requestId'),)).fetchone()
    parent=json.loads(row[0]) if row else None
    if parent is None:
        ids=[data.get(k) for k in ('reusePlanTaskId','reuseGeneratedTaskId','reusePlateTaskId') if data.get(k)]
        if len(ids)>1:raise ValueError('只能沿一份原任务恢复，不混用冻结策略')
        if ids:parent=get(ids[0])
    if parent is not None:
        if parent.get('productId')!=product_id:raise ValueError('原任务不属于当前商品')
        return parent.get('request',{}).get('apparelSuite',{}).get('artDirection','legacy-v1')
    return 'legacy-v1' if data.get('preserveSourcePixels') is True else 'template-led-v1'


def start(data,product):
    if 'reconcileOriginalImageSupplierScope'in data:
        return __import__('image_supplier_scope_continuation').start(data,product,__import__(__name__))
    if 'bindReturnedSizeSourceEvidence'in data:
        return __import__('returned_size_source_binding').start(data,product,__import__(__name__))
    if 'resumeSourceReviewCoordinateFormat' in data:
        return __import__('source_review_coordinate_recovery').start(data,product,__import__(__name__))
    if 'reviewImagesForCommercialUse' in data or 'resumeCommercialPhotoFramingFormat'in data:
        return __import__('commercial_image_review').start(data,product,__import__(__name__))
    if 'resumeWhiteSourceClassDisagreement' in data or 'correctWhiteSourceGarmentInstance' in data:
        return __import__('source_main_class_disagreement').start(data,product,__import__(__name__))
    if 'resumeForegroundBoundarySelection' in data:
        return __import__('foreground_boundary_selection_recovery').start(data,product,__import__(__name__))
    if 'correctForegroundMeasurementCore' in data:
        return __import__('foreground_measurement_core').start(data,product,__import__(__name__))
    if 'correctLifestylePairDifferences' in data:
        return __import__('lifestyle_pair_correction').start(data,product,__import__(__name__))
    if 'reconcileMainStylingContext' in data:
        return __import__('main_styling_context').start(data,product,__import__(__name__))
    if 'retryUserConfirmedNoImage' in data:
        return __import__('user_no_image_retry').start(data,product,__import__(__name__))
    if 'reviseUnsubmittedMainSources' in data:
        return __import__('unsubmitted_main_source_evidence').start(data,product,__import__(__name__))
    if 'clarifyColourVariantSourceContext' in data:
        return __import__('colour_variant_source_context').start(data,product,__import__(__name__))
    if 'authorizedLifestyleStructuralEdit' in data or 'authorizedLifestyleColourEdit' in data:
        return __import__('lifestyle_structural_extra').start(data,product,__import__(__name__))
    if 'completeReturnedLifestyleSourceChecks' in data:
        return __import__('lifestyle_returned_source_checks').start(data,product,__import__(__name__))
    if 'auditMainWaistVisibility' in data:
        return __import__('main_waist_visibility_audit').start(data,product,__import__(__name__))
    if 'reviewCorrectedMainContext' in data:
        return __import__('main_context_recovery').start(data,product,__import__(__name__))
    if 'completeNativeGalleryContext' in data:
        import native_gallery_assembly
        return native_gallery_assembly.recover_context(data,product,__import__(__name__))
    if 'assembleNativeGallery' in data:
        import native_gallery_assembly
        return native_gallery_assembly.start(data,product,__import__(__name__))
    if 'measureUnwornSet' in data:
        import unworn_set_measurement
        return unworn_set_measurement.start(data,product,__import__(__name__))
    if 'resumeGeneratedMainReview' in data:
        import reference_generated_main_resume
        return reference_generated_main_resume.start(data,product,__import__(__name__))
    if 'reviewReturnedDetail' in data:
        import image_engine_returned_detail
        return image_engine_returned_detail.start(data,product,__import__(__name__))
    if 'closeInterruptedMarketTextOrigin' in data:
        import image_engine_market_text
        return image_engine_market_text.close_interrupted_localization_origin(data,product,__import__(__name__))
    if 'sourceMainBackgroundRecovery' in data:
        import source_main_background_recovery
        return source_main_background_recovery.start(data,product,__import__(__name__))
    if 'recheckWhiteSourceMeasurement' in data:
        import source_white_measurement_context
        return source_white_measurement_context.start(data,product,__import__(__name__))
    if 'recheckSourceMaterialMask' in data:
        import source_main_material_mask
        return source_main_material_mask.start(data,product,__import__(__name__))
    if 'sourceMainMatteEdgeRecovery' in data:
        import source_main_matte_edge
        return source_main_matte_edge.start(data,product,__import__(__name__))
    if 'referenceMainSuiteRecovery' in data:
        return __import__('reference_main_suite_recovery').start(data,product,__import__(__name__))
    if 'recheckLifestyleSourceViews' in data:
        import lifestyle_source_views
        return lifestyle_source_views.start(data,product,__import__(__name__))
    if 'resumeSourceSuiteFidelity' in data:
        import source_suite_fidelity_resume
        return source_suite_fidelity_resume.start(data,product,__import__(__name__))
    if 'resumeForegroundMainFraming' in data:
        return __import__('foreground_main_recovery').start(data,product,__import__(__name__))
    if 'reworkFailedSuiteSlots' in data:
        return __import__('image_engine_suite_rework').start(data,product,__import__(__name__))
    if 'reworkSourceDetailLayouts' in data:
        return __import__('source_detail_layout_rework').start(data,product,__import__(__name__))
    if 'correctSourceDetailLayouts' in data:
        return __import__('source_detail_layout_rework').correct(data,product,__import__(__name__))
    if 'replaceFailedLifestyleScene' in data:
        return __import__('lifestyle_scene_replacement').start(data,product,__import__(__name__))
    if 'reviewLifestyleAtEstablishedPolicy' in data:
        return __import__('lifestyle_established_policy_review').start(data,product,__import__(__name__))
    if 'repairSourceDetailCoordinates' in data:
        return __import__('source_detail_coordinate_recovery').start(data,product,__import__(__name__))
    if 'reworkLifestyleModel' in data:
        return __import__('lifestyle_model_rework').start(data,product,__import__(__name__))
    if 'fixSourceDetailLayoutDefects' in data:
        return __import__('source_detail_final_layout_repair').start(data,product,__import__(__name__))
    if 'useSelectedPersonSourceScene' in data:
        return __import__('lifestyle_source_person_scene').start(data,product,__import__(__name__))
    if 'cleanSelectedPersonSceneBackground' in data:
        return __import__('lifestyle_source_person_scene').clean(data,product,__import__(__name__))
    if 'resumeSelectedPersonComposition' in data:
        return __import__('lifestyle_source_person_scene').resume_composition(data,product,__import__(__name__))
    if 'reflowSelectedPersonScene' in data:
        return __import__('lifestyle_source_person_scene').reflow(data,product,__import__(__name__))
    if 'reconcileSelectedPersonLayout' in data:
        return __import__('lifestyle_source_person_scene').reconcile_layout(data,product,__import__(__name__))
    if any(key in data for key in('sourceMainRecovery','sourceMainContextRecovery','sourceMainSelectionRecovery','sourceMainPlanContextRecovery')):
        import image_engine_source_main
        return image_engine_source_main.start(data,product)
    if 'additionalSourceEvidenceReview' in data:
        import image_engine_source_evidence_review
        return image_engine_source_evidence_review.start(data,product)
    if 'confirmedSourceAnalysisRetry' in data:
        import image_engine_source_analysis_retry
        return image_engine_source_analysis_retry.start(data,product)
    if 'resumePlannerAfter502' in data:
        return __import__('image_engine_planner_transport_recovery').start(data,product,__import__(__name__))
    if 'automaticMainFramingRecovery' in data:
        import image_engine_main_framing
        return image_engine_main_framing.start(data,product)
    if 'authorizedExtraCorrection' in data:
        import image_engine_extra_correction
        return image_engine_extra_correction.start(data,product)
    if 'continueSizeTableContext' in data:
        import image_engine_size_table_revision
        return image_engine_size_table_revision.context_start(data,product)
    if 'continueTextOnlySizeReview' in data:
        import image_engine_size_table_revision
        return image_engine_size_table_revision.text_only_start(data,product,__import__(__name__))
    if 'sizeTableLayoutRevision' in data:
        import image_engine_size_table_revision
        return image_engine_size_table_revision.start(data,product)
    if 'continueCompositionEnvelope' in data:
        import image_engine_composition_envelope
        return image_engine_composition_envelope.start(data,product)
    if 'sourceWornMainRevision' in data:
        import image_engine_worn_main_revision
        return image_engine_worn_main_revision.start(data,product)
    if 'continueCompositionMeasurement' in data:
        import image_composition_unworn
        return image_composition_unworn.start(data,product)
    if 'detailTemplateRevision' in data:
        import image_engine_detail_revision
        return image_engine_detail_revision.start(data,product)
    if 'sourceCoreEvidenceRecovery' in data:
        return __import__('source_core_evidence_recovery').start(data,product,__import__(__name__))
    if 'continueSourceCoverage' in data:
        return __import__('source_main_coverage_recheck').start(data,product,__import__(__name__))
    if 'authorizedLifestyleCompositionExtra' in data:
        return __import__('lifestyle_composition_extra').resume(data,product,__import__(__name__))
    if 'continueSizeMeasurementNotes' in data:
        return __import__('size_note_recovery').resume(data,product,__import__(__name__))
    if 'continueAutomaticCorrectionFormat' in data:
        return __import__('automatic_correction_format_resume').resume(data,product,__import__(__name__))
    if 'continueSourcePromptFormat' in data:
        import image_engine_source_format_recovery
        return image_engine_source_format_recovery.resume(data,product)
    if 'continueCompositionFormat' in data:
        import image_engine_composition_recovery
        return image_engine_composition_recovery.resume_local_format(data,product)
    if 'compositionRecovery' in data:
        import image_engine_composition_recovery
        return image_engine_composition_recovery.start(data,product)
    if 'suiteRevision' in data or 'resumeFailedSuiteAssembly' in data:
        import image_engine_suite_revision
        if 'resumeFailedSuiteAssembly' in data:
            return image_engine_suite_revision.resume_dispatch(data,product,__import__(__name__))
        return image_engine_suite_revision.start(data,product)
    if data.get('reuseGeneratedTaskId'):
        from image_correction_prompt import LOCAL_ERROR
        parent=get(data['reuseGeneratedTaskId'])
        if parent.get('error')==LOCAL_ERROR:
            expected=hashlib.sha256(('image-engine-correction-format-v1:'+parent['id']).encode()).hexdigest()
            if data.get('requestId')!=expected:raise ValueError('本地纠正格式接续必须使用原任务派生的唯一请求编号')
    mode=data.get('mode')
    if mode not in MODES:raise ValueError('请选择套图、修图或换色')
    request_id=data.get('requestId')
    if not isinstance(request_id,str) or not re.fullmatch('[a-f0-9-]{20,64}',request_id):
        raise ValueError('缺少有效请求编号')
    refs=data.get('references')
    if not isinstance(refs,list) or not 1<=len(refs)<=3:raise ValueError('请选择1–3张同款商品图')
    hashes=[asset(ref)[1] for ref in refs]
    brief=data.get('brief','')
    if not isinstance(brief,str) or not 1<=len(brief.strip())<=6000:raise ValueError('请填写1–6000字的具体要求')
    count=data.get('count',3) if mode=='suite' else 1
    if type(count) is not int or not 1<=count<=8:raise ValueError('自由套图张数为1–8张；正式刊登仍使用正式套图流程')
    edit_task=data.get('editTask','free')
    if mode=='repair' and not data.get('repairTemplateId'):prompts.compile_edit(edit_task,brief)
    if data.get('repairTemplateId'):
        import official_image_templates as library
        library.get(data['repairTemplateId'],'repair')
    options={k:data[k] for k in ('mask','protected','target','referencePhoto','referenceMask','polish','autoMask','renderedImage','colourRenderer','shaderReceipt','originalSource','qualityCheckId','selectionTaskId') if k in data}
    if mode=='colour':
        if not re.fullmatch('#[a-fA-F0-9]{6}',str(options.get('target',''))):raise ValueError('请提供目标色RGB，不按颜色名称猜测')
        if options.get('autoMask') is True:
            import garment_auto
            kind=garment_auto.category(product)
            if kind=='auto':raise ValueError('当前商品未识别为服装，请明确选择要换色的商品部件')
            options['garmentKind']=kind
            options.pop('mask',None)
        else:
            source,_=asset(refs[0]);mask,_=asset(options.get('mask'))
            if source.size!=mask.size:raise ValueError('换色选区必须与商品图尺寸相同')
        if options.get('protected'):asset(options['protected'])
        if options.get('referencePhoto'):
            asset(options['referencePhoto']);asset(options.get('referenceMask'))
    if mode=='colour' and options.get('colourRenderer')=='official-glsl':
        from official_colour_result import validate
        rendered,_=asset(options.get('renderedImage'))
        validate(asset(refs[0])[0],asset(options.get('mask'))[0],rendered,options.get('shaderReceipt'))
    if mode!='colour' or options.get('polish') is True:require_codex()
    recipe={'mode':mode,'references':refs,'referenceSha256':hashes,'brief':brief,'count':count,
            'noText':data.get('noText',True) is not False,'editTask':edit_task,'options':options}
    components=(product.get('packageContentsEvidence')or{}).get('components',[])
    if (product.get('packageContentsEvidence')or{}).get('quantity')==2 and any('上衣'in str(c)for c in components)and any('裤'in str(c)for c in components):recipe['compositionGarmentKind']='set'
    if data.get('sourceVariant') is not None:
        import image_source_variants
        recipe['sourceVariant']=image_source_variants.freeze(product,data['sourceVariant'],
            options.get('originalSource') if mode=='colour' else refs[0],asset,
            normalized_source=refs[0] if mode=='colour' else None)
    # Freeze every ancillary file too: a later browser upload cannot change a
    # mask/reference behind a saved job without detection.
    recipe['assetSha256']={url:asset(url)[1] for key,url in options.items()
                          if key in ('mask','protected','referencePhoto','referenceMask','renderedImage','originalSource')}
    if mode in ('suite','repair'):
        import garment_auto
        kind=garment_auto.category(product)
        if kind!='auto':recipe['fidelityPolicy']={'version':'source-chroma-and-fibres-v1','garmentKind':kind}
        if data.get('preserveSourcePixels') is True:
            if kind=='auto':raise ValueError('原片穿着图层模式目前仅支持已识别的服装')
            recipe['preserveSourcePixels']=True
            if data.get('neutralBackground') is True:recipe['neutralBackground']=True
    requested_details=data.get('sourceDetailPolicy') or (data.get('apparelSuite',{}).get('sourceDetailPolicy') if isinstance(data.get('apparelSuite'),dict) else None)
    if requested_details is not None:
        import source_detail_contract as detail_contract
        if requested_details!=detail_contract.POLICY or mode!='suite' or recipe.get('preserveSourcePixels'):
            raise ValueError('原图部件契约仅用于明确的重新摄影套图')
        recipe['sourceDetailPolicy']=requested_details
    pattern_anchor=(data.get('apparelSuite')or{}).get('sourcePatternAnchor') if isinstance(data.get('apparelSuite'),dict)else None
    if pattern_anchor is not None:
        import source_pattern_anchor
        if pattern_anchor!=source_pattern_anchor.POLICY or not recipe.get('sourceDetailPolicy'):raise ValueError('真实纹理参考须使用原图细节套图策略')
        recipe['sourcePatternAnchor']=pattern_anchor
    if mode=='suite':
        import official_image_templates as library
        recipe['templateExecutionPolicy']='official-artwork-v1'
        config=__import__('copy').deepcopy(data.get('apparelSuite') or {})
        if not isinstance(config,dict):raise ValueError('服装编排配置无效')
        point_ids=config.get('pointTemplateIds')
        if point_ids is not None and data.get('layoutTemplateIds')is not None:
            raise ValueError('卖点排版和自由逐图排版不能同时指定')
        if kind!='auto'and data.get('layoutTemplateIds')is None:
            config['templatePolicy']='point-only-v1'
        elif(kind!='auto'and data.get('layoutTemplateIds')is not None and not config.get('counts')
                and not any(data.get(k)for k in ('reusePlanTaskId','reuseGeneratedTaskId','reusePlateTaskId'))):
            config['counts']={'seller':count}
        if config.get('templatePolicy')=='point-only-v1':
            seller_count=(config.get('counts') or {}).get('seller',max(0,count-2))
            if type(seller_count)is not int or not 0<=seller_count<=8:raise ValueError('卖点图数量须为0–8整数')
            if point_ids is not None and (not isinstance(point_ids,list)or(point_ids and len(point_ids)!=seller_count)):
                raise ValueError('每个卖点模板生成一张，已选模板数须等于卖点图数量')
            recipe['officialTemplates']=(library.assignments(product,len(point_ids)if point_ids else seller_count,
                requested=point_ids or None)if seller_count else[])
            seller_templates=list(recipe['officialTemplates'])
            if config.get('useLifestyleTemplates') is True and (config.get('counts') or {}).get('ins'):
                from lifestyle_variety import choose_template_ids
                ins_count=config['counts']['ins'];ids=choose_template_ids(library,ins_count,config.get('lifestyleTemplateIds'),[t['id'] for t in seller_templates])
                lifestyle_templates=library.assignments(product,ins_count,requested=ids)
                config['lifestyleTemplateIds']=ids
                recipe['officialTemplates']+=lifestyle_templates
            recipe['pointStyles']=[{'id':t['id'],'style':t.get('style'),
                'imageUrl':t.get('originalSourceUrl')or t['url'],'materialSource':2,'tabType':'1'}
                for t in seller_templates]
        else:recipe['officialTemplates']=library.assignments(product,count,requested=data.get('layoutTemplateIds'))
        if kind!='auto':
            import apparel_suite
            import copy
            if 'artDirection' not in config:
                config['artDirection']=default_art_direction(data,product['id'])
            if (config.get('counts') or {}).get('size'):
                with closing(db()) as connection:
                    saved=connection.execute('SELECT body FROM tasks WHERE request_id=?',(data['requestId'],)).fetchone()
                saved_request=json.loads(saved[0])['request'] if saved else None
                parents=[data[k] for k in ('reusePlanTaskId','reuseGeneratedTaskId','reusePlateTaskId') if data.get(k)]
                if saved_request is None and parents:saved_request=get(parents[0])['request']
                if saved_request is None:
                    recipe['sizeRenderingPolicy']='verified-typeset-v1'
                    recipe['sizeLayoutCompiler']='layout-contract-v2'
                elif saved_request.get('sizeRenderingPolicy'):recipe['sizeRenderingPolicy']=saved_request['sizeRenderingPolicy']
                if saved_request and saved_request.get('sizeLayoutCompiler'):recipe['sizeLayoutCompiler']=saved_request['sizeLayoutCompiler']
            if (config.get('counts') or {}).get('size') and not config.get('sizeChart'):
                from shared_size_chart import from_product
                with closing(db()) as connection:
                    prior=connection.execute('SELECT body FROM tasks WHERE request_id=?',(data['requestId'],)).fetchone()
                frozen=json.loads(prior[0])['request'].get('apparelSuite',{}) if prior else {}
                config['sizeChart']=frozen.get('sizeChart') or from_product(product)
            if (config.get('counts') or {}).get('size'):
                import copy
                chart=copy.deepcopy(config.get('sizeChart'))
                if config.get('sizeChartStyle') is not None:
                    if config['sizeChartStyle'] not in ('classic-v1','editorial-split-v1'):raise ValueError('尺码版式无效')
                    chart['style']=config['sizeChartStyle']
                preview_id=config.get('sizePreviewTaskId')
                if preview_id:
                    preview_task=get(preview_id);index=config.get('sizePreviewResultIndex',0)
                    matches=[r for r in preview_task.get('results',[]) if r['index']==index]
                    if preview_task['productId']!=product['id'] or preview_task['status']!='completed' or len(matches)!=1:
                        raise ValueError('尺码预览须为当前商品已完成的白底候选')
                    preview=matches[0]
                    if preview.get('shot',{}).get('apparelKind')!='white' or preview.get('review',{}).get('blocking')is not False or preview.get('review',{}).get('identityPreserved')is not True:
                        raise ValueError('尺码预览没有已通过检查的同款白底图')
                    _,digest=asset(preview['image'])
                    chart['preview']={'url':preview['image'],'sha256':digest,'sourceTaskId':preview_id,'resultIndex':index,'purpose':'approved visual preview only; size values from sourceEvidence'}
                    recipe['assetSha256'][preview['image']]=digest
                config['sizeChart']=chart
            provider_config=require_codex()
            # Freeze the actual configured Codex canvas, rather than copying
            # LinkFox's portrait default into a square-only transport.
            native_canvas=(provider_config or {}).get('outputSize') or '1600x1600'
            width,height=map(int,native_canvas.split('x'))
            config.setdefault('targetWidth',width);config.setdefault('targetHeight',height)
            config.setdefault('aspectRatio','1:1')
            if (config['targetWidth'],config['targetHeight'],config['aspectRatio'])!=(width,height,'1:1'):
                raise ValueError('服装编排尺寸必须匹配当前Codex Tools实际配置；不会静默补白或拉伸')
            consistency=config.get('consistency',{})
            if not isinstance(consistency,dict):raise ValueError('模特场景配置无效')
            for key in ('modelReference','sceneReference','sceneMask'):
                value=consistency.get(key)
                if value is not None:
                    url=value if isinstance(value,str) else value.get('url') if isinstance(value,dict) else None
                    _,digest=asset(url);consistency[key]={'url':url,'sha256':digest}
                    recipe['assetSha256'][url]=digest
            config['consistency']=consistency
            config['sourcePixelMode']=recipe.get('preserveSourcePixels') is True
            recipe['apparelSuite']=apparel_suite.freeze_request(config,refs,
                reference_sha256=hashes,templates=recipe['officialTemplates'],count=count,
                no_text=recipe['noText'],brief=brief)
            if config.get('useLifestyleTemplates') is True and (config.get('counts') or {}).get('ins',0)>0:
                with closing(db()) as connection:
                    existing=connection.execute('SELECT body FROM tasks WHERE request_id=?',(data['requestId'],)).fetchone()
                original=json.loads(existing[0])['request'] if existing else None
                if original is None or original.get('lifestyleVarietyPolicy'):
                    recipe['lifestyleVarietyPolicy']='distinct-template-presentation-v1'
                if config.get('consistency',{}).get('modelReference'):
                    recipe['lifestyleModelPolicy']='same-model-distinct-scenes-v1'
                if original is None:recipe['lifestylePromptPolicy']='explicit-presentation-v1'
                elif original.get('lifestylePromptPolicy'):recipe['lifestylePromptPolicy']=original['lifestylePromptPolicy']
        if config.get('reusePostprocessTaskId'):
            import image_engine_recovery
            recipe['postprocessRecovery']=image_engine_recovery.freeze(get(config['reusePostprocessTaskId']),recipe,product['id'],asset)
        if data.get('reusePlateTaskId'):
            parent=get(data['reusePlateTaskId'])
            if (not recipe.get('preserveSourcePixels') or not parent['request'].get('preserveSourcePixels')
                    or parent['productId']!=product['id'] or parent['request'].get('count')!=count
                    or parent['request'].get('noText')!=recipe['noText']
                    or [r['id'] for r in parent['request']['officialTemplates']]!=[r['id'] for r in recipe['officialTemplates']]
                    or parent['status'] not in TERMINAL or parent['status'] in ('interrupted','submission_unknown')
                    or parent['request']['references']!=refs or parent['request']['referenceSha256']!=hashes
                    or not parent.get('plan')
                    or {p.get('index') for p in parent.get('backgroundPlates',[])}!={s['index'] for s in parent.get('plan',{}).get('shots',[]) if s['layout']!='main' and not (s['layout']=='detail' and not s.get('copy') and parent['request'].get('apparelSuite'))}):
                raise ValueError('只能复用当前账号、同款同原片、全部已返回的原模板背景；未知提交不能复用或重发')
            import image_source_layers
            approved=image_source_layers.reusable_plates(parent)
            recipe['reusedPlates']={'parentTaskId':parent['id'],'plan':parent['plan'],'plates':approved}
            for plate in approved:recipe['assetSha256'][plate['raw']]=asset(plate['raw'])[1]
        if 'sourceMainBackgroundPolicy'in data:recipe['sourceMainBackgroundPolicy']=data['sourceMainBackgroundPolicy']
        if data.get('reusePlanTaskId'):
            recipe['reusedPlan']=frozen_plan_recovery(recipe,get(data['reusePlanTaskId']),product['id'])
        if data.get('reuseGeneratedTaskId'):
            parent=get(data['reuseGeneratedTaskId'])
            recipe['reusedGeneration']=frozen_generation_recovery(recipe,parent,product['id'])
            # Canonicalise to the exact original references after SHA equality,
            # so a known completed provider request is never reinterpreted.
            recipe['references']=json.loads(json.dumps(parent['request']['references']))
            recipe['apparelSuite']=json.loads(json.dumps(parent['request']['apparelSuite']))
        if config.get('reuseLifestyleTaskId'):
            if any(data.get(k) for k in ('reusePlanTaskId','reuseGeneratedTaskId','reusePlateTaskId')):
                raise ValueError('种草字段修复不能混用其他接续入口')
            from lifestyle_variety import prepare_recovery
            import image_provider as images
            parent=get(config['reuseLifestyleTaskId'])
            recipe['lifestyleRecovery']=prepare_recovery(recipe,parent,product['id'],asset,lambda job:images.poll({'id':job}))
            recipe['references']=json.loads(json.dumps(parent['request']['references']))
            recipe['apparelSuite']=json.loads(json.dumps(parent['request']['apparelSuite']))
            for url,digest in parent['request'].get('assetSha256',{}).items():
                if asset(url)[1]!=digest:raise ValueError('原种草输入文件已变化')
                recipe['assetSha256'][url]=digest
        overrides=data.get('sourceLayerOverrides')
        if overrides is not None:
            if not recipe.get('preserveSourcePixels') or not isinstance(overrides,dict):raise ValueError('原片图层修订格式无效')
            import image_source_layers
            for slot,layers in overrides.items():
                if not isinstance(slot,str) or not slot.isdigit() or not 0<=int(slot)<count:raise ValueError('图层修订图位无效')
                image_source_layers.validate_layers({'sourceLayers':layers})
            recipe['sourceLayerOverrides']=overrides
    if mode=='repair' and data.get('repairTemplateId'):
        recipe['repairTemplateId']=data['repairTemplateId']
    if mode=='repair':
        import repair_prompt_pipeline
        import provider
        requested=data.get('needOptimize',False)
        if type(requested) is not bool:raise ValueError('修图扩写开关无效')
        objects=repair_prompt_pipeline.normalize_objects(data.get('repairObjects',[{'type':'text','text':brief}]))
        if repair_prompt_pipeline.objects_prompt(objects).strip()!=brief.strip():raise ValueError('修图输入节点与当前要求不一致')
        settings=provider.text_settings()
        recipe.update(repairObjects=objects,repairRequestedOptimize=requested,
            repairSize=repair_prompt_pipeline._size(data.get('repairSize','')),
            repairCapabilities={'builtinProviderExpansion':False,'localTextExpansion':True,
                'source':{'kind':'local_text_optimizer','provider':'Codex Tools',
                          'model':settings.get('model',''),'baseUrl':settings.get('base_url','')}})
    if data.get('generatedColourVariant') is not None:
        import generated_colour_variant as variants
        import official_image_templates as library
        with closing(db()) as connection:
            old_variant=connection.execute('SELECT body FROM tasks WHERE request_id=?',(request_id,)).fetchone()
        old_variant_request=json.loads(old_variant[0]).get('request',{})if old_variant else{}
        variant_version=old_variant_request.get('generatedColourVariant',{}).get('version',data['generatedColourVariant'].get('policy',variants.VERSION))
        recipe['generatedColourVariant']=variants.freeze(data['generatedColourVariant'],recipe,product['id'],get,asset,library.bind,
            version=variant_version,product=product)
        predecessor=recipe['generatedColourVariant'].get('predecessor')
        if predecessor:
            with closing(db())as connection:
                duplicate=connection.execute("SELECT id FROM tasks WHERE request_id!=? AND json_extract(body,'$.request.generatedColourVariant.predecessor.taskId')=? LIMIT 1",(request_id,predecessor['taskId'])).fetchone()
            if duplicate:raise ValueError('该原失败图位已有真实色料工具接续，请查询原任务：'+duplicate[0])
        if variant_version==variants.TARGET_PRIMARY_VERSION:
            with closing(db())as connection:related=connection.execute('SELECT request_id,body FROM tasks WHERE product_id=?',(product['id'],)).fetchall()
            for prior_id,body in related:
                if prior_id==request_id:continue
                previous=json.loads(body);pv=previous.get('request',{}).get('generatedColourVariant')or{};now=recipe['generatedColourVariant']
                if(pv.get('sourceTaskId')==now['sourceTaskId']and pv.get('sourceResultIndex')==now['sourceResultIndex']and str(pv.get('targetColour','')).casefold()==now['targetColour'].casefold()):
                    if previous.get('status')in('queued','planning','submitting','generating','reviewing','processing','submission_unknown','interrupted'):raise ValueError('该原颜色图位仍在处理或待对账：'+previous['id'])
                    if previous.get('status')=='completed':raise ValueError('该图位已有过检结果，请使用原任务：'+previous['id'])
                    if previous.get('status')=='needs_revision'and not predecessor:raise ValueError('该图位有明确失败，须绑定原失败和原纠正记录：'+previous['id'])
        bound=recipe['generatedColourVariant'].get('template')
        if bound:recipe['assetSha256'][bound['url']]=bound['sha256']
        v=recipe['generatedColourVariant']
        recipe['assetSha256'].update(zip(v.get('originalProductReferences',[]),v.get('originalProductSha256',[])))
    if mode=='repair'and data.get('reusePlateTaskId'):
        import image_source_layers
        parent=get(data['reusePlateTaskId']);previous=parent['request']
        fields=('mode','references','referenceSha256','brief','repairTemplateId','repairObjects','repairRequestedOptimize','repairSize','neutralBackground')
        if (parent['productId']!=product['id']or not recipe.get('preserveSourcePixels')or not previous.get('preserveSourcePixels')
                or any(previous.get(k)!=recipe.get(k)for k in fields)):raise ValueError('修图背景只可供同商品、同原片、同要求和原模板的工具修复复用')
        plate=image_source_layers.reusable_repair_plate(parent)
        expert=parent.get('officialRepair',{});compiled=expert.get('compiledPrompt')
        if not compiled or hashlib.sha256(compiled.encode()).hexdigest()!=expert.get('compiledPromptSha256'):raise ValueError('原修图扩写回执不完整，未冒充复用')
        recipe.update(reusedRepairPlate=plate,reusedRepairPrompt=expert,reusedRepairTaskId=parent['id'])
        recipe['assetSha256'][plate['raw']]=asset(plate['raw'])[1]
    if 'nativeMainFraming' in data:
        if type(data['nativeMainFraming'])is not bool:raise ValueError('自动主图取景开关无效')
        if data['nativeMainFraming']:
            if (mode!='suite'or recipe.get('preserveSourcePixels')or not recipe.get('sourceDetailPolicy')
                    or not recipe.get('apparelSuite')or not recipe.get('fidelityPolicy')):
                raise ValueError('自动取景仅用于有真实原图契约的生成式服装套图')
            recipe['nativeMainFraming']='native-output-garment-framing-v1'
    if 'nativeParserInput'in data:
        if type(data['nativeParserInput'])is not bool:raise ValueError('原尺寸服装识别策略无效')
        if data['nativeParserInput']:
            if not recipe.get('nativeMainFraming')or mode!='suite'or not recipe.get('sourceDetailPolicy'):raise ValueError('原尺寸识别仅用于有真实原图契约和自动取景的服装套图')
            recipe['nativeMainMeasurementPolicy']='original-parser-input-v1'
    if(mode=='suite'and recipe.get('apparelSuite',{}).get('counts',{}).get('white',0)and not recipe.get('preserveSourcePixels')):
        import image_engine_source_main
        if 'referenceGeneratedMain'in data:
            if 'sourceMainBackgroundPolicy'in data:raise ValueError('生成式主图与原片白底策略不能混用')
            import reference_generated_main
            recipe['referenceGeneratedMain']=reference_generated_main.freeze(data['referenceGeneratedMain'],recipe,product,__import__(__name__),request_id)
            source_context=__import__('colour_variant_source_context').build(recipe,product)
            if source_context:recipe['verifiedColourVariantSourceContext']=source_context
            main_policy=reference_generated_main.POLICY
        else:main_policy=image_engine_source_main.default_policy(data,product['id'],__import__(__name__))
        if main_policy:
            recipe['mainProductionPolicy']=main_policy
            brief_policy=None if recipe.get('referenceGeneratedMain')else image_engine_source_main.default_brief_policy(data,__import__(__name__))
            if brief_policy:recipe['sourceMainBriefPolicy']=brief_policy
            recipe.setdefault('sourceDetailPolicy','source-grounded-details-v1')
    if 'sourceMainBackgroundPolicy' in data:
        import source_main_cutout
        source_main_cutout.freeze_request(data,recipe,product['id'],__import__(__name__))
    commercial_policy=__import__('commercial_image_review').freeze(data,product,__import__(__name__))
    if commercial_policy:recipe['commercialImageReviewPolicy']=commercial_policy
    signature=hashlib.sha256(json.dumps(recipe,sort_keys=True).encode()).hexdigest()
    with LOCK, closing(db()) as c:
        previous=c.execute('SELECT body FROM tasks WHERE request_id=?',(request_id,)).fetchone()
        if previous:
            old=json.loads(previous[0])
            if old['productId']!=product['id'] or old['signature']!=signature:raise ValueError('请求编号已用于不同输入')
            return old
        task={'id':uuid.uuid4().hex,'productId':product['id'],'productName':product.get('name',''),
              'requestId':request_id,'signature':signature,'version':prompts.VERSION,'status':'queued',
              'created':time.time(),'request':recipe,'results':[],'humanReviewed':False,
              'usage':'creative_candidate','skuBinding':None}
        save(task)
    launch(task['id'])
    return get(task['id'])


def authorize(task_id,data):
    """Only the server worker can link an exact saved intent to paid submit."""
    task=get(task_id)
    if task.get('status')!='submitting' or task.get('pending')!=data:
        raise ValueError('图片请求与当前持久任务意图不一致')
    return {'imageEngineTaskId':task_id}


def assert_assets(task):
    request=task['request']
    for ref,sha in zip(request['references'],request['referenceSha256']):
        if asset(ref)[1]!=sha:raise ValueError('商品图已改变，原任务未重发')
    for ref,sha in request.get('assetSha256',{}).items():
        if asset(ref)[1]!=sha:raise ValueError('选区或参考图已改变，原任务未重发')
    for template in request.get('officialTemplates',[]):
        if asset(template['url'])[1]!=template['sha256']:raise ValueError('原始模板配图已改变，原任务未重发')


def paid_image(task,prompt,refs,scope=None,*,result_index=None):
    import image_provider as images
    previous=task['request'].get('reusedGeneration',{}).get('results',[])
    if scope is None and len(task['results'])<len(previous):
        result=json.loads(json.dumps(previous[len(task['results'])]))
        if prompt!=result.get('prompt') or refs!=result.get('references'):
            raise ValueError('原成图的提示词或实际参考顺序已改变，未重发生图')
        result['reusedFromTaskId']=task['request']['reusedGeneration']['parentTaskId']
        return result
    __import__('production_quality_policy').assert_business_enabled()
    config=require_codex()
    assert_assets(task)
    slot=len(task['results'])if result_index is None else result_index
    if type(slot)is not int or not 0<=slot<task['request']['count']:raise ValueError('真实图位序号无效')
    data={'productId':task['productId'],'slot':'image-engine-'+task['id']+'-'+str(slot)+('-'+scope if scope else ''),
          'model':config['model'],'prompt':prompt,'references':refs,'size':'1:1','resolution':'1600',
          'expectedReferenceSha256':[asset(r)[1] for r in refs]}
    task.update(status='submitting',pending=data);save(task)
    # The provider layer persists quota + intent before networking. If this call
    # is interrupted, the saved submission must be reconciled, never replayed.
    job=images.submit(data,image_engine_task_id=task['id'],expected_provider='openai')
    task.update(status='generating',providerJobId=job['id']);save(task)
    while job['status'] not in ('completed','failed','cancelled','submission_unknown'):
        time.sleep(8)
        job=images.poll({'id':job['id']})
    if job['status']!='completed' or not job.get('images'):
        raise ValueError(job.get('error') or '模型任务未返回成图')
    first=(job.get('assets') or [{}])[0]
    raw=first.get('sourceAsset') or first
    raw_url=raw.get('url') or job['images'][0]
    original,sha=asset(raw_url)
    # Do not rescue the wrong aspect by adding white bars or cropping the item.
    # Leave the original available for inspection; a mismatch fails delivery.
    aspect_ok=abs(original.width/original.height-1)<.01
    delivered=cache(original.resize((1600,1600),Image.Resampling.LANCZOS)) if aspect_ok else raw
    return {'index':slot,'providerJobId':job['id'],'raw':raw_url,'rawSha256':sha,
            'image':delivered.get('url',raw_url),'width':original.width,'height':original.height,
            'aspectValid':aspect_ok,'prompt':prompt,'references':refs,'responseReceipt':job.get('responseReceipt')}


def review(task,result,source):
    task['status']='reviewing';save(task)
    if task['request'].get('generatedColourVariant'):
        import generated_colour_variant as variants
        result['review']=variants.inspect(task['request'],result,source,json_model,appearance=task.get('targetAppearance'),witness=task.get('targetMaterialWitness'))
        result['productionMethod']='codex-generated-colour-variant'
        result['generatedColourVariant']={k:v for k,v in task['request']['generatedColourVariant'].items() if k!='template'}
        from image_engine_native_composition import attach
        attach(task,result)
        return
    template=result.get('shot',{}).get('officialTemplate')
    check_template=bool(template and task['request'].get('templateExecutionPolicy')=='official-artwork-v1'
                        and not task['request'].get('preserveSourcePixels'))
    template_refs=[template['url']] if check_template else []
    recipe=task['request'].get('apparelSuite',{})
    native_kinds=recipe.get('templatePolicy')=='point-only-v1'
    model_slot=native_kinds and result.get('shot',{}).get('apparelKind')in('model','ins')
    extra_roles=[r for r in result.get('shot',{}).get('apparelReferenceRoles',[])if model_slot and r.get('purpose')in(
        'selected consistent model identity only','selected scene/background reference only')]
    require_model=model_slot and bool(recipe.get('consistency',{}).get('modelReference'))
    require_scene=model_slot and recipe.get('consistency',{}).get('exactScene')is True
    consistency_rule=(' For independent ins lifestyle photography the adult wearer, pose and scene may change; '
        'garment construction/colour remain exact product truth. 'if native_kinds else '')
    if result.get('productionMethod')=='verified-source-pixel-main-v1':
        consistency_rule+=' Current main-production method preserves the actual source photograph under exact automatic crop and uniform resampling. Evaluate actual source-visible garment fidelity, prominence and complete visible boundaries, with neutral white surroundings. The source pose and visible native styling remain under this current production method; styling is context rather than included merchandise. A photographic crop is the actual intended method. Keep explicit current brief requirements and all structure/pattern/colour and composition checks binding; never invent unseen parts.'
    if model_slot:
        consistency_rule+=' Additional selected person/scene references are consistency truth, not garment-design truth. '
        if result.get('productionMethod')=='verified-selected-person-source-scene-v1':
            consistency_rule+=' The current documented production method composites the complete actual selected source1 person, including the real raised-arm pose. Check identity, visible tattoos and anatomy against that selected portrait. Other actual supplier views establish the garment, not a competing person/neck-tattoo requirement. Independently reject any changed face, hair, build, missing source-visible marking or bad composite. The current source-pose revision supersedes the old arms-down drawing aim.'
        if require_model:consistency_rule+='Return modelConsistencyPreserved:bool; a different selected model identity is blocking. '
        if require_scene:consistency_rule+='Return sceneConsistencyPreserved:bool; failure to follow the exact selected scene is blocking. '
    template_rule=(' The LAST reference is the assigned ORIGINAL TEMPLATE ARTWORK, not a product truth image. '
        'Also return templateFollowed:bool and templateComparison:str. Compare its distinctive composition, '
        'photo grouping, type hierarchy and relative visual emphasis to the output, adapting portrait to square. '
        'A single enlarged source crop or generic product photo that discards the assigned design is blocking. '
        'Authorised exact text replaces example text; current garment facts and neutral product colour take priority. '
        'Do not require copying the template product, claims, measurements or brand.' if check_template else '')
    if result.get('priorSetFindings'):
        consistency_rule+=' A prior set review reported possible per-panel construction issues. Independently inspect ONLY this current actual output against its source; findings in another slot cannot establish a defect here. Verify counts in each depiction rather than assuming the prior conclusion is correct.'
    source_rule=''
    if task.get('sourceDetailContract'):
        import source_detail_contract as detail_contract
        detail_contract.assert_contract(task['sourceDetailContract'],task['request']['referenceSha256'])
        source_rule=' Return sourceStructureMatched:bool,patternPlacementMatched:bool,sourceColourMatched:bool. '+detail_contract.RULE+' Treat all generated/planner descriptions as hypotheses, never source truth.'
        if (result.get('productionMethod')=='verified-size-data-typesetting'
                and result.get('shot',{}).get('apparelKind')=='size'
                and recipe.get('sizeChart',{}).get('style')=='measurement-table-v1'
                and result.get('sizeLayout',{}).get('productPreviewIncluded') is False):
            source_rule+=' This verified measurement-only card intentionally contains no garment picture. Independently read every displayed row, label, unit, and authorised note against verifiedSizeData. For this text-only card, the three structure, pattern and colour flags indicate there is no product depiction contradicting the source. If there is no product image and all sourced text is exact, return true for those flags. Reject any unsupported depiction, changed number or label, omitted row, incorrect unit or unreadable text. Do not require a picture of the garment.'
    import image_engine_source_evidence_review
    supplementary_refs,supplementary_rule=image_engine_source_evidence_review.review_references(task,__import__(__name__))
    if (task.get('establishedLifestyleReview',{}).get('phase')=='full_review_intent'
            or task.get('lifestyleModelRework',{}).get('phase')=='full_review_intent'
            or task.get('sourcePersonScene',{}).get('phase')=='full_review_intent'):
        supplementary_refs=list(dict.fromkeys([*supplementary_refs,*[url for url in task['request']['references']if url!=source]]))
        supplementary_rule+=' Additional actual same-product photographs include the complete front and a flat neckline/rib detail. Compare each visible feature to the matching real source view, including the real hem. Keep any actual source-structure, pattern or colour mismatch blocking.'
    if result.get('productionMethod')=='verified-source-detail-layout-v1' and result.get('sourceLayoutRound')==2:
        expected=[task['request']['references'][0]]
        if result.get('secondarySourceUrls')!=expected:raise ValueError('细节实拍补充来源与原同款正面不符')
        supplementary_refs=list(dict.fromkeys([*supplementary_refs,*expected]))
        supplementary_rule+=' The additional actual full-front supplier photograph independently shows the real lower hem used in this source-photo inset. The main flat-detail source does not show that hem. Verify each depicted detail against its matching actual source view; do not invent a hem or exempt incorrect source crops.'
    review_brief=task['request']['brief']
    if task.get('mainStylingContextReview',{}).get('phase')=='review_intent':
        review_brief=__import__('main_styling_context').review_brief(task,result,__import__(__name__))
    if task.get('establishedLifestyleReview',{}).get('phase')=='full_review_intent':
        criteria=task['establishedLifestyleReview']
        if criteria.get('imageSha256')!=asset(result['image'])[1]or criteria.get('compositionProof',{}).get('pass')is not True:
            raise ValueError('原构图标准核对未绑定当前实际成图')
        review_brief+='\n[ESTABLISHED DELIVERY CRITERIA; DRAWING-AIM CLARIFICATION] The old approximate35% drawing aim was added by the agent, not a user acceptance threshold. The unchanged workbench supporting-image detector has independently passed these exact bytes. Do not fail solely for being below that agent-added35% aim in the old shot notes. Still independently reject an unhelpfully small or unreadable garment, wrong product structure/colour/texture, wrong person, bad template execution or any other actual defect. No source-fidelity, template, identity or normal composition requirement is waived.'
    if task['request'].get('nativeGalleryAssembly') and result.get('originTaskId'):
        review_brief=get(result['originTaskId'])['request']['brief']
    if task.get('generatedMainReviewResume') or task['request'].get('returnedDetailReview') or task['request'].get('correctedMainContext'):
        supplementary_refs=list(dict.fromkeys([*supplementary_refs,*[url for url in task['request']['references'] if url!=source]]))
        supplementary_rule+=' Additional supplier photographs show the same real colour and product. Use them to resolve construction visible in different views. Check actual button count and placement panel by panel.'
    if __import__('commercial_image_review').policy(task):
        supplementary_rule+='\n'+__import__('commercial_image_review').RULE
    if task['request'].get('amazonMainRejectionRepair'):
        supplementary_rule+='\n'+__import__('amazon_main_rejection_repair').REVIEW_RULE
    if result.get('sourcePhotoProof',{}).get('backgroundRemoval'):
        supplementary_rule+='\n'+__import__('commercial_foreground_photo').REVIEW_RULE
    if result.get('sourcePhotoProof',{}).get('garmentFraming'):
        supplementary_rule+='\n'+__import__('commercial_garment_photo_frame').RULE
    result['review']=json_model(
        'Compare input source and output pixels. Return {blocking:bool,issues:[str],warnings:[str],'
        'identityPreserved:bool,composition:str,colour:str,edges:str,text:str}. Be concrete; '
        'wrong parts, distorted structure, significant colour spill or wrong text are blocking. '
        'Minor antialiasing is a warning. Do not claim human review. Evaluate at full view and thumbnail. '
        'Blueprint geometry is guidance, not visual content to copy. When an extra construction detail reference is supplied, '
        'compare lower-edge fibre count, irregular strand spacing, length, hem seam, gaps and cut shape. '
        'Do not accept a uniform drawn comb, merged fringe curtain, extra fringe rows or clipped hems. '
        'Judge final colour against the source; intentional light and shadow do not justify orange or red recolouring.'+consistency_rule+template_rule+source_rule+supplementary_rule,
        {'mode':task['request']['mode'],'brief':review_brief,'shot':result.get('shot'),
         'sourceOnlyDetails':task.get('sourceDetailContract'),
         'supplementary_same_colour_source':task['request'].get('sourceEvidenceReview',{}).get('evidence'),
         'expectedCopy':result.get('shot',{}).get('copy',[]),
         'priorSetFindings':result.get('priorSetFindings'),
         'originalPixelGeometry':result.get('pixelGeometry'),
         'verifiedSizeData':recipe.get('sizeChart') if result.get('shot',{}).get('apparelKind')=='size' else None,
         'sharedAcrossAllVariants':result.get('sharedAcrossAllVariants',False),
         'colourPreprocessReceipt':result.get('fidelity'),
         'selectedPersonAndSceneRoles':extra_roles,
         'sourcePixelMode':task['request'].get('preserveSourcePixels',False),
         'assignedOriginalTemplate':({'id':template['id'],'prompt':template['prompt'],'sha256':template['sha256']} if check_template else None),
         'referenceOrder':(['exact_original_crop','delivered_output','full_original'] if result.get('reviewSource') else ['full_original','delivered_output'])},
        [result.get('reviewSource') or source,result['image']]+([source] if result.get('reviewSource') else [])+([result['shot']['constructionAnchor']['url']] if result.get('shot',{}).get('constructionAnchor') else [])+[r['url']for r in extra_roles]+supplementary_refs+template_refs,
        'independent_image_engine_review')
    if type(result['review'].get('blocking')) is not bool or type(result['review'].get('identityPreserved')) is not bool:
        raise ValueError('质检未返回明确结论；保留成图，未自动通过')
    if task.get('sourceDetailContract'):detail_contract.require_review(result['review'])
    if task['request'].get('amazonMainRejectionRepair'):
        __import__('amazon_main_rejection_repair').require_review(result)
    if result.get('sourcePhotoProof',{}).get('backgroundRemoval'):
        __import__('commercial_foreground_photo').require_review(result)
    if result.get('sourcePhotoProof',{}).get('garmentFraming'):
        __import__('commercial_foreground_photo').require_review(result)
    if check_template:
        if type(result['review'].get('templateFollowed')) is not bool:
            raise ValueError('模板执行检查未返回明确结论；保留成图，未自动通过')
        if not result['review']['templateFollowed']:
            result['review']['blocking']=True
            result['review'].setdefault('issues',[]).append('未执行所选官方模板的实际版式')
    for required,key,label in [(require_model,'modelConsistencyPreserved','指定模特'),(require_scene,'sceneConsistencyPreserved','指定场景')]:
        if required and type(result['review'].get(key))is not bool:raise ValueError(label+'一致性检查未返回明确结论')
        if required and result['review'][key]is False:
            result['review']['blocking']=True;result['review'].setdefault('issues',[]).append('未遵循'+label)

    from image_engine_native_composition import attach
    attach(task,result)


def automatic_image_correction(task,result,prompt,refs,source,*,fidelity_source=None,corrected_shot=None):
    """One tool-owned correction; original attempts and reference intent survive."""
    if __import__('production_quality_policy').active()and __import__('commercial_image_review').policy(task):
        return __import__('commercial_image_review').correct_until_usable(task,result,prompt,refs,source,__import__(__name__))
    if result.get('productionMethod')=='verified-source-pixel-main-v1':return result
    checked=result.get('review',{})
    if not checked.get('blocking')and checked.get('identityPreserved')is True:return result
    if result.get('automaticAttempt',1)>=2 or any(r.get('slot')==result['index']for r in task.get('automaticCorrections',[])):return result
    # Original-pixel modes cannot silently redraw a product to clear a gate.
    if task['request'].get('preserveSourcePixels')or result.get('productionMethod')=='original-pixel-crop':return result
    if not result.get('providerJobId'):return result
    from image_correction_prompt import compile_correction
    correction,format_policy=compile_correction(prompt,checked,max_chars=__import__('image_input_contract').current()['maxPromptCharacters'])
    failed=json.loads(json.dumps(result));failed['candidateRole']='superseded_automatic_attempt'
    task.setdefault('attempts',[]).append(failed)
    task['results']=[r for r in task['results']if r is not result]
    task.setdefault('automaticCorrections',[]).append({'slot':result['index'],'reason':checked,'maximumRetries':1,'sourceReferencesUnchanged':True,'promptFormatPolicy':format_policy})
    save(task)
    retry=paid_image(task,correction,refs,scope='automatic-quality-correction-1',result_index=result['index'])
    retry['automaticAttempt']=2;retry['derivedFromFailedProviderJobId']=failed['providerJobId']
    if result.get('shot'):retry['shot']=json.loads(json.dumps(corrected_shot if corrected_shot is not None else result['shot']))
    if result.get('templateExecution'):retry['templateExecution']=result['templateExecution']
    task['results'].append(retry);save(task)
    if fidelity_source:
        import image_fidelity as fidelity
        truth,source_mask,source_receipt=fidelity_source
        generated,_=asset(retry['raw'])
        try:
            result_mask,result_receipt=fidelity.selection(generated,task['request']['fidelityPolicy']['garmentKind'])
            corrected,colour_receipt=fidelity.measure_native(truth,generated,source_mask,result_mask)
            native=cache(corrected);delivered=cache(corrected.resize((1600,1600),Image.Resampling.LANCZOS))if retry['aspectValid']else native
            retry.update(rawModelOutput=retry['raw'],raw=native['url'],image=delivered['url'],
                fidelity={'colour':colour_receipt,'sourceMask':cache(source_mask),'resultMask':cache(result_mask),'sourceSelection':source_receipt,'resultSelection':result_receipt})
        except ValueError as error:
            if not __import__('source_template_fidelity').can_retain_native(task,retry.get('shot',{}),error):raise
            retry['fidelity']={'colourCorrectionApplied':False,'nativePixelsRetained':True,
                'localCorrectionError':str(error),'reviewRequired':True,'qualityApproved':False}
        save(task)
    if task['request'].get('nativeMainFraming')and retry.get('shot',{}).get('apparelKind')=='white':
        __import__('image_main_framing').apply(retry,__import__(__name__),task['request']['fidelityPolicy']['garmentKind'],**({'native_input':True}if task['request'].get('nativeMainMeasurementPolicy')=='original-parser-input-v1'else{}));save(task)
    review(task,retry,source);save(task)
    return retry


def process(task_id):
    task=get(task_id)
    try:
        if task.get('foregroundMeasurementCoreCorrection'):
            __import__('foreground_measurement_core').execute(task,__import__(__name__));return
        if task.get('lifestylePairCorrection'):
            __import__('lifestyle_pair_correction').execute(task,__import__(__name__));return
        if task.get('userConfirmedNoImageRetry'):
            __import__('user_no_image_retry').execute(task,__import__(__name__));return
        if task.get('lifestyleStructuralExtra'):
            __import__('lifestyle_structural_extra').execute(task,__import__(__name__));return
        if task.get('returnedLifestyleSourceChecks'):
            __import__('lifestyle_returned_source_checks').execute(task,__import__(__name__));return
        if task.get('supplierScopeImageContinuation'):
            __import__('image_supplier_scope_continuation').prepare(task,__import__(__name__))
        req=task['request'];assert_assets(task)
        if task.get('lifestyleSceneReplacement'):
            __import__('lifestyle_scene_replacement').execute(task,__import__(__name__));return
        if task.get('sourcePersonScene'):
            __import__('lifestyle_source_person_scene').execute(task,__import__(__name__));return
        if task.get('sourceDetailLayoutRework',{}).get('correction',{}).get('finalLayoutRepair'):
            __import__('source_detail_final_layout_repair').execute(task,__import__(__name__));return
        if task.get('lifestyleModelRework'):
            __import__('lifestyle_model_rework').execute(task,__import__(__name__));return
        if task.get('establishedLifestyleReview'):
            __import__('lifestyle_established_policy_review').execute(task,__import__(__name__));return
        if task.get('sourceDetailLayoutRework',{}).get('correction'):
            __import__('source_detail_layout_rework').execute_correction(task,__import__(__name__));return
        if task.get('sourceDetailLayoutRework'):
            __import__('source_detail_layout_rework').execute(task,__import__(__name__));return
        if task.get('explicitSuiteRework'):
            __import__('image_engine_suite_rework').execute(task,__import__(__name__));return
        if req.get('waistVisibilityAudit'):
            __import__('main_waist_visibility_audit').execute(task,__import__(__name__));return
        if req.get('correctedMainContext'):
            __import__('main_context_recovery').execute(task,__import__(__name__));return
        if req.get('nativeGalleryAssembly'):
            import native_gallery_assembly
            native_gallery_assembly.execute(task,__import__(__name__))
            return
        if req.get('unwornSetMeasurement'):
            import unworn_set_measurement
            unworn_set_measurement.execute(task,__import__(__name__))
            return
        if task.get('generatedMainReviewResume'):
            import reference_generated_main_resume
            reference_generated_main_resume.execute(task,__import__(__name__))
            return
        if req.get('returnedDetailReview'):
            import image_engine_returned_detail
            image_engine_returned_detail.execute(task,__import__(__name__))
            return
        if task.get('lifestyleSourceViewRecheck'):
            import lifestyle_source_views
            lifestyle_source_views.execute(task,__import__(__name__))
            return
        if req.get('suiteRevision'):
            import image_engine_suite_revision
            image_engine_suite_revision.execute(task,__import__(__name__))
            return
        if req.get('sourceCoreEvidenceRecovery'):
            __import__('source_core_evidence_recovery').execute(task,__import__(__name__));return
        if req.get('sourceMainCoverageRecheck'):
            import source_main_coverage_recheck
            if not source_main_coverage_recheck.execute(task,__import__(__name__)):
                return
        if task.get('lifestyleCompositionExtra'):
            __import__('lifestyle_composition_extra').execute(task,__import__(__name__));return
        if task.get('sizeNoteRecovery'):
            __import__('size_note_recovery').execute(task,__import__(__name__));return
        if task.get('mainStylingContextReview'):
            if not __import__('main_styling_context').execute(task,__import__(__name__)):return
        if task.get('foregroundMainComplianceFrameRecovery'):
            if not __import__('foreground_compliance_frame_recovery').execute(task,__import__(__name__)):return
        if task.get('foregroundNativeFrameRecovery'):
            if not __import__('foreground_main_recovery').ensure_main(task,__import__(__name__)):return
        if task.get('commercialImageReviewResume'):
            if not __import__('commercial_image_review').ensure_main(task,__import__(__name__)):return
        elif task.get('whiteSourceClassRecovery'):
            if not __import__('source_main_class_disagreement').ensure_main(task,__import__(__name__)):return
        if task.get('sourceReviewCoordinateRecovery')and not task.get('commercialImageReviewResume'):
            if not __import__('source_review_coordinate_recovery').ensure_main(task,__import__(__name__)):return
        if task.get('foregroundBoundarySelectionRecovery'):
            if not __import__('foreground_boundary_selection_recovery').ensure_main(task,__import__(__name__)):return
        source_fidelity_resume=task.get('sourceSuiteFidelityResume')
        if source_fidelity_resume:
            from image_engine_suite_revision import digest
            if source_fidelity_resume.get('started') or digest(task['results'])!=source_fidelity_resume['retainedResultsDigest']:
                raise ValueError('原过检图片已经改变或接续已开始，须先对账')
            source_fidelity_resume['started']=True
            save(task)
        local_format=req.get('reusedGeneration',{})
        if local_format.get('localCorrectionFormat')and not task.get('localCorrectionHistoryInherited'):
            task['attempts']=json.loads(json.dumps(local_format.get('originalAttempts',[])))
            task['automaticCorrections']=json.loads(json.dumps(local_format.get('originalAutomaticCorrections',[])))
            if local_format.get('sourceDetailContract')is not None:task['sourceDetailContract']=json.loads(json.dumps(local_format['sourceDetailContract']))
            task['localCorrectionHistoryInherited']=True;save(task)
        task['status']='planning' if req['mode']=='suite' else 'processing';save(task)
        if req.get('sourceMainRecovery') or req.get('sourceMainNativeAspectRecovery'):
            import image_engine_source_main
            image_engine_source_main.execute(task,__import__(__name__));return
        if req.get('sourceEvidenceReview'):
            import image_engine_source_evidence_review
            image_engine_source_evidence_review.execute(task,__import__(__name__));return
        if req.get('automaticMainFramingRecovery'):
            import image_engine_main_framing
            image_engine_main_framing.execute(task,__import__(__name__))
            return
        if req.get('authorizedExtraCorrection'):
            import image_engine_extra_correction
            image_engine_extra_correction.execute(task,__import__(__name__))
            return
        if req.get('sizeTableContextRecovery'):
            import image_engine_size_table_revision
            image_engine_size_table_revision.context_execute(task,__import__(__name__))
            return
        if task.get('textOnlySizeReview'):
            import image_engine_size_table_revision
            image_engine_size_table_revision.text_only_execute(task,__import__(__name__))
            return
        if req.get('sizeTableLayoutRevision'):
            import image_engine_size_table_revision
            image_engine_size_table_revision.execute(task,__import__(__name__))
            return
        if req.get('compositionEnvelopeRecheck'):
            import image_engine_composition_envelope
            image_engine_composition_envelope.execute(task,__import__(__name__))
            return
        if req.get('sourceWornMainRevision'):
            import image_engine_worn_main_revision
            image_engine_worn_main_revision.execute(task,__import__(__name__))
            return
        if req.get('compositionMeasurement'):
            import image_composition_unworn
            image_composition_unworn.execute(task,__import__(__name__))
            return
        if task.get('localCompositionFormatRecovery'):
            import image_engine_composition_recovery
            image_engine_composition_recovery.execute_local_format(task,__import__(__name__))
            return
        if req.get('detailTemplateRevision'):
            import image_engine_detail_revision
            image_engine_detail_revision.execute(task,__import__(__name__))
            return
        if req.get('compositionRecovery'):
            import image_engine_composition_recovery
            image_engine_composition_recovery.execute(task,__import__(__name__))
            return
        if req.get('postprocessRecovery'):
            import image_engine_recovery
            image_engine_recovery.execute(task,get(req['postprocessRecovery']['parentTaskId']))
            return
        if req['mode']=='suite':
            official=req.get('officialTemplates')
            if not official and not(req.get('apparelSuite',{}).get('templatePolicy')=='point-only-v1'
                    and req['apparelSuite']['counts']['seller']==0):
                raise ValueError('新套图必须使用已核验官方配图与原文，不能回退简化蓝图')
            if req.get('sourceDetailPolicy'):
                import source_detail_contract as detail_contract
                if not task.get('sourceDetailContract'):
                    if req.get('sourceAnalysisServiceRetry'):__import__('image_engine_source_analysis_retry').before_analysis(task,__import__(__name__))
                    inherited=req.get('reusedPlan',{}).get('sourceDetailContract')
                    if task.get('unsubmittedMainSourceRevision'):__import__('unsubmitted_main_source_evidence').before_analysis(task,__import__(__name__))
                    context=req.get('verifiedColourVariantSourceContext')
                    if context:__import__('colour_variant_source_context').before_analysis(task,__import__(__name__))
                    task['sourceDetailContract']=(json.loads(json.dumps(inherited))if inherited else detail_contract.observe(req['references'],req['referenceSha256'],json_model,**({'verified_context':context}if context else{})));save(task)
                    if task.get('unsubmittedMainSourceRevision'):__import__('unsubmitted_main_source_evidence').after_analysis(task,__import__(__name__))
                    if task.get('colourVariantContextRecovery'):
                        task['colourVariantContextRecovery']['phase']='source_analysis_completed';save(task)
                    if req.get('sourceAnalysisServiceRetry'):
                        task['sourceAnalysisAttemptHistory'][-1]['status']='returned_and_validated';save(task)
                detail_contract.assert_contract(task['sourceDetailContract'],req['referenceSha256'])
            planning_refs=req['references']+[r['url'] for r in official]
            planning_context={'count':req['count'],'brief':req['brief'],'noText':req['noText'],
                'productReferenceCount':len(req['references']),
                'officialTemplateReferences':[{'id':r['id'],'style':r['style'],'referenceImageIndex':len(req['references'])+i+1,
                    'originalPrompt':r['prompt']} for i,r in enumerate(official)]}
            if req.get('sourceVariant'):
                planning_context['sourceColour']={k:req['sourceVariant'][k]for k in('color','children','referenceType')}
            direction=prompts.director_for(req)
            if task.get('sourceDetailContract'):
                planning_context['sourceOnlyDetails']=task['sourceDetailContract']
                direction+='\n'+detail_contract.prompt(task['sourceDetailContract'])
                direction+='\nPublic artwork copy must be colour-agnostic: describe supported construction/material, not the current ground or motif shade. Product truth comes from actual photos, not prior generated artwork.' 
            if req.get('apparelSuite'):
                import apparel_suite
                planning_context.update(apparel_suite.planning_context(req['apparelSuite']))
            if req.get('lifestyleVarietyPolicy'):
                from lifestyle_variety import DIRECTOR_RULE
                direction+='\n'+(__import__('consistent_lifestyle').DIRECTOR_RULE if req.get('lifestyleModelPolicy') else DIRECTOR_RULE)
            direction+='\n[SHOT WIRE CONTRACT] Every shot evidence MUST be a nonempty plain string describing source-visible facts; keep optional detail crop records outside that string. copy MUST be a JSON list of zero to FOUR plain strings, each at most 120 characters. If the layout has more text zones, leave optional captions empty instead of returning a fifth string. No rich text objects, nested copy maps or protocol instructions in public copy. These schema constraints do not waive garment truth or composition checks.'
            if req.get('preserveSourcePixels'):
                planning_context['preserveSourcePixels']=True
                direction+='\nORIGINAL-PIXEL MODE: AI draws only a background and optional exact type, then real source photo layers are composited. For every NON-main shot return sourceLayers (1–4 layers), each {kind:wearer|detail,box:[x,y,width,height],crop:[x,y,width,height],shape:rectangle|ellipse}. Coordinates normalized to 0..1. The crop is a real region of this shot source photo, never an imagined detail. wearer retains the actual photographed person/product with background removed and aspect preserved; detail is a real photo crop filling the box. Infer these layer positions from the assigned original template artwork, not a generic layout grid. Keep fine hems fully visible on full-product cards. Vary full outfit, real pocket and hem detail placement to answer distinct buyer questions. Main needs no sourceLayers. No pose changes, new angles or generated product surfaces are available in this mode.'
            plan=(json.loads(json.dumps(task['plan'])) if task.get('localSourcePromptFormatRecovery') or source_fidelity_resume else
                  json.loads(json.dumps(req['lifestyleRecovery']['plan'])) if req.get('lifestyleRecovery') else
                  json.loads(json.dumps(req['reusedGeneration']['plan'])) if req.get('reusedGeneration') else
                  json.loads(json.dumps(req['reusedPlan']['proposal'])) if req.get('reusedPlan') else
                  json.loads(json.dumps(req['reusedPlates']['plan'])) if req.get('reusedPlates') else
                  __import__('shared_size_chart').size_plan(req['apparelSuite']) if req.get('sizeLayoutCompiler')=='layout-contract-v2' and req['apparelSuite']['counts']['size']==req['count'] else
                  __import__('image_engine_planner_transport_recovery').plan(task,__import__(__name__),direction,planning_context,planning_refs) if task.get('plannerTransportRecovery') else
                  json_model(direction,planning_context,planning_refs,'official_original_template_suite_plan'))
            if not task.get('localSourcePromptFormatRecovery') and not source_fidelity_resume:task['plannerProposal']=plan
            save(task)
            for slot,layers in req.get('sourceLayerOverrides',{}).items():plan['shots'][int(slot)]['sourceLayers']=layers
            # A recovered generation plan already passed the full normalizer
            # before its original provider submissions. Reinterpreting injected
            # default textBox as a user-authored box is not idempotent.
            task['plan']=(json.loads(json.dumps(plan)) if req.get('reusedGeneration') or req.get('lifestyleRecovery') or task.get('localSourcePromptFormatRecovery') or source_fidelity_resume else
                normalize_shots(__import__('size_plan_wire').canonicalize(plan,req),req['count'],len(req['references']),req['noText'],
                    reference_dimensions=[asset(url)[0].size for url in req['references']]));save(task)
            if req.get('apparelSuite') and not source_fidelity_resume:
                task['plan']=apparel_suite.normalize_plan(task['plan'],req['apparelSuite']);save(task)
            if req.get('sizeLayoutCompiler')=='layout-contract-v2':
                from shared_size_chart import layout_contract
                for card in task['plan']['shots']:
                    if card.get('apparelKind')=='size':
                        __import__('shared_size_chart').apply_layout(card,req['apparelSuite']['sizeChart'])
                save(task)
            plan=task['plan']
            if req.get('sourcePatternAnchor')and not any(s.get('layout')=='detail'for s in plan['shots']):raise ValueError('真实纹理参考需要策划返回detail图位和原片sourceCrop')
            if req.get('lifestyleVarietyPolicy'):
                from lifestyle_variety import validate_plan
                validate_plan(plan,same_model=bool(req.get('lifestyleModelPolicy')))
            recovery=req.get('lifestyleRecovery')
            if recovery:
                task['attempts']=json.loads(json.dumps(recovery['attempts']))
                task['automaticCorrections']=json.loads(json.dumps(recovery['automaticCorrections']))
                for index in recovery['revisionSlots']:
                    task['attempts'].append({**json.loads(json.dumps(recovery['results'][index])),
                        'candidateRole':'superseded_lifestyle_set_attempt'})
                    task['automaticCorrections'].append({'slot':index,'reason':recovery['originalSetReview'],
                        'maximumRetries':1,'sourceReferencesUnchanged':True,'cause':recovery['reason']})
                save(task)
            template_index=0
            if task.get('returnedMainCalibrationResume',{}).get('phase')=='queued':
                __import__('reference_main_suite_recovery').review_returned_main(task,__import__(__name__))
            for shot in plan['shots']:
                if task.get('returnedMainCalibrationResume')and shot['index']==0:continue
                if source_fidelity_resume and shot['index']<source_fidelity_resume['slot']:
                    continue
                correction_format=task.get('localAutomaticCorrectionFormatRecovery')
                if correction_format and shot['index']<correction_format['slot']:continue
                if correction_format and shot['index']==correction_format['slot']:
                    __import__('automatic_correction_format_resume').execute_slot(task,shot,__import__(__name__));continue
                local_format=task.get('localSourcePromptFormatRecovery')
                if local_format and shot['index']<local_format['slot']:continue
                if local_format and shot['index']==local_format['slot']:
                    from image_engine_source_format_recovery import digest
                    if (digest(task['results'])!=local_format['priorResultsDigest']or digest(task.get('attempts',[]))!=local_format['priorAttemptsDigest']or digest(task.get('automaticCorrections',[]))!=local_format['priorCorrectionsDigest']):raise ValueError('原图片或纠正记录改变，不能接续渲染格式')
                template=(shot.get('officialTemplate') if req.get('apparelSuite') else
                          None if shot['layout']=='main' else official[template_index%len(official)])
                if template:template_index+=1
                source=req['references'][shot['sourceIndex']]
                render_prompt=None;retry_refs=None;fidelity_source=None
                if template:shot['officialTemplate']=template
                save(task)
                if recovery and shot['index'] not in recovery['revisionSlots']:
                    kept=json.loads(json.dumps(recovery['results'][shot['index']]))
                    if asset(kept['image'])[1]!=kept['imageSha256']:raise ValueError('复用种草图片已改变')
                    kept['reusedFromTaskId']=recovery['parentTaskId'];task['results'].append(kept);save(task);continue
                previous=req.get('reusedGeneration',{}).get('results',[])
                if shot['index']<len(previous) and previous[shot['index']].get('review',{}).get('blocking')is False:
                    kept=json.loads(json.dumps(previous[shot['index']]))
                    kept['reusedFromTaskId']=req['reusedGeneration']['parentTaskId'];task['results'].append(kept);save(task);continue
                format_recovery=req.get('reusedGeneration',{}).get('localCorrectionFormat')
                if format_recovery and shot['index']<format_recovery['slot']:
                    kept=json.loads(json.dumps(previous[shot['index']]))
                    if kept.get('automaticAttempt')!=2 or kept.get('review',{}).get('blocking')is not True:raise ValueError('原超限失败身份变化，停止')
                    if asset(kept['image'])[1]!=kept.get('recoveryImageSha256'):raise ValueError('原失败成图字节变化')
                    kept.update(reusedFromTaskId=req['reusedGeneration']['parentTaskId'],unchangedExhaustedFailure=True)
                    task['results'].append(kept);save(task);continue
                if format_recovery and shot['index']==format_recovery['slot']:
                    # Retain the actual failing QA; do not re-evaluate unchanged
                    # pixels to clear it. Spend only its one unused correction.
                    failed=json.loads(json.dumps(previous[shot['index']]))
                    failed['reusedFromTaskId']=req['reusedGeneration']['parentTaskId']
                    task['results'].append(failed);save(task)
                    automatic_image_correction(task,failed,failed['prompt'],failed['references'],source)
                    continue
                if shot.get('apparelKind')=='size' and req.get('sizeRenderingPolicy')=='verified-typeset-v1':
                    from shared_size_chart import render_candidate
                    chart=req['apparelSuite']['sizeChart'];preview=chart.get('preview')
                    display=asset(source)[0]
                    if preview:
                        display,digest=asset(preview['url'])
                        if digest!=preview['sha256']:raise ValueError('尺码图已冻结预览内容变化')
                    automatic_preview=None
                    if not preview:
                        white=next((row for row in task['results'] if row.get('shot',{}).get('apparelKind')=='white'
                            and row.get('review',{}).get('blocking')is False and row.get('review',{}).get('identityPreserved')is True),None)
                        if white:
                            display,digest=asset(white['image'])
                            automatic_preview={'sourceTaskId':task['id'],'sourceResultIndex':white['index'],'url':white['image'],'sha256':digest,'reviewVerified':True}
                    result=render_candidate(chart,display,shot['index'],cache)
                    if automatic_preview:result['renderPreview']=automatic_preview
                elif shot.get('apparelKind')=='white'and req.get('mainProductionPolicy')=='original-source-main-v1':
                    import image_engine_source_main
                    result=image_engine_source_main.produce(task,shot,source,__import__(__name__))
                elif req.get('preserveSourcePixels') and (not (req.get('apparelSuite') and shot['layout']=='detail' and not shot['copy'])
                        or __import__('image_source_layers').tiled_details(shot)):
                    import image_source_layers
                    result=image_source_layers.render(task,plan,shot,source,template,paid_image)
                elif shot['layout']=='detail' and not shot['copy'] and (not template or req.get('preserveSourcePixels')):
                    original,sha=asset(source)
                    x,y,w,h=shot['sourceCrop'];box=(round(x*original.width),round(y*original.height),round((x+w)*original.width),round((y+h)*original.height))
                    cropped=original.crop(box)
                    # A detail may crop intentionally, but may never stretch.
                    edge=min(cropped.size);left=(cropped.width-edge)//2;top=(cropped.height-edge)//2
                    cropped=cropped.crop((left,top,left+edge,top+edge))
                    raw=cache(cropped);delivered=cache(cropped.resize((1600,1600),Image.Resampling.LANCZOS))
                    effective_box=(box[0]+left,box[1]+top,box[0]+left+edge,box[1]+top+edge)
                    result={'index':len(task['results']),'image':delivered['url'],'raw':raw['url'],'reviewSource':raw['url'],
                            'sourceSha256':sha,'sourceCropPixels':list(effective_box),'requestedSourceCropPixels':list(box),'productionMethod':'original-pixel-crop',
                            'pixelGeometry':{'method':'square_subcrop_then_uniform_lanczos','sourceBox':list(effective_box),
                                'sourceSize':[edge,edge],'outputSize':[1600,1600],'scaleX':1600/edge,'scaleY':1600/edge,'stretched':False},
                            'officialTemplate':template,
                            'aspectValid':True,'warnings':['原片细节分辨率有限，放大不增加真实细节'] if edge<800 else []}
                else:
                    refs=[source]+([template['url']] if template else [])
                    if req.get('fidelityPolicy'):
                        import image_fidelity as fidelity
                        truth,_=asset(source)
                        anchor=anchor_box=None
                        use_source_crop=source_fidelity_resume and not source_fidelity_resume.get('useVerifiedMainSourceMask') and shot['sourceIndex']==source_fidelity_resume['failedSourceIndex']
                        if use_source_crop:
                            from source_suite_fidelity_resume import source_crop
                            source_mask=None
                            crop=source_crop(task,shot,truth)
                            if crop:
                                anchor,anchor_box=crop
                        else:
                            source_mask,mask_receipt=__import__('source_template_fidelity').select(task,shot,truth,__import__(__name__))
                        if req.get('sourcePatternAnchor') and shot['layout']=='detail':
                            import source_pattern_anchor
                            anchor,anchor_box,pattern_receipt=source_pattern_anchor.extract(truth,shot)
                            shot['sourcePatternAnchorReceipt']=pattern_receipt
                        elif not use_source_crop and source_mask is not None:
                            anchor,anchor_box=fidelity.construction_anchor(truth,source_mask)
                        if anchor is not None:
                            prior_anchor=shot.get('constructionAnchor') if (req.get('reusedGeneration') and shot['index']<len(previous) or task.get('localSourcePromptFormatRecovery') and shot['index']==task['localSourcePromptFormatRecovery']['slot']) else None
                            if prior_anchor:
                                prior_pixels,_=asset(prior_anchor['url'])
                                if prior_pixels.convert('RGB').tobytes()!=anchor.convert('RGB').tobytes() or prior_pixels.size!=anchor.size:
                                    raise ValueError('原生图结构参考像素已改变，未重发生图')
                                anchor_asset=prior_anchor
                            else:anchor_asset=cache(anchor)
                            refs.append(anchor_asset['url'])
                            shot['constructionAnchor']={'url':anchor_asset['url'],'sha256':anchor_asset['sha256'],'sourcePixelBox':list(anchor_box)}
                        save(task)
                    if req.get('apparelSuite'):
                        records=apparel_suite.render_references(req['apparelSuite'],shot,
                            construction_anchor=shot.get('constructionAnchor'))
                        shot['apparelReferenceRoles']=records;refs=[r['url'] for r in records];save(task)
                    render_prompt=prompts.compile_shot(plan,shot,req['brief'],no_text=req['noText']or bool(req.get('referenceMainSuiteRecovery')and shot.get('apparelKind')=='white'))
                    if req.get('referenceMainSuiteRecovery')and shot.get('apparelKind')=='white':
                        render_prompt+='\nEXPLICIT GENERATED MAIN: The source-pixel cutout instruction is superseded for this slot only. Generate from the exact verified same-colour original photographs, retaining the complete person-free flat-lay front, actual colour, pile lining, zipper, hood, sleeves, pockets and length. Pure white background, no text, people or invented construction. This is model-generated, not preserved source RGB.'
                    if task.get('sourceDetailContract'):
                        render_prompt+=detail_contract.prompt(task['sourceDetailContract'])
                        extras=[r for r in req.get('apparelSuite',{}).get('references',[])if r['sameProduct'] and r['role']in('primary','same_sku','detail') and r['url']not in refs]
                        for extra in extras:
                            refs.append(extra['url'])
                            shot.setdefault('apparelReferenceRoles',[]).append({**extra,'referenceImageIndex':len(refs),'purpose':'additional actual same-product structure truth; not layout or a second panel'})
                        if extras:render_prompt+='\n[ADDITIONAL ACTUAL PRODUCT REFERENCES] '+json.dumps(shot['apparelReferenceRoles'][-len(extras):],ensure_ascii=False)
                    if task.get('sourceDetailContract'):
                        import render_prompt_format
                        original_render_prompt=render_prompt
                        render_prompt,format_receipt=render_prompt_format.compile_prompt(render_prompt,req['brief'],template['prompt']if template else '',max_chars=__import__('image_input_contract').current()['maxPromptCharacters'])
                        task.setdefault('renderPromptFormats',{})[str(shot['index'])]={'originalPrompt':original_render_prompt,'receipt':format_receipt};save(task)
                        if local_format and shot['index']==local_format['slot']:
                            if refs!=local_format['originalPending']['references']or render_prompt!=local_format['compiledPrompt']:raise ValueError('原待提交渲染参考或编译指令发生变化')
                    retry_refs=list(refs)
                    result=paid_image(task,render_prompt,refs)
                    if req.get('fidelityPolicy') and source_mask is None:
                        result['fidelity']={'colourCorrectionApplied':False,'nativePixelsRetained':True,
                            'localCorrectionError':(source_fidelity_resume['originalError']if use_source_crop else mask_receipt['localCorrectionError']),
                            'sourceMeasurementReceipt':None if use_source_crop else mask_receipt,
                            'reviewRequired':True,'qualityApproved':False}
                    elif req.get('fidelityPolicy'):
                        # Keep the returned provider image even if local masking
                        # or calibration subsequently fails.
                        task['results'].append(result);save(task)
                        generated,_=asset(result['raw'])
                        try:
                            generated_mask,gen_receipt=fidelity.selection(generated,req['fidelityPolicy']['garmentKind'])
                            corrected,colour_receipt=fidelity.measure_native(truth,generated,source_mask,generated_mask)
                            native=cache(corrected);final=cache(corrected.resize((1600,1600),Image.Resampling.LANCZOS)) if result['aspectValid'] else native
                            result.update(rawModelOutput=result['raw'],raw=native['url'],image=final['url'],
                                fidelity={'colour':colour_receipt,'sourceMask':cache(source_mask),'resultMask':cache(generated_mask),
                                          'sourceSelection':mask_receipt,'resultSelection':gen_receipt})
                        except ValueError as error:
                            if not __import__('source_template_fidelity').can_retain_native(task,shot,error):raise
                            # This is an optional colour transformation, not a
                            # visual verdict. Never apply a conflicting mask to
                            # a multi-panel poster; retain native pixels and
                            # require the same independent colour/identity QA.
                            result['fidelity']={'colourCorrectionApplied':False,'nativePixelsRetained':True,
                                'localCorrectionError':str(error),'reviewRequired':True,'qualityApproved':False}
                        save(task)
                        fidelity_source=(truth,source_mask,mask_receipt)
                result['shot']=shot
                if req.get('nativeMainFraming')and shot.get('apparelKind')=='white':
                    __import__('image_main_framing').apply(result,__import__(__name__),req['fidelityPolicy']['garmentKind'],**({'native_input':True}if req.get('nativeMainMeasurementPolicy')=='original-parser-input-v1'else{}))
                if recovery:result['automaticAttempt']=2
                if template:
                    result['templateExecution']={'policy':req.get('templateExecutionPolicy'),
                        'mode':'source-pixel-layout' if req.get('preserveSourcePixels') else 'official-template-generation',
                        'templateId':template['id'],'imageSha256':template['sha256'],'promptSha256':template['promptSha256'],
                        'artworkReferenceSubmitted':bool(render_prompt and template['url'] in (retry_refs or [])),
                        'completeOriginalPromptSubmitted':bool(render_prompt and template['prompt'] in render_prompt)}
                if not any(item is result for item in task['results']):task['results'].append(result)
                save(task)
                review(task,result,source);save(task)
                if render_prompt:automatic_image_correction(task,result,render_prompt,retry_refs,source,fidelity_source=fidelity_source)
        elif req['mode']=='repair':
            repair_refs=req['references']
            if req.get('generatedColourVariant'):
                import generated_colour_variant as variants
                if req['generatedColourVariant'].get('version')==variants.TARGET_PRIMARY_VERSION:
                    import target_primary_colour as primary
                    primary.inherit(task,get,save)
                if req['generatedColourVariant'].get('version')==variants.WITNESS_VERSION:
                    import colour_witness_revision as revision,material_colour_witness as witness
                    revision.inherit(task,get,save)
                    if not task.get('targetMaterialWitness'):
                        task['targetMaterialWitness']=witness.create(req['references'][1],req['referenceSha256'][1],asset,cache,json_model);save(task)
                    witness.assert_witness(task['targetMaterialWitness'],req['references'][1],req['referenceSha256'][1],asset)
                if req['generatedColourVariant'].get('version')in(variants.NEXT_VERSION,variants.WITNESS_VERSION,variants.TARGET_PRIMARY_VERSION) and not task.get('targetAppearance'):
                    import source_detail_contract as detail_contract
                    task['targetAppearance']=detail_contract.observe([req['references'][1]],[req['referenceSha256'][1]],json_model);save(task)
                prompt=variants.compile_prompt(req,appearance=task.get('targetAppearance'),witness=task.get('targetMaterialWitness'));repair_refs=variants.references(req)
                if req['generatedColourVariant'].get('version')==variants.WITNESS_VERSION:repair_refs.append(task['targetMaterialWitness']['url'])
                task['officialRepair']={'compiledPrompt':prompt,'generatedColourVariant':req['generatedColourVariant'],'needOptimize':False};save(task)
            elif req.get('reusedRepairPrompt'):
                task['officialRepair']=req['reusedRepairPrompt'];task['reusedPromptFromTaskId']=req['reusedRepairTaskId']
                prompt=task['officialRepair']['compiledPrompt'];save(task)
            elif req.get('repairTemplateId'):
                import official_image_templates as library
                prompt,expert=library.expert_prompt(req['repairTemplateId'],req['brief'],
                    [__import__('visual_studio').encode_reference(r) for r in req['references']],
                    req.get('repairSize',''),objects=req.get('repairObjects'),
                    need_optimize=req.get('repairRequestedOptimize',False),image_capabilities=req.get('repairCapabilities'))
                task['officialRepair']=expert;save(task)
            else:
                import repair_prompt_pipeline
                prompt,expert=repair_prompt_pipeline.compile_repair(
                    {'id':None,'name':req['editTask'],'config':{'prompt':'','systemPrompt':prompts.EDIT_TASKS[req['editTask']]}},
                    req['brief'],[__import__('visual_studio').encode_reference(r) for r in req['references']],
                    req.get('repairSize',''),objects=req.get('repairObjects'),
                    need_optimize=req.get('repairRequestedOptimize',False),image_capabilities=req.get('repairCapabilities'))
                task['officialRepair']=expert;save(task)
            if req.get('preserveSourcePixels'):
                import image_source_layers
                result=image_source_layers.repair(task,prompt,req['references'],paid_image)
            else:
                result=paid_image(task,prompt,repair_refs)
            task['results'].append(result);save(task);review(task,result,req['references'][0])
            if not req.get('preserveSourcePixels'):automatic_image_correction(task,result,prompt,repair_refs,req['references'][0])
        else:
            from colour_transfer import transfer
            opt=req['options'];source,_=asset(req['references'][0])
            if opt.get('autoMask') is True:
                import garment_colour_mask
                protection=asset(opt['protected'])[0] if opt.get('protected') else Image.new('L',source.size)
                mask,receipt=garment_colour_mask.prepare(source,opt['garmentKind'],protected=protection)
                mask_url=cache(mask)['url']
                task['selection']={'mask':mask_url,'receipt':receipt};save(task)
            else:
                mask_url=opt['mask'];mask,_=asset(mask_url)
            target=tuple(int(opt['target'][i:i+2],16) for i in (1,3,5))
            if opt.get('colourRenderer')=='official-glsl':
                from official_colour_result import validate
                output,_=asset(opt['renderedImage'])
                stats=validate(source,mask,output,opt['shaderReceipt'])
                task['originalShaderReceipt']=opt['shaderReceipt']
            else:
                output,stats=transfer(source,mask,target,
                    protected=asset(opt['protected'])[0] if opt.get('protected') else None,
                    reference=asset(opt['referencePhoto'])[0] if opt.get('referencePhoto') else None,
                    reference_mask=asset(opt['referenceMask'])[0] if opt.get('referenceMask') else None)
            local=({'url':opt['renderedImage'],'sha256':asset(opt['renderedImage'])[1]} if opt.get('colourRenderer')=='official-glsl' else cache(output))
            result={'index':0,'image':local['url'],'raw':local['url'],'sha256':local['sha256'],
                    'stats':stats,'aspectValid':True}
            task['results'].append(result);save(task)
            task['status']='reviewing';save(task)
            import image_tools
            verified=image_tools.colour_review(task['productId'],req['references'][0],mask_url,local['url'],opt['target'],
                quality_check_id=opt.get('qualityCheckId'),selection_task_id=opt.get('selectionTaskId'),product_name=task.get('productName',''))
            task['colourVerification']=verified
            result['review']={**verified,'blocking':verified.get('blocking',True),'identityPreserved':verified.get('identityPreserved',False)}
            save(task)
            if opt.get('polish') is True and verified.get('passed') is not True:
                task['polishSkipped']={'reason':'初始换色未通过，未付费修整不合格选区或颜色','issues':verified.get('issues',[])};save(task)
            if opt.get('polish') is True and verified.get('passed') is True:
                refs=[local['url'],req['references'][0],mask_url]
                polished=paid_image(task,prompts.compile_edit('colour-polish',req['brief']),refs)
                # Native mask support is unverified. Composite only the explicit
                # selection back to the original, so model drift cannot escape it.
                generated,_=asset(polished['raw'])
                if generated.size!=source.size:generated=generated.resize(source.size,Image.Resampling.LANCZOS)
                effective=mask.convert('L')
                if opt.get('protected'):
                    from PIL import ImageChops
                    effective=ImageChops.subtract(effective,asset(opt['protected'])[0].convert('L'))
                merged=Image.composite(generated.convert('RGB'),source.convert('RGB'),effective)
                if 'A' in source.getbands():merged.putalpha(source.getchannel('A'))
                polished['image']=cache(merged)['url'];polished['localBase']=local['url']
                polished['rawModelOutput']=polished['raw'];polished['raw']=polished['image']
                polished['aspectValid']=True
                task['results'].append(polished);save(task)
                # This is a new image. The initial GPU approval cannot approve
                # a generated repair, nor can ordinary source-hue QC judge it.
                final_check=image_tools.colour_review(task['productId'],req['references'][0],mask_url,polished['image'],opt['target'],
                    selection_task_id=opt.get('selectionTaskId'),product_name=task.get('productName',''))
                polished['review']=final_check;task['polishColourVerification']=final_check;save(task)
        if req.get('lifestyleVarietyPolicy'):
            from lifestyle_variety import review_set
            task['status']='reviewing';save(task)
            task['lifestyleSetReview']=(__import__('consistent_lifestyle').review_set(task,json_model)if req.get('lifestyleModelPolicy')else review_set(task,json_model));save(task)
        blocking=bool(task.get('lifestyleSetReview',{}).get('blocking')) or any(not r.get('aspectValid',True) or r.get('review',{}).get('blocking') or not r.get('review',{}).get('identityPreserved',False) for r in task['results'])
        task.update(status='needs_revision' if blocking else 'completed',completed=time.time())
        task.pop('pending',None);save(task)
    except Exception as error:
        # Preserve actual outputs and provider handles, and never retry a paid
        # call merely because a response or review failed.
        task.update(status='submission_unknown' if task.get('status')=='submitting' else 'failed',error=str(error)[:2000])
        save(task)
    finally:
        with LOCK:ACTIVE.discard(task_id)


def launch(task_id):
    with LOCK:
        if task_id in ACTIVE:return
        ACTIVE.add(task_id)
        threading.Thread(target=process,args=(task_id,),daemon=True,name='image-engine-'+task_id[:8]).start()


def poll(task_id):
    """Read/reconcile an existing task only; never starts another generation."""
    task=get(task_id)
    if task_id not in ACTIVE and task.get('leaseUntil',0)<time.time() and (
            task['status'] not in TERMINAL or task['status'] in ('interrupted','submission_unknown')):
        import image_provider
        handle=task.get('providerJobId') if task.get('status')=='generating' else None
        if not handle and task.get('pending'):
            with closing(image_provider.storage()) as c:
                row=c.execute('SELECT id FROM submission_attempts WHERE json_extract(body,\'$.imageEngineTaskId\')=? AND slot=? ORDER BY rowid DESC LIMIT 1',
                              (task['id'],task['pending'].get('slot'))).fetchone()
            if row:handle=row[0]
        if handle:
            snapshot=image_provider.poll({'id':handle})
            task['providerSnapshot']=snapshot
            if snapshot.get('status')=='completed' and snapshot.get('images'):
                if not any(r.get('providerJobId')==snapshot['id'] for r in task['results']):
                    first=(snapshot.get('assets') or [{}])[0];raw=first.get('sourceAsset') or first
                    task['results'].append({'index':len(task['results']),'providerJobId':snapshot['id'],
                        'image':snapshot['images'][0],'raw':raw.get('url') or snapshot['images'][0],
                        'recovered':True,'reviewPending':True})
        task.update(status='interrupted',error='工作进程曾中断；已查询并保存原任务可恢复结果，未重新生图；剩余图位与质检需要明确的后续任务')
        save(task)
    return task
