"""Explicit generative colour variants of a checked artwork; never pixel-only recolour."""
import copy,hashlib,json,re
LEGACY_VERSION='generated-colour-variant-v1'
VERSION='generic-product-colour-variant-v2'
NEXT_VERSION='source-grounded-colour-variant-v3'
WITNESS_VERSION='source-grounded-target-witness-v4'
TARGET_PRIMARY_VERSION='target-primary-colour-variant-v1'
REQUIRED=('identityPreserved','sameProductVariant','targetColourMatched','materialPreserved',
          'allGarmentInstancesRecoloured','protectedContentPreserved','sourceLayoutPreserved','textCorrect')

def freeze(config,recipe,product_id,get_task,asset,bind_template,*,version=VERSION,product=None):
    if not isinstance(config,dict) or set(config)-{'sourceTaskId','sourceResultIndex','targetColour','policy','replacesFailedTaskId'}:
        raise ValueError('生成颜色变体配置无效')
    if config.get('policy') not in (None,version):raise ValueError('不能改变原请求的颜色策略版本')
    if recipe['mode']!='repair' or recipe.get('preserveSourcePixels') or recipe.get('repairTemplateId') or recipe.get('repairRequestedOptimize'):
        raise ValueError('生成颜色变体仅适用于明确的生成式编辑，不能冒充原像素换色或混用修图模板')
    if len(recipe['references'])!=2:raise ValueError('颜色变体需要原母版和一张真实同款目标照片')
    label=config.get('targetColour','')
    if not isinstance(label,str)or not re.fullmatch(r'[A-Za-z][A-Za-z -]{0,48}',label):raise ValueError('目标颜色名称无效')
    index=config.get('sourceResultIndex')
    if type(index)is not int or index<0:raise ValueError('缺少原母版图位')
    parent=get_task(config.get('sourceTaskId'))
    if parent.get('productId')!=product_id or parent.get('status')!='completed':raise ValueError('原母版必须是当前账号同款已完成的任务，未知或失败任务不可采用')
    result=next((r for r in parent['results']if r.get('index')==index),None)
    if not result or result.get('review',{}).get('blocking')is not False or result.get('review',{}).get('identityPreserved')is not True or result.get('review',{}).get('issues'):
        raise ValueError('母版图没有明确通过独立质检')
    if result.get('shot',{}).get('apparelKind')=='size' or result.get('productionMethod')=='verified-size-data-typesetting':
        raise ValueError('共用尺码图不允许生成颜色变体')
    source_sha=asset(result['image'])[1]
    if source_sha!=recipe['referenceSha256'][0]:raise ValueError('上传母版与原任务图像哈希不一致')
    if recipe['referenceSha256'][0]==recipe['referenceSha256'][1]:raise ValueError('目标照片不能用母版代替')
    old_template=result.get('shot',{}).get('officialTemplate')
    template=bind_template(old_template['id']) if old_template else None
    if template and any(template.get(k)!=old_template.get(k)for k in ('id','sha256','promptSha256')):
        raise ValueError('母版所用原模板配图或原文已改变')
    copy_strings=copy.deepcopy(result.get('shot',{}).get('copy',[]))
    if not isinstance(copy_strings,list)or any(not isinstance(v,str)for v in copy_strings):raise ValueError('原母版文字记录无效')
    copy_strings=[re.sub(r'\bPALE PINK\b',label.upper(),v,flags=re.I)for v in copy_strings]
    output={'version':version,'sourceTaskId':parent['id'],'sourceResultIndex':index,
      'sourceSha256':source_sha,'targetReferenceSha256':recipe['referenceSha256'][1],
      'targetColour':label,'slotKind':result.get('shot',{}).get('apparelKind'),
      'expectedCopy':copy_strings,'template':template,'manualSelectionProvided':False,
      'productionMethod':'codex-generated-colour-variant','preservesOutsidePixels':False,
      'referenceRoles':['checked_master_artwork','actual_same_product_target_colour']+(['original_template_layout_only']if template else[])}
    if version not in(VERSION,LEGACY_VERSION,NEXT_VERSION,WITNESS_VERSION,TARGET_PRIMARY_VERSION):raise ValueError('颜色变体策略版本无效')
    if version in(VERSION,NEXT_VERSION,WITNESS_VERSION,TARGET_PRIMARY_VERSION):
        output['sourceIdentity']=copy.deepcopy(parent.get('plan',{}).get('identity'))
        output['sourceShot']=copy.deepcopy({k:result.get('shot',{}).get(k)for k in('kind','apparelKind','evidence','question')})
        output['sourceColour']=None
        if product:
            import variant_colours
            groups=variant_colours.catalog(product);key=variant_colours.resolve(groups,product.get('masterColor'))
            refs=[r for r in product.get('supplierColorReferences',[])if key in groups and variant_colours.has_reference(groups[key],r.get('url'))]
            if any(r.get('sha256')==(parent.get('request',{}).get('referenceSha256')or[None])[0]for r in refs):
                output['sourceColour']=groups[key]['color']
                colour=re.escape(output['sourceColour'])
                output['expectedCopy']=[re.sub(r'\b'+colour+r'\b',label,v,flags=re.I)for v in output['expectedCopy']]
    if version in(NEXT_VERSION,WITNESS_VERSION,TARGET_PRIMARY_VERSION):
        import source_detail_contract as details
        original_refs=parent.get('request',{}).get('references',[])
        original_hashes=parent.get('request',{}).get('referenceSha256',[])
        details.assert_contract(parent.get('sourceDetailContract'),original_hashes)
        details.require_review(copy.deepcopy(result['review']))
        if any(result['review'].get(k)is not True for k in details.FLAGS):raise ValueError('母版原图细节复核未通过')
        if not original_refs or len(original_refs)!=len(original_hashes)or any(asset(u)[1]!=h for u,h in zip(original_refs,original_hashes)):raise ValueError('母版真实商品原图已改变')
        output['sourceDetailContract']=copy.deepcopy(parent['sourceDetailContract'])
        output['originalProductReferences']=list(original_refs)
        output['originalProductSha256']=list(original_hashes)
        # Never carry the old "keep Beige across the set" prose into recolour.
        output['sourceIdentity']={'parts':copy.deepcopy(parent['sourceDetailContract']['parts']),
                                  'uncertainties':copy.deepcopy(parent['sourceDetailContract']['uncertainties'])}
        output['sourceShot']={k:value for k,value in output.get('sourceShot',{}).items()if k!='evidence'}
    if version==TARGET_PRIMARY_VERSION:
        import target_primary_colour as primary
        output['predecessor']=primary.predecessor(config.get('replacesFailedTaskId'),output,product_id,get_task)
        output['generationReferenceRoles']=['actual_target_product_primary','checked_master_layout']+(['original_template_layout_only']if template else[])
    elif version==WITNESS_VERSION:
        import colour_witness_revision as revision
        output['predecessor']=revision.freeze(config.get('replacesFailedTaskId'),output,recipe,product_id,get_task)
    elif config.get('replacesFailedTaskId'):raise ValueError('原失败图位只能通过新的真实色料证据策略接续')
    return output


def references(recipe):
    v=recipe['generatedColourVariant'];refs=list(recipe['references'])
    if v.get('version')==TARGET_PRIMARY_VERSION:refs=[refs[1],refs[0]]
    return refs+([v['template']['url']]if v.get('template')else[])

def legacy_compile_prompt(recipe):
    v=recipe['generatedColourVariant'];t=v.get('template')
    prompt=('Create ONE native square finished colour variant of REFERENCE 1, the checked master artwork. '
      'REFERENCE 2 is the ACTUAL SAME-PRODUCT TARGET COLOUR PHOTOGRAPH, not a generic colour name. '
      'Change only the featured jacket to the actual target shade and supported material response. '
      'Apply it to EVERY depiction of this jacket: all people, small insets, circular details, macro fabric panels, '
      'both sleeves, standing collar including its visible inside edge, cuffs, hem and zipper/pocket surrounds. '
      'Keep quilting geometry, seam construction, cut, fit, surface texture and fabric highlights dimensional. '
      'Match body/sleeve material differences and matching hardware to reference 2; do not invent panels or trim. '
      'Keep original people, faces, skin, hair, hands, separate clothes, gaps, background, pose, camera, crop and artwork layout. '
      'Do not dye hair, hands, denim or background; do not fill sleeve-to-body openings. '
      'Do not flatten black fabric into uniform ink or turn pale fabric into clipped white/metallic/nonnatural blue shadows. '
      'Reference 1 controls this exact composition. Reference 3, when present, is the ORIGINAL TEMPLATE ARTWORK: '
      'use its design hierarchy only, never its product, colours, brand, claims or wording. '
      'Do not create new scenes, models, feature claims, logos, borders or watermarks. '
      'This is an expressly authorised GENERATIVE variant, not a claim of unchanged exterior pixels.\n'
      '[TARGET COLOUR LABEL; REAL PHOTO IS COLOUR TRUTH] '+v['targetColour']+'\n'
      '[EXACT ARTWORK COPY] '+json.dumps(v['expectedCopy'],ensure_ascii=False)+'\n'
      'Retain these exact existing strings and their typographic hierarchy; the old PALE PINK headline is '
      'replaced only by the recorded target-colour headline. Empty copy means no added text.\n'
      '[USER REQUEST] '+recipe['brief'])
    if t:
        if hashlib.sha256(t['prompt'].encode('utf8')).hexdigest()!=t['promptSha256']:raise ValueError('模板原文哈希改变')
        prompt+='\n[COMPLETE ORIGINAL TEMPLATE PROMPT; REFERENCE 3 IS ITS ARTWORK]\n'+t['prompt']+'\n[/COMPLETE ORIGINAL TEMPLATE PROMPT]\n'
        prompt+='Keep the checked MASTER layout and verified exact copy above; do not transfer the template example product or text.'
    return prompt

def compile_prompt(recipe,*,appearance=None,witness=None):
    v=recipe['generatedColourVariant']
    if v.get('version')==TARGET_PRIMARY_VERSION:
        import target_primary_colour as primary
        return primary.prompt(recipe,appearance)
    if v.get('version',LEGACY_VERSION)==LEGACY_VERSION:return legacy_compile_prompt(recipe)
    if v['version']not in(VERSION,NEXT_VERSION,WITNESS_VERSION,TARGET_PRIMARY_VERSION):raise ValueError('颜色变体策略版本无效')
    prompt=('Create ONE native square colour variant of reference 1, the checked MASTER artwork. '
      'Reference 2 is the actual SAME-PRODUCT target photograph and controls the target shade and supported material response. '
      'Preserve the exact current product identity below. Change the featured product colour consistently in EVERY depiction, '
      'including all people, small photo panels, macro/detail windows and all visible source-supported material surfaces. '
      'Keep the precise source-visible construction, number and placement of closures, silhouette, stitching, fine knit/fibre texture and dimensional light/shadow. '
      'Do not introduce quilting, pockets, a zipper, a different collar, extra buttons, patterns or trim absent from the actual product. '
      'Retain brown buttons and separate trim when they remain brown in the real target photo; colour only the material that actually changes. '
      'Keep the same people, faces, skin, hair, hands, separate clothing, negative gaps, background, pose, camera, crop and artwork layout. '
      'Do not dye skin, hair, unrelated garments or background. Preserve highlights and shadow detail rather than flattening dark material or clipping pale material. '
      'Reference 3, if present, is original TEMPLATE DESIGN ONLY; preserve its design hierarchy but never transfer its example merchandise, text or claims. '
      'No new scenes, models, facts, logos or watermarks. This is generative editing and does not claim unchanged exterior pixels.\n'
      '[VERIFIED SOURCE ARTWORK IDENTITY] '+json.dumps(v.get('sourceIdentity'),ensure_ascii=False)+'\n'
      '[CURRENT SOURCE SLOT] '+json.dumps(v.get('sourceShot'),ensure_ascii=False)+'\n'
      '[TARGET LABEL; REAL PHOTO IS COLOUR TRUTH] '+v['targetColour']+'\n'
      '[EXACT ARTWORK COPY] '+json.dumps(v['expectedCopy'],ensure_ascii=False)+'\n'
      'Keep exactly these strings and their typographic hierarchy; no additional text.\n[USER REQUEST] '+recipe['brief'])
    if v['version']in(NEXT_VERSION,WITNESS_VERSION,TARGET_PRIMARY_VERSION):
        import source_detail_contract as details
        details.assert_contract(appearance,[v['targetReferenceSha256']])
        prompt+='\n[TARGET APPEARANCE FROM ACTUAL TARGET PHOTO ONLY] '+json.dumps(appearance['appearance'],ensure_ascii=False)
        prompt+='\nMatch ground AND motifs separately to the actual target photo. The master controls structure/layout only; its old palette, colour name and set-wide lighting prose must never override target pixels. Do not globally warm, darken or desaturate both material colours together. Preserve local shading, weave and contrast.'
    if v['version']==WITNESS_VERSION:
        if not witness:raise ValueError('缺少已独立检查的真实双色衣料区域')
        prompt+='\n[FINAL IMAGE REFERENCE: UNRETOUCHED TARGET FABRIC PIXEL WITNESS] '+json.dumps(witness['palette'],ensure_ascii=False)
        prompt+='\nThe FINAL image reference is an original-pixel crop from reference 2, independently checked to contain target ground and motifs. Match its brighter AND darker material, their contrast and proportions. These are actual photographed RGB/Lab statistics, not a colour-name guess or a physical calibrated colour. Its raw cloth pixels outrank the master/template palette and any generic warm/neutral description. Never brighten the cloth to match the template cream text field. All photographic lighting stays dimensional.'
    t=v.get('template')
    if t:
        if hashlib.sha256(t['prompt'].encode('utf8')).hexdigest()!=t['promptSha256']:raise ValueError('模板原文哈希改变')
        prompt+='\n[COMPLETE ORIGINAL TEMPLATE PROMPT; LAYOUT ONLY]\n'+t['prompt']+'\n[/COMPLETE ORIGINAL TEMPLATE PROMPT]\n'
        prompt+='Current verified product, actual target photo and checked master layout take priority over borrowed merchandise and claims.'
    return prompt


def inspect(recipe,result,source,json_model,*,appearance=None,witness=None):
    v=recipe['generatedColourVariant'];t=v.get('template')
    required=REQUIRED+(('templateFollowed',)if t else())+(('whiteBackgroundCorrect',)if v['slotKind']=='white'else())
    if v.get('version')in(NEXT_VERSION,WITNESS_VERSION,TARGET_PRIMARY_VERSION):
        from source_detail_contract import FLAGS
        required+=FLAGS
    instruction=('Independently compare the ACTUAL images, at full view and about 300px thumbnail. '
      'Image 1 is checked master artwork (layout and product structure); image 2 is the new generated output; '
      'image 3 is the real same-product target colour photograph. Image 4, when present, is the original template artwork (layout only). '
      'The featured product colour INTENTIONALLY changes from image 1; judge colour against image 3. '
      'All actual source-visible product identity, construction and closure counts, seams, cut, material detail, people/skin/hair, unrelated clothing, '
      'negative gaps, scene, crop, layout and exact allowed copy must remain coherent. '
      'Check every repeated product and macro/inset photo, all actual visible edges, openings, trim, hands and hair. Do not require or add features absent from the product. '
      'Wrong cut, altered construction or closure count, missed product instances, dye spill, flattened surface texture, clipped pale highlights, '
      'inconsistent shade/material or stale colour wording are blocking; minor antialiasing alone is a warning. '
      'A different product in target photo is blocking even when its colour matches. '
      'No numerical average, model completion, different template IDs or generic colour name grants approval. '
      'Return JSON {blocking:bool,issues:[str],warnings:[str],identityPreserved:bool,composition:str,colour:str,edges:str,text:str,'
      +','.join(k+':bool'for k in required if k!='identityPreserved')+'}. '
      'Every required boolean must be explicit. Do not claim human review.')
    context={'mode':'generated_colour_variant','brief':recipe['brief'],'targetColour':v['targetColour'],
      'expectedCopy':v['expectedCopy'],'sourceArtworkSha256':v['sourceSha256'],
      'targetReferenceSha256':v['targetReferenceSha256'],'requiredFlags':list(required),
      'assignedOriginalTemplate':{k:t[k]for k in ('id','style','sha256','prompt','promptSha256')}if t else None,
      'referenceOrder':['checked_master','actual_output','actual_target_colour_photo']+(['original_template']if t else[])}
    images=[source,result['image'],recipe['references'][1]]+([t['url']]if t else[])
    if v.get('version')in(NEXT_VERSION,WITNESS_VERSION,TARGET_PRIMARY_VERSION):
        import source_detail_contract as details
        details.assert_contract(appearance,[v['targetReferenceSha256']])
        context['targetAppearance']=appearance['appearance']
        context['sourceOnlyDetails']=v['sourceDetailContract']
        context['additionalOriginalProductReferencesStartAt']=len(images)+1
        context['referenceOrder']+=['actual_original_product_structure']*len(v['originalProductReferences'])
        images+=v['originalProductReferences']
        instruction=instruction.replace('Image 4, when present, is the original template artwork (layout only). ','Template and additional original product photos are labelled in context.referenceOrder. ')
        instruction+=' Additional final images are ACTUAL original product structure truth; never treat a master mistake as valid construction. '+details.RULE+' Ground and motifs must each match the target photo, including relative contrast. SourceColourMatched refers to the target colour for this intentional recolour.'
    if v.get('version')==WITNESS_VERSION:
        if not witness:raise ValueError('真实色料证据缺失')
        images.append(witness['url']);context['referenceOrder'].append('raw_target_fabric_pixel_witness')
        context['rawTargetFabricWitness']=witness
        instruction+=' Final image is raw target fabric evidence: explicitly compare its knit ground, motif shade and contrast to every output garment and detail inset; master/template paper colour must not override actual target material.'
    checked=json_model(instruction,context,images,'independent_generated_colour_variant_review')
    if not isinstance(checked,dict)or type(checked.get('blocking'))is not bool or any(type(checked.get(k))is not bool for k in required):
        raise ValueError('生成颜色变体质检缺少明确结论，保留成图且不放行')
    if any(not isinstance(checked.get(k),list)or any(not isinstance(s,str)for s in checked[k])for k in ('issues','warnings')):
        raise ValueError('生成颜色变体质检缺少完整问题记录')
    for key in required:
        if checked[key]is False:
            checked['blocking']=True;checked['issues'].append('颜色变体独立检查未通过：'+key)
    if checked['issues']:checked['blocking']=True
    return checked
