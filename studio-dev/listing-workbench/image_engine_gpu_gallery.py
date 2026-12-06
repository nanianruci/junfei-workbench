"""Verify existing GPU outputs against their checked master and real colour source."""
import hashlib,io,json
from pathlib import Path
from PIL import Image,ImageOps


def verify(task,result,master_result,product,colour,groups):
    import image_engine as engine,image_tools,variant_colours
    from official_colour_result import validate
    request=task.get('request')or{};opt=request.get('options')or{}
    if (task.get('productId')!=product['id']or task.get('status')!='completed'
        or request.get('mode')!='colour'or request.get('count')!=1 or opt.get('polish')is not False
        or opt.get('colourRenderer')!='official-glsl'or len(task.get('results',[]))!=1):
        raise ValueError('GPU图库仅采用当前商品已有的完整原滤镜成图')
    original,original_sha=engine.asset(opt.get('originalSource'));master,master_sha=engine.asset(master_result['image'])
    if original_sha!=master_sha or original.size!=master.size or original.convert('RGBA').tobytes()!=master.convert('RGBA').tobytes():
        raise ValueError('GPU成图未绑定当前母版图位')
    source,_=engine.asset(request['references'][0]);mask,_=engine.asset(opt.get('mask'));output,output_sha=engine.asset(opt.get('renderedImage'))
    if source.size!=master.size or source.convert('RGBA').tobytes()!=master.convert('RGBA').tobytes():raise ValueError('GPU规范化源图与母版像素不一致')
    if result.get('image')!=opt.get('renderedImage')or result.get('raw')!=result['image']or result.get('sha256')!=output_sha:
        raise ValueError('GPU结果与实际滤镜输出不一致')
    stats=validate(source,mask,output,opt.get('shaderReceipt'))
    if stats.get('outsideChangedPixels')!=0 or stats.get('alphaChangedPixels')!=0:raise ValueError('GPU结果改变了选区外像素或原alpha')
    verified=image_tools.verified_colour({'source':request['references'][0],'mask':opt['mask'],
        'renderedImage':opt['renderedImage'],'target':opt['target'],'qualityCheckId':opt.get('qualityCheckId')},product['id'])
    if (verified.get('passed')is not True or verified.get('blocking')is not False or verified.get('issues')
        or any(verified.get(k)is not True for k in('selectionComplete','protectedPartsPreserved','identityPreserved','materialPreserved','colourPlausible'))
        or result.get('review')!=verified):raise ValueError('GPU完整独立换色检查未通过或记录已变化')
    selection=image_tools.get(opt.get('selectionTaskId'))
    qc=image_tools.get(opt.get('qualityCheckId'))
    image_tools.selected_receipt({'source':request['references'][0],'mask':opt['mask'],'selectionTaskId':selection['id']},
        {'productId':product['id'],'garmentKind':qc['garmentKind']})
    if selection['result']['receipt'].get('accepted')is not True or selection['result']['receipt'].get('verified')is not True:
        raise ValueError('GPU源选区缺少真实独立验收')
    reference_url=qc.get('inputs',{}).get('reference')
    if not reference_url:raise ValueError('GPU检查没有绑定真实目标照片')
    reference,_=engine.asset(reference_url);actual=reference.convert('RGBA');matches=[]
    for row in product.get('supplierColorReferences',[]):
        if not variant_colours.has_reference(groups[colour],row.get('url')):continue
        file=Path(row.get('localSourceFile',''))
        if not file.is_file():continue
        raw=file.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=row.get('sha256'):raise ValueError('当前真实供应商色样原文件已变化')
        with Image.open(io.BytesIO(raw))as image:source_ref=ImageOps.exif_transpose(image).convert('RGBA')
        if source_ref.size==actual.size and source_ref.tobytes()==actual.tobytes():matches.append(row['sha256'])
    if len(set(matches))!=1:raise ValueError('GPU目标色样不匹配当前颜色真实源图')
    return {'method':'checked-master-original-glsl-colour','masterImageSha256':master_sha,
        'outputSha256':output_sha,'selectionTaskId':selection['id'],'qualityCheckId':qc['id'],
        'targetReferenceSha256':matches[0],'originalShaderValidated':True,'outsideChangedPixels':0,'alphaChangedPixels':0,
        'templateLayoutSource':'checked_master_identical_geometry','newProviderImageGenerated':False,'humanReviewed':False}
