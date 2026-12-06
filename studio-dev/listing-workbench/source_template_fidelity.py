"""Reuse verified source garment pixels for optional template chroma adjustment.

Missing local colour statistics never certify an output. The original supplied
references and full independent image/template/colour checks remain mandatory.
"""
import copy,hashlib

POLICY='verified-main-source-template-anchor-v1'


def can_retain_native(task,shot,error):
    request=task['request']
    if not shot.get('officialTemplate')or request.get('templateExecutionPolicy')!='official-artwork-v1':return False
    from source_suite_fidelity_resume import BOUNDARY_ERROR,DETAIL_SELECTION_ERROR,DETAIL_CONTOUR_ERROR
    if str(error)==BOUNDARY_ERROR:return True
    from garment_auto import EMPTY_MATERIAL_CORE
    return (str(error)in(EMPTY_MATERIAL_CORE,DETAIL_SELECTION_ERROR,DETAIL_CONTOUR_ERROR)
            and request.get('sourceDetailPolicy')=='source-grounded-details-v1'
            and bool(task.get('sourceDetailContract')) and shot.get('apparelKind')in('seller','ins'))


def select(task,shot,source,engine):
    import image_fidelity,source_detail_contract
    request=task['request'];index=shot['sourceIndex']
    if __import__('commercial_image_review').policy(task):
        source_detail_contract.assert_contract(task['sourceDetailContract'],request['referenceSha256'])
        if engine.asset(request['references'][index])[1]!=request['referenceSha256'][index]:raise ValueError('原图已变化')
        return None,{'method':'user-commercial-review-retain-native-generated-pixels','nativePixelsRetained':True,
            'optionalColourAdjustmentSkipped':True,'localCorrectionError':'Optional pixel colour adjustment intentionally skipped under user commercial review policy',
            'independentColourAndStructureReviewRequired':True,'qualityApproved':False}
    if (request.get('templateExecutionPolicy')!='official-artwork-v1'
            or not shot.get('officialTemplate') or shot.get('apparelKind')not in('seller','ins')
            or not task.get('sourceDetailContract')
            or request.get('apparelSuite',{}).get('counts',{}).get('white')!=1):
        return image_fidelity.selection(source,request['fidelityPolicy']['garmentKind'])
    source_detail_contract.assert_contract(task['sourceDetailContract'],request['referenceSha256'])
    source_url=request['references'][index]
    actual,sha=engine.asset(source_url)
    if actual.size!=source.size or sha!=request['referenceSha256'][index]:
        raise ValueError('模板真实来源或尺寸改变，不能复用衣料参考')
    refs=request.get('apparelSuite',{}).get('references',[])
    owned=[r for r in refs if r.get('sourceIndex')==index and r.get('sameProduct')is True
           and r.get('role')in('primary','same_sku','detail')
           and r.get('url')==source_url and r.get('sha256')==sha]
    rows=task.get('results')or[]
    main=next((r for r in rows if r.get('shot',{}).get('apparelKind')=='white'),None)
    if not main:raise ValueError('先完成原片主图，再制作模板附图')
    from source_main_candidate_proof import preserved_main_proof
    preserved_main_proof(task,main,engine)
    proof=main['sourcePixelMainProof']
    if proof['sourceUrl']==source_url and proof['sourceSha256']==sha:
        mask,mask_sha=engine.asset(proof['sourceMaskUrl'])
        if mask_sha!=proof['sourceMaskSha256']or mask.size!=source.size:
            raise ValueError('已核实原片衣料选区与模板来源不符')
        return mask,{'method':POLICY,'sourceFileSha256':sha,
                     'sourcePixelSha256':hashlib.sha256(source.convert('RGB').tobytes()).hexdigest(),'sourceMainTaskId':task['id'],
                     'sourceMeasurementDigest':proof['digest'],'sourceMaskSha256':mask_sha,
                     'newSourceAnalyses':0,'maskPixelsChanged':0,'qualityApproved':False}
    try:
        return image_fidelity.selection(source,request['fidelityPolicy']['garmentKind'])
    except ValueError as error:
        if (not can_retain_native(task,shot,error) or len(owned)!=1
                or not any(index in part['sourceIndices']for part in task['sourceDetailContract']['parts'])):
            raise
        return None,{'method':POLICY,'optionalColourAdjustmentSkipped':True,
                     'localCorrectionError':str(error),'sourceFileSha256':sha,
                     'sourcePixelSha256':hashlib.sha256(source.convert('RGB').tobytes()).hexdigest(),
                     'actualSourceRole':copy.deepcopy(owned[0]),'nativePixelsRetained':True,
                     'independentColourAndStructureReviewRequired':True,'qualityApproved':False}
