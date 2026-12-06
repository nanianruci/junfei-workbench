"""Content-bound handoff of checked native template galleries; no generation.

This consumes original engine/provider ledgers. Client handles or completion alone
never approve files, colours, templates, size data, children or publication.
"""
import copy,csv,hashlib,io,json,re,zipfile
from PIL import Image
import image_engine as engine
import image_provider
import variant_colours
import image_composition
import generated_gallery
import supplier_variants

VERSION='engine-checked-gallery-v1'
ORDER=['white','seller','seller','ins','ins','ins','size']
SHARED_SECONDARY='colour-main-shared-secondary-v1'
# The original suite recorder defaults to lifestyle before details. Keep its
# result indexes and receipts, and assemble the delivery using the required order.
LEGACY_MASTER_ORDER=['white','ins','ins','ins','seller','seller','size']

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def product_truth(product):
    keys=('id','sku','name','cat','style','material','features','dimensions','colorNames','sizeNames','packageContents','packageContentsEvidence',
        'sourceUrl','masterColor','supplierColorReferences','supplierVariantCoverage','supplierSizeEvidence','assetColorBindings')
    return {**{k:product.get(k)for k in keys},'children':product.get('sourceImport',{}).get('amazon',{}).get('listingEligibleVariants')}

def source_hash(product,key,groups):
    hashes=set()
    for row in product.get('supplierColorReferences',[]):
        if variant_colours.has_reference(groups[key],row.get('url')):
            sha=row.get('sha256')
            if isinstance(sha,str)and re.fullmatch('[a-f0-9]{64}',sha):hashes.add(sha)
    if not hashes:raise ValueError('正式图片缺少当前颜色真实供应商原图SHA256')
    return hashes

def reviewed(task,result):
    review=result.get('review')or{}
    if task.get('status')!='completed' or review.get('blocking')is not False or review.get('identityPreserved')is not True or review.get('issues'):
        raise ValueError('图片原任务或独立质检未通过，不能交付')
    if result.get('aspectValid')is not True:raise ValueError('图片原比例检查未通过')

def template_checked(result):
    template=result.get('shot',{}).get('officialTemplate')
    if not template:raise ValueError('细节和种草图缺少原模板绑定')
    proof=result.get('templateExecution')or{}
    if proof.get('mode')=='source-pixel-layout' and result.get('sourceLayoutReview'):
        __import__('native_gallery_assembly').verify_source_layer(result,engine)
        if result['review'].get('templateFollowed') is not True:raise ValueError('原片细节布局未通过原模板复核')
        original=__import__('official_image_templates').get(template['id'])
        if original['asset']['sha256']!=template.get('originalSha256') or original['modelPrompts'][0]!=template['prompt']:raise ValueError('原片模板依据已变化')
        return
    if (proof.get('policy')!='official-artwork-v1' or proof.get('artworkReferenceSubmitted')is not True
        or proof.get('completeOriginalPromptSubmitted')is not True or proof.get('templateId')!=template['id']
        or proof.get('imageSha256')!=template['sha256'] or proof.get('promptSha256')!=template['promptSha256']
        or result['review'].get('templateFollowed')is not True):
        raise ValueError('模板配图、完整原文或实际执行检查不完整')
    import official_image_templates as library
    original=library.get(template['id'])
    if (original['asset']['sha256']!=template.get('originalSha256')
        or original['modelPrompts'][0]!=template['prompt']
        or hashlib.sha256(template['prompt'].encode()).hexdigest()!=template['promptSha256']
        or engine.asset(template['url'])[1]!=template['sha256']):
        raise ValueError('原模板资产或原文已改变')

def provider_checked(result,jobs):
    if result.get('productionMethod')==__import__('commercial_image_review').METHOD:
        return __import__('commercial_image_review').verify_photo(result,engine)
    if result.get('productionMethod')=='verified-selected-person-source-scene-v1':
        return __import__('lifestyle_source_person_scene').verify_result(result,engine)
    if result.get('productionMethod')=='verified-source-detail-layout-v1':
        return __import__('source_detail_layout_rework').verify_result(result,engine)
    if result.get('productionMethod')=='original-product-layers-v7-confident-source-boundaries':
        return __import__('native_gallery_assembly').verify_source_layer(result,engine)
    if result.get('productionMethod')=='verified-source-pixel-main-v1':
        import image_engine_source_main
        return image_engine_source_main.verify_result(result,engine)
    jid=result.get('providerJobId');job=jobs.get(jid)
    if not job or job.get('status')!='completed':raise ValueError('原模型回执未完成')
    urls=list(job.get('images')or[])
    for asset in job.get('assets')or[]:
        urls.extend([asset.get('url'),(asset.get('sourceAsset')or{}).get('url')])
    original=result.get('rawModelOutput')or result.get('raw')
    if original not in urls or engine.asset(original)[1]!=result.get('rawSha256'):
        raise ValueError('原模型成图与提供方回执/字节哈希不一致')

def current_size_evidence(product):
    from ivyea_pipeline import project_size_chart
    supplier=product.get('supplierSizeEvidence')or{}
    if isinstance(supplier,dict) and supplier.get('rows') and supplier.get('sourceUrl') and supplier.get('sha256'):
        return supplier
    return project_size_chart(product,[]) or {}


def size_checked(product,recipe,groups,master=None):
    chart=recipe.get('sizeChart')or{};evidence=current_size_evidence(product)
    original_chart=chart
    if master and master.get('returnedSizeSourceBinding'):
        chart=__import__('returned_size_source_binding').effective_chart(master,product,engine)
    columns=evidence.get('columns')or[];rows=evidence.get('rows')or[]
    expected=[{'size':row[0],**dict(zip(columns[1:],row[1:]))}for row in rows]
    if (not rows or chart.get('columns')!=columns or chart.get('rows')!=expected
        or chart.get('units')!=evidence.get('units') or chart.get('source')!=(evidence.get('sourceUrl') or evidence.get('sourcePage') or evidence.get('sourceImage'))
        or (chart.get('sourceEvidence')or{}).get('sha256')!=evidence.get('sha256')
        or not re.fullmatch('[a-f0-9]{64}',str(evidence.get('sha256','')))):
        raise ValueError('共用尺码图未绑定当前商品真实数值、来源及SHA')
    sizes={supplier_variants._size(c['size'])for g in groups.values()for c in g['children']}
    if not sizes.issubset({supplier_variants._size(row[0])for row in rows}):raise ValueError('真实尺码表没有覆盖全部拟售尺码')
    return original_chart

def master_results(master, shared_secondary):
    shots=(master.get('plan') or {}).get('shots') or []
    results=master.get('results') or []
    kinds=[shot.get('apparelKind') for shot in shots]
    if [result.get('index') for result in results]!=list(range(7)):
        raise ValueError('首色七图缺失或顺序重复')
    if kinds==ORDER:
        return results
    if shared_secondary and kinds==LEGACY_MASTER_ORDER and all(
            result.get('shot',{}).get('apparelKind')==kind for result,kind in zip(results,kinds)):
        return [results[index] for index in (0,4,5,1,2,3,6)]
    raise ValueError('七图图种/图序不符合当前合同')

def freeze(data,product,*,master_only=False):
    if (not isinstance(data,dict)or not {'masterTaskId','masterColorKey','variants'}.issubset(data)
        or set(data)-{'masterTaskId','masterColorKey','variants','qualityAcceptance','deliveryProfile','variantImagePolicy'}):
        raise ValueError('正式模板图库参数无效')
    variant_policy=data.get('variantImagePolicy')
    if variant_policy not in (None,SHARED_SECONDARY):raise ValueError('未知的颜色配图策略')
    shared_secondary=variant_policy==SHARED_SECONDARY
    if shared_secondary and data.get('qualityAcceptance') is not None:raise ValueError('共用附图模式保留原质检，不接受豁免')
    delivery_profile=data.get('deliveryProfile')
    if delivery_profile not in(None,'jpeg95-no-resize-v1','jpeg85-no-resize-v1'):raise ValueError('未知的正式图库交付编码')
    from image_quality_acceptance import Acceptance
    acceptance=Acceptance(data.get('qualityAcceptance'),product['id'])
    groups=variant_colours.catalog(product)
    if not groups or any(not g['ready']for g in groups.values()):raise ValueError('真实颜色、货源或子SKU资料不齐全')
    key=variant_colours.resolve(groups,product.get('masterColor'))
    if data['masterColorKey']!=key:raise ValueError('母版颜色与当前产品不同')
    master=engine.get(data['masterTaskId']);req=master.get('request')or{};recipe=req.get('apparelSuite')or{}
    if (master.get('productId')!=product['id'] or master.get('status')!='completed' or req.get('count')!=7
        or req.get('mode')!='suite' or req.get('preserveSourcePixels') or not req.get('referenceSha256')
        or req['referenceSha256'][0]not in source_hash(product,key,groups)):
        raise ValueError('当前首色七图原任务、颜色或真值原图未核实')
    source_contract=None;source_contract_proof=None
    if req.get('sourceDetailPolicy'):
        from suite_source_contract import resolve as resolve_source_contract
        source_contract,source_contract_proof=resolve_source_contract(master,engine)
    results=master_results(master,shared_secondary)
    chart=size_checked(product,recipe,groups,master)
    set_review=master.get('lifestyleSetReview')or{}
    if (req.get('lifestyleVarietyPolicy')!='distinct-template-presentation-v1' or set_review.get('blocking')is not False
        or set_review.get('issues')or len(set_review.get('pairs',[]))!=3
        or any(any(p.get(k)is not True for k in ('sceneDistinct','modelSame'if req.get('lifestyleModelPolicy')else'modelDistinct','presentationDistinct'))for p in set_review['pairs'])):
        raise ValueError('三张种草实际逐对检查未通过')
    jobs={j['id']:j for j in image_provider.jobs()['jobs']};selected={};proofs=[]
    def item(task,result,slot,*,released=None,gpu=None,native_main=None):
        if task.get('productId')!=product['id']:raise ValueError('成图属于其他商品')
        if task.get('request',{}).get('sourceDetailPolicy'):
            import source_detail_contract as details
            if any(result.get('review',{}).get(k)is not True for k in details.FLAGS):raise ValueError('正式图库的真实原图细节检查未通过')
        if released is None:reviewed(task,result)
        if slot!=6 and gpu is None:provider_checked(result,jobs)
        raw=image_provider.local_image(result['image']);info=generated_gallery.inspect(raw)
        native_input=slot==0 and task.get('request',{}).get('nativeMainMeasurementPolicy')=='original-parser-input-v1'
        image_composition.require(raw,slot=slot,product=product,detail=slot in(1,2),size_chart=slot==6,**({'native_input':True}if native_input else{}))
        delivered,delivery=generated_gallery.prepare_delivery(raw,profile=delivery_profile)if delivery_profile else generated_gallery.prepare_delivery(raw)
        import source_main_measurement
        __import__('commercial_image_review').bind_delivery(task,result,raw,delivered,delivery)
        source_main_measurement.bind_delivery(raw,delivered,delivery,engine)
        proof={'taskId':task['id'],'resultIndex':result['index'],'sourceSha256':info['sha256'],
            'resultDigest':digest(result),'requestDigest':digest(task['request']),'slot':slot,'image':result['image'],'humanReviewed':False,
            'reviewScope':'draft_only','status':'awaiting_manual','productionApproved':False,
            'providerJobId':result.get('providerJobId'),'review':copy.deepcopy(result['review'])}
        if native_input:proof['nativeMainMeasurementPolicy']='original-parser-input-v1'
        if result.get('productionMethod')=='verified-source-pixel-main-v1':proof['originalSourceMainProvenance']=copy.deepcopy(result['sourcePixelMainProof'])
        if result.get('productionMethod')==__import__('commercial_image_review').METHOD:proof['originalPhotoCommercialProvenance']=copy.deepcopy(result['sourcePhotoProof'])
        if __import__('commercial_image_review').policy(task):proof['commercialImageReviewPolicy']=copy.deepcopy(__import__('commercial_image_review').policy(task))
        if released is not None:
            proof.update(qualityAcceptance=copy.deepcopy(released),status='user_directed_release',reviewScope='user_authorized_image_exception')
        if gpu is not None:proof['gpuProvenance']=copy.deepcopy(gpu)
        if native_main is not None:proof['nativeMainProvenance']=copy.deepcopy(native_main)
        proofs.append(proof)
        return delivered,{**delivery,**proof,'sha256':delivery['sha256'],'mime':delivery['mime'],'engineSourceSha256':info['sha256']}
    selected[key]=[]
    for slot,result in enumerate(results):
        if slot in(1,2,3,4,5):template_checked(result)
        if slot==6 and (result.get('productionMethod')!='verified-size-data-typesetting' or result.get('sharedAcrossAllVariants')is not True
            or result.get('sizeDataSha256')!=hashlib.sha256(json.dumps(chart,sort_keys=True,ensure_ascii=False).encode()).hexdigest()):
            raise ValueError('第7张不是当前真实数据确定排版的共用尺码图')
        native_main=None
        if slot==0 and req.get('referenceMainSuiteRecovery'):
            native_main=__import__('reference_main_suite_recovery').verify_main_result(master,result,product,engine)
        selected[key].append(item(master,result,slot,native_main=native_main))
    if master_only:
        if len({info['sha256'] for _,info in selected[key]})!=7:
            raise ValueError('母版七图存在重复成图')
        return
    variants=data['variants']
    if (not isinstance(variants,list)or any(not isinstance(v,dict)or set(v)!={'colorKey','slots'}for v in variants)
        or len(variants)!=len(groups)-1 or {v['colorKey']for v in variants}!=set(groups)-{key}):
        raise ValueError('颜色套图必须精确覆盖全部其余可刊登颜色')
    for variant in variants:
        colour=variant['colorKey'];slots=variant['slots']
        required_slots=1 if shared_secondary else 6
        if not isinstance(slots,list)or len(slots)!=required_slots:raise ValueError('共用附图模式每色仅提交1张真实颜色主图；旧模式须6张')
        selected[colour]=[]
        for slot,handle in enumerate(slots):
            if not isinstance(handle,dict)or set(handle)!={'taskId','resultIndex'}:raise ValueError('颜色图位来源格式无效')
            task=engine.get(handle['taskId']);request=task.get('request')or{};v=request.get('generatedColourVariant')or{}
            rs=task.get('results')or[]
            if shared_secondary and slot==0 and request.get('mode')=='suite':
                if len(rs)!=1 or handle['resultIndex']!=rs[0].get('index'):raise ValueError('独立颜色主图来源不完整')
                from image_engine_shared_main import verify as verify_native_main
                native_main=verify_native_main(task,rs[0],product,colour,groups,engine,source_hash)
                selected[colour].append(item(task,rs[0],slot,native_main=native_main))
                continue
            if request.get('mode')=='colour':
                if len(rs)!=1 or handle['resultIndex']!=rs[0].get('index'):raise ValueError('GPU颜色图位来源不完整')
                from image_engine_gpu_gallery import verify
                gpu=verify(task,rs[0],results[slot],product,colour,groups)
                selected[colour].append(item(task,rs[0],slot,gpu=gpu))
                continue
            if (len(rs)!=1 or handle['resultIndex']!=rs[0].get('index') 
                or v.get('sourceResultIndex')!=slot or v.get('sourceSha256')!=selected[key][slot][1]['engineSourceSha256']
                or variant_colours.colour_key(v.get('targetColour'))!=colour
                or v.get('targetReferenceSha256')not in source_hash(product,colour,groups)):
                raise ValueError('颜色图位未绑定当前母版、真实目标色样或对应图位')
            if v.get('sourceTaskId')!=master['id']:
                import image_master_lineage
                image_master_lineage.require_unchanged(master,v,slot,engine)
            from generated_colour_variant import REQUIRED
            review=rs[0].get('review')or{}
            if v.get('version')in('source-grounded-colour-variant-v3','source-grounded-target-witness-v4','target-primary-colour-variant-v1'):
                import source_detail_contract as details
                details.assert_contract(v.get('sourceDetailContract'),req['referenceSha256'])
                if any(review.get(k)is not True for k in details.FLAGS):raise ValueError('颜色图库的真实原图细节检查未通过')
            if v.get('version')=='source-grounded-target-witness-v4':
                import material_colour_witness as witness,colour_witness_revision as revision
                witness.assert_witness(task.get('targetMaterialWitness'),request['references'][1],v['targetReferenceSha256'],engine.asset)
                revision.verify_inheritance(task,engine.get)
            if v.get('version')=='target-primary-colour-variant-v1':
                import target_primary_colour as primary
                if v.get('predecessor'):
                    prior=engine.get(v['predecessor']['taskId'])
                    if(primary.digest(primary.frozen(prior))!=v['predecessor']['digest']or task.get('automaticCorrections')!=prior.get('automaticCorrections')):raise ValueError('参考顺序接续改写了原失败或纠正记录')
                expected=[request['references'][1],request['references'][0]]+([v['template']['url']]if v.get('template')else[])
                if rs[0].get('references')!=expected:raise ValueError('真实目标主参考顺序未实际提交')
            required=REQUIRED+(('whiteBackgroundCorrect',)if slot==0 else('templateFollowed',))
            if type(review.get('blocking'))is not bool or any(type(review.get(k))is not bool for k in required):
                raise ValueError('生成颜色变体原必需质检记录不完整')
            released=acceptance.verify(task,rs[0],hashlib.sha256(image_provider.local_image(rs[0]['image'])).hexdigest())
            if released is None:
                if any(review[k]is not True for k in required):raise ValueError('生成颜色变体原必需质检未通过')
            selected[colour].append(item(task,rs[0],slot,released=released))
        if shared_secondary:
            # Reuse the original, independently checked master assets, not failed recolours.
            selected[colour].extend(selected[key][1:6])
        selected[colour].append(selected[key][6]) # Same delivery bytes and SHA, never recoloured.
    for rows in selected.values():
        if len({info['sha256']for _,info in rows})!=7:raise ValueError('不能用重复成图填充同色图库')
    acceptance.complete()
    binding={k:{'color':g['color'],'children':copy.deepcopy(g['children']),
        'imageSha256':[info['sha256']for _,info in selected[k]],'automatic':True,'humanReviewed':False}for k,g in groups.items()}
    record={'version':VERSION,'productId':product['id'],'truthSha256':digest(product_truth(product)),
        'masterPlanSha256':digest(master['plan']),'lifestyleReviewSha256':digest(set_review),
        'handles':copy.deepcopy(data),'proofs':proofs,'skuBindings':binding,'sharedSizeChartSha256':selected[key][6][1]['sha256'],
        'humanReviewed':False,'reviewScope':'draft_only','publicationAuthorized':False}
    if shared_secondary:
        record.update(variantImagePolicy=SHARED_SECONDARY,sharedSecondarySlots=list(range(1,7)),
            sharedSecondarySha256=[x[1]['sha256']for x in selected[key][1:]],
            sharedSecondaryColorKey=key,automaticRecolour=False)
    if req.get('sourceDetailPolicy'):
        record['sourceDetailContractSha256']=digest(source_contract)
        if source_contract_proof is not None:record['sourceDetailContractAssemblyProof']=source_contract_proof
    if master.get('returnedSizeSourceBinding'):
        record['returnedSizeSourceBinding']=copy.deepcopy(master['returnedSizeSourceBinding'])
    if acceptance.value is not None:
        record.update(qualityAcceptance=copy.deepcopy(acceptance.value),reviewScope='user_authorized_image_exception')
    record['contentSha256']=digest(record)
    plan={'_projectId':master['id'],'product_source_url':req['references'][0],
        'images':[{'shot_type':'white_main'if i==0 else'detail'if i in(1,2)else'lifestyle'if i in(3,4,5)else'size_chart',
                   'size_chart':i==6}for i in range(7)]}
    return record,{'selected':selected,'groups':groups,'plan':plan,'chartHash':selected[key][6][1]['sha256']}

def store_selection(product, selected, replace_sha=None):
    old=product.get('engineGallerySelection')
    if old and old!=selected and replace_sha!=old.get('contentSha256'):
        raise ValueError('已有不同正式图库，须明确原版本后替换')
    if product.get('generatedGallerySelection') and not old:
        raise ValueError('已有旧正式图库，不能从新入口静默覆盖')
    if old==selected:return False
    if old:product.setdefault('engineGalleryHistory',[]).append(old)
    product['engineGallerySelection']=selected
    return True

def resolve(product):
    old=product.get('engineGallerySelection')
    if not isinstance(old,dict)or old.get('version')!=VERSION:raise ValueError('尚未保存正式模板图库')
    if old.get('truthSha256')!=digest(product_truth(product)):raise ValueError('商品事实、色样或子SKU已变化，须重新核对图库')
    current,result=freeze(old.get('handles'),product)
    if current!=old:raise ValueError('成图、原任务或质检回执已变化，旧图库签名失效')
    return result

def summary(product):
    try:
        result=resolve(product)
        data={'productId':product['id'],'contentSha256':product['engineGallerySelection']['contentSha256'],
            'ready':True,'colors':len(result['groups']),'slotsPerColour':7,'humanReviewed':False,
            'images':[{'colorKey':key,'color':result['groups'][key]['color'],'slot':info['slot'],'url':info['image']}
                for key,rows in result['selected'].items()for _,info in rows],
            'source':'checked_native_template_engine','sharedSizeChartSha256':result['chartHash']}
        accepted=product['engineGallerySelection'].get('qualityAcceptance')
        if accepted:data.update(acceptanceMode='user_directed_release',qualityExceptionCount=len(accepted['artifacts']),source='user_authorized_template_engine')
        if product['engineGallerySelection'].get('variantImagePolicy')==SHARED_SECONDARY:
            data.update(variantImagePolicy=SHARED_SECONDARY,sharedSecondarySlots=list(range(1,7)),automaticRecolour=False)
        return data
    except (ValueError,OSError,KeyError)as error:return {'productId':product['id'],'ready':False,'reason':str(error),'humanReviewed':False}

def build_export(product,listing):
    import delivery_export,product_sku
    result=resolve(product);sku=product_sku.folder(product);prefix=sku+'/';buffer=io.BytesIO();manifest=[];files={}
    scoped,excluded=delivery_export.export_variant_scope(product);children=list(delivery_export.variant_rows(scoped,sku))
    if not children or not listing.get('title'):raise ValueError('文案或真实子SKU未齐全')
    shared_secondary=product['engineGallerySelection'].get('variantImagePolicy')==SHARED_SECONDARY
    shared_files={}
    with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED)as z:
        z.writestr(prefix+sku+'-listing.json',json.dumps(listing,ensure_ascii=False,indent=2))
        z.writestr(prefix+sku+'-listing.txt','\n\n'.join(k.upper()+'\n'+str(listing.get(k,''))for k in delivery_export.FIELDS))
        for key,rows in result['selected'].items():
            files[key]=[]
            for raw,info in rows:
                safe_key=re.sub('[^A-Za-z0-9_-]','_',key)[:50]+'-'+digest(key)[:8]
                name=prefix+safe_key+str(info['slot']+1).zfill(2)+('.png'if info['mime']=='image/png'else'.jpg')
                previous=shared_files.get(info['sha256'])if shared_secondary else None
                if previous is None:
                    z.writestr(name,raw)
                    if shared_secondary:shared_files[info['sha256']]=name
                else:name=previous
                files[key].append(name);manifest.append({**info,'file':name,'colorKey':key,'kind':'gallery'})
        output=io.StringIO();writer=csv.writer(output);writer.writerow(['parent_sku','sku','color','size','source_asin','main_image','generated_images','image_count','human_reviewed'])
        for child,color,english,size,source,status,asin in children:
            names=files[variant_colours.resolve(result['groups'],color)];writer.writerow([sku,child,color,size,asin,names[0],'|'.join(names),7,False])
        z.writestr(prefix+'variants.csv','\ufeff'+output.getvalue())
        z.writestr(prefix+'keyword-research.json',json.dumps(product.get('competitorResearch',{}),ensure_ascii=False))
        z.writestr(prefix+'review-research.json',json.dumps(product.get('reviewResearch',{}),ensure_ascii=False))
        image_manifest={'images':manifest,'missing':[],'reviewIssues':[],
            'reviewRequired':False,'parentSku':sku,'childSkuCount':len(children),'excludedVariants':excluded,
            'humanReviewed':False,'exportPurpose':'backup','engineGallerySelection':product['engineGallerySelection']}
        accepted=product['engineGallerySelection'].get('qualityAcceptance')
        if accepted:
            image_manifest.update(qualityAcceptance=copy.deepcopy(accepted),qualityIssuesAcceptedByUser=True,
                reviewIssues=[{'taskId':r['taskId'],'resultIndex':r['resultIndex'],
                    'originalReviewDigest':r['reviewDigest'],'issues':r['acknowledgedIssues'],
                    'disposition':'user_directed_release'}for r in accepted['artifacts']])
        z.writestr(prefix+'image-manifest.json',json.dumps(image_manifest,ensure_ascii=False,indent=2))
    return buffer.getvalue()
