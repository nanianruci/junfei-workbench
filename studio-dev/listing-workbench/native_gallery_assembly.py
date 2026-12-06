"""Assemble existing native leaves, then independently check the complete gallery."""
import copy
import hashlib
import json
import time
import uuid
from contextlib import closing
from PIL import Image
from image_engine_suite_revision import digest, passed, ORDER


def verify_source_layer(row, engine):
    if row.get('productionMethod')=='verified-selected-person-source-scene-v1':
        return __import__('lifestyle_source_person_scene').verify_result(row,engine)
    if row.get('productionMethod')=='verified-source-detail-layout-v1':
        return __import__('source_detail_layout_rework').verify_result(row,engine)
    import image_source_layers as layers
    origin = engine.get(row['originTaskId'])
    candidate = next(r for r in origin['results'] if r['index']==row['originResultIndex'])
    if origin['status']!='completed' or candidate.get('productionMethod')!=layers.VERSION or candidate['image']!=row['image']:
        raise ValueError('原片细节任务或成图已变化')
    source, sha = engine.asset(candidate['source'])
    if sha!=candidate['sourceSha256'] or candidate['rawModelOutput']!=candidate['source']:
        raise ValueError('原片细节来源不符或包含未核实的生成背景')
    foreground, alpha, mask, receipt = layers.prepare(source,sha,origin['request']['fidelityPolicy']['garmentKind'])
    expected, _, placements = layers.compose(source,Image.new('RGB',(1600,1600),'white'),candidate['shot']['sourceLayers'],foreground,alpha,mask)
    actual, _ = engine.asset(row['image'])
    if expected.tobytes()!=actual.convert('RGB').tobytes() or placements!=candidate['sourcePlacements']:
        raise ValueError('成图不等于真实原片图层合成')
    return {'sourceTaskId':origin['id'],'sourceSha256':sha,'pixelsReconstructed':True,'garmentPixelsGenerated':False}


def start(data, product, engine):
    import image_engine_gallery as gallery
    scope=data.get('assembleNativeGallery')
    if set(data)!={'productId','assembleNativeGallery'} or data['productId']!=product['id'] or not isinstance(scope,dict) or set(scope)not in ({'mainTaskId','detailTaskId','sceneTaskId','sizeTaskId'},{'mainTaskId','detailTaskId','sceneTaskId','sizeTaskId','replacementSceneTaskId'}):
        raise ValueError('七图原任务组合参数无效')
    rid=hashlib.sha256(('native-gallery-assembly-v1:'+product['id']+':'+digest(scope)).encode()).hexdigest()
    with engine.LOCK,closing(engine.db())as conn:
        previous=conn.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
        if previous:return json.loads(previous[0])
        leaves={key:engine.get(value)for key,value in scope.items()}
        for key,task in leaves.items():
            expected={'mainTaskId':1,'detailTaskId':2,'sceneTaskId':3,'sizeTaskId':1,'replacementSceneTaskId':1}[key]
            technical_scene=key=='sceneTaskId' and task['status']=='needs_revision' and 'replacementSceneTaskId'in leaves and all(
                passed(row)or row.get('review',{}).get('semanticReview',{}).get('blocking')is False and all(str(issue).startswith('Technical composition gate:')for issue in row['review'].get('issues',[]))for row in task['results'][:2])
            if task['productId']!=product['id'] or task['status']!='completed' and not technical_scene or task.get('pending') or len(task['results'])!=expected or not technical_scene and not all(passed(row)for row in task['results']):
                raise ValueError('所有原图位必须完整过检并有确定回执')
            engine.assert_assets(task)
        scene=leaves['sceneTaskId'];main=leaves['mainTaskId'];size=leaves['sizeTaskId']
        if scene['request'].get('lifestyleModelPolicy')!='same-model-distinct-scenes-v1':
            raise ValueError('三张原模板场景须通过同一模特整组复核')
        hashes=main['request']['referenceSha256']
        if any(leaf['request']['referenceSha256']!=hashes for leaf in leaves.values()):raise ValueError('七图必须绑定同序真实原片')
        recipe=copy.deepcopy(scene['request'])
        components=(product.get('packageContentsEvidence')or{}).get('components',[])
        if (product.get('packageContentsEvidence')or{}).get('quantity')!=2 or not any('上衣'in str(c)for c in components)or not any('裤'in str(c)for c in components):raise ValueError('缺少两件实际售卖服装依据')
        recipe.update(count=7,nativeMainMeasurementPolicy='original-parser-input-v1',compositionGarmentKind='set')
        if not recipe['apparelSuite'].get('consistency',{}).get('modelReference'):
            selected=scene['results'][0]['image']
            recipe['apparelSuite']['consistency']={'modelReference':{'url':selected,'sha256':engine.asset(selected)[1]}}
            recipe['modelSelectionDisclosure']='First returned template wearer selected for the final gallery; earlier preview wearer is superseded.'
        for name in ('sourceAnalysisServiceRetry',):recipe.pop(name,None)
        recipe['apparelSuite']['sizeChart']=copy.deepcopy(size['request']['apparelSuite']['sizeChart'])
        recipe['apparelSuite']['counts']={'white':1,'seller':2,'ins':3,'size':1}
        recipe['nativeGalleryAssembly']={'leaves':scope,'leafDigests':{k:digest(v)for k,v in leaves.items()}}
        gallery.size_checked(product,recipe['apparelSuite'],gallery.variant_colours.catalog(product))
        rows=[]
        for leaf in [main,leaves['detailTaskId'],scene,size]:
            for result_number,original in enumerate(leaf['results']):
                if leaf is scene and result_number==2 and 'replacementSceneTaskId'in leaves:
                    leaf=leaves['replacementSceneTaskId'];original=leaf['results'][0]
                row=copy.deepcopy(original)
                row.update(index=len(rows),originTaskId=leaf['id'],originResultIndex=original['index'])
                row['shot']=copy.deepcopy(original['shot']);row['shot']['index']=row['index']
                if row['index'] in (1,2):row['sourceLayoutReview']=True
                rows.append(row)
        if [row['shot']['apparelKind']for row in rows]!=ORDER:raise ValueError('组合七图图种顺序不符')
        recipe['assetSha256']={row['image']:engine.asset(row['image'])[1]for row in rows}
        task={'id':uuid.uuid4().hex,'productId':product['id'],'productName':product['name'],'requestId':rid,'signature':digest(recipe),'status':'queued','created':time.time(),
            'request':recipe,'results':rows,'plan':{'shots':[r['shot']for r in rows]},'sourceDetailContract':copy.deepcopy(main['sourceDetailContract']),
            'lifestyleSetReview':copy.deepcopy(scene.get('lifestyleSetReview')),'humanReviewed':False}
        engine.require_codex();engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])


def execute(task, engine):
    scope=task['request']['nativeGalleryAssembly']
    if task.get('assemblyReviewStarted'):raise ValueError('组合复核已经开始，先核对原回执')
    for key,tid in scope['leaves'].items():
        if digest(engine.get(tid))!=scope['leafDigests'][key]:raise ValueError('原图位任务已变化')
    task['assemblyReviewStarted']=True;engine.save(task)
    for row in task['results']:
        if task.get('contextRecoveryFrom')and row['index']not in(1,2):continue
        if row['index'] in (1,2,3,4,5):
            if row['index']in(1,2):verify_source_layer(row,engine)
            row['priorSourceLayerReview']=copy.deepcopy(row['review'])
            engine.review(task,row,task['request']['references'][row['shot']['sourceIndex']])
            engine.save(task)
    if not task.get('contextRecoveryFrom'):
        from consistent_lifestyle import review_set
        task['lifestyleSetReview']=review_set(task,engine.json_model)
    task.update(status='completed'if all(passed(row)for row in task['results'])and task['lifestyleSetReview'].get('blocking')is False else'needs_revision',completed=time.time())
    engine.save(task)


def recover_context(data,product,engine):
    parent=engine.get(data['completeNativeGalleryContext'])
    if set(data)!={'productId','completeNativeGalleryContext'}or product['id']!=data['productId']or parent['productId']!=product['id']:
        raise ValueError('组合图位语境接续参数无效')
    rid=hashlib.sha256(('native-gallery-role-context-v1:'+parent['id']).encode()).hexdigest()
    with engine.LOCK,closing(engine.db())as conn:
        prior=conn.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
        if prior:return json.loads(prior[0])
        if parent['status']!='needs_revision'or parent.get('contextRecoveryFrom')or not parent['request'].get('nativeGalleryAssembly')or parent.get('pending'):
            raise ValueError('只接续已返回且存在错误图位语境的组合检查')
        failures=[r for r in parent['results']if not passed(r)]
        if not failures or any(r['index']not in(1,2)for r in failures):raise ValueError('组合包含其他未通过图位')
        if parent.get('lifestyleSetReview',{}).get('blocking')is not False:raise ValueError('三张同模特场景整组未通过')
        task=copy.deepcopy(parent)
        task.update(id=uuid.uuid4().hex,requestId=rid,status='queued',created=time.time(),contextRecoveryFrom=parent['id'])
        task.pop('assemblyReviewStarted',None)
        task['priorAssemblyChecks']=copy.deepcopy(parent['results'])
        engine.require_codex();engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])
