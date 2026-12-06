"""Finalize already-passed returned review bytes after a short backend field.

No model calls or new review. Reconstruct every original cut, repair and review,
and append only the classification 'synthetic fiber' for confirmed polyester.
All normal final checks remain mandatory; the old failure stays in the audit.
"""
import copy,hashlib,json,re
import listing_jobs as jobs
import provider as p

def reconstruct(job,records):
    scope=job['returnedPolishRework'];fmt=scope['descriptionFormatRecovery'];market=job['market']
    context=p.listing_fact_context(job['inputSnapshot']['product'],market);facts=context['facts']
    draft=p.response_json(scope['initialRaw']);result=p.merge_polished_listing(draft,fmt['candidate'])
    result['bullets']=p.normalize_bullet_lines(result['bullets'])
    for key in ['bullets','warnings','zh']:
        if isinstance(result.get(key),list):result[key]='\n'.join(result[key])
    hits={}
    for row in p.draft_bullet_keyword_hits(draft['bullets'],facts['keywordPlan'])+p.draft_bullet_keyword_hits(result['bullets'],facts['keywordPlan']):
        hits.setdefault(row['phrase'],set()).update(row['bullets'])
    hit_rows=[{'phrase':key,'bullets':sorted(value)} for key,value in hits.items()]
    values=[p.response_json(r['response']) for r in records];iterations=[];review_numbers=None
    for index in range(0,len(values)-1,2):
        valid,invalid=p.bullet_review_findings(values[index],result['bullets'],hit_rows)
        if invalid or review_numbers is not None and any(r['bullet']not in review_numbers for r in valid):
            raise ValueError('原审校引用无效或越过上次修订范围')
        issues=p.listing_bullet_issues(result['bullets'],market=market,facts=facts,draft_keyword_hits=hit_rows,semantic_issues=valid)
        if not issues:raise ValueError('原链在此已过检，不接受多余修订')
        targets=[]
        for issue in issues:
            if isinstance(issue,dict):targets.append(issue['bullet'])
            else:
                match=re.match(r'第 (\d+) 条',issue)
                if not match:raise ValueError('不能定位原机械错误')
                targets.append(int(match[1]))
        targets=sorted(set(targets));cuts=p.trim_bullet_restatements(result['bullets'],targets,issues,keyword_hits=hit_rows,allow_short=True)
        exact={n:text for n,(text,complete)in cuts.items()if complete}
        revisions=copy.deepcopy(values[index+1].get('revisions'))
        if not isinstance(revisions,list):raise ValueError('原修订不完整')
        revisions=[{**row,'text':exact[row['bullet']]}if row.get('bullet')in exact else row for row in revisions]
        previous=result['bullets'].splitlines()
        revised,translated=p.merge_bullet_revisions(result['bullets'],result.get('translations',{}).get('bullets',''),targets,revisions,require_translation=True)
        if any(revised.splitlines()[n-1]!=previous[n-1] for n in range(1,6)if n not in targets):raise ValueError('原修订改变未指定五点')
        result['bullets']=revised;result.setdefault('translations',{})['bullets']=translated
        result['zh']='';result['warnings']+='\n已自动返修五点：'+str(values[index+1].get('warnings',''))
        p.validate_market_language({'bullets':revised},market)
        review_numbers=targets;iterations.append({'targeted':targets,'exactCutsInserted':sorted(exact)})
    valid,invalid=p.bullet_review_findings(values[-1],result['bullets'],hit_rows)
    if invalid or valid or p.listing_bullet_issues(result['bullets'],market=market,facts=facts,draft_keyword_hits=hit_rows,semantic_issues=[]):
        raise ValueError('原最终完整五点审校没有通过')
    before=p.normalize_backend_terms(result['terms'],result['title'],market)
    if not 185<=len(before)<p.TERMS_MIN_CHARS:raise ValueError('仅处理已返回词去重后的短尾缺口')
    # Polyester is a synthetic fiber. This adds a supported generic classification,
    # without inventing search volume or a property such as warmth/water resistance.
    material=str(facts.get('material',''))
    if not re.search(r'100\s*%\s*polyester',material,re.I):raise ValueError('缺少明确100% polyester依据')
    after=p.normalize_backend_terms(before+' synthetic fiber',result['title'],market)
    p.validate_backend_length(after)
    if not set(p.search_tokens(before))<=set(p.search_tokens(after)):raise ValueError('不得删原有支持词')
    result['terms']=after;result.setdefault('translations',{}).pop('terms',None)
    result['listingSkills']=p.listing_skills.current()
    result['generationEngine']={'name':'IvyeaOps production Listing','version':11,'editingSkill':'unslop-writing'}
    audit={'originalTerms':before,'newTerms':after,'addedClassification':'synthetic fiber','basis':material,
        'searchVolumeClaimed':False,'newModelCalls':0,'originalReviewRepairCount':len(iterations),'iterations':iterations}
    result.setdefault('contentAudit',{})['returnedBackendFinalization']=audit
    return result,context,audit

def finish(conn,job):
    scope=job['returnedPolishRework'];fmt=scope.get('descriptionFormatRecovery')or{}
    if scope.get('backendFinalization'):return jobs.public(job,include_result=True,reused=True)
    if (job['status']!='needs_review' or fmt.get('phase')!='needs_review' or job.get('result')or jobs.result_path(job).exists()
        or not re.fullmatch(r'后台词去重后为 \d+ 字符，须为 200–250 字符，且不超过 249 UTF-8 字节',job.get('error',''))):
        raise ValueError('仅接续完整审校已返回的后台词长度失败')
    stages=scope['stageResponses'];purposes=[row['purpose']for row in stages]
    if purposes not in [['listing_returned_polish_targeted_rework']+['listing_bullet_review','listing_bullet_repair']*n+['listing_bullet_review']for n in [0,1,2,3]]:
        raise ValueError('原审校链不完整')
    revision,state=jobs.workspace(conn)
    __import__('listing_returned_polish_rework').metadata_proof(job,state)
    folder=jobs.DB.parent/'listing-responses';records=[];proof=[]
    expected={'jobId':job['id'],'owner':job['owner'],'productId':job['productId'],'inputDigest':job['inputDigest'],
      'returnedPolishReworkId':scope['id'],'descriptionFormatRecoveryId':fmt['id']}
    actual={}
    for path in folder.glob('*.json'):
        record=json.loads(path.read_text('utf8'))
        if record.get('listingTask',{}).get('jobId')==job['id']:actual[path.stem]=record
    if set(actual)!={row['id']for row in scope['originalReceipts']}|{row['receiptId']for row in stages}:
        raise ValueError('存在其他或未知原审校调用，停止接续')
    for ref in scope['originalReceipts']:
        if hashlib.sha256((folder/(ref['id']+'.json')).read_bytes()).hexdigest()!=ref['sha256']:raise ValueError('原初稿或润色SHA不符')
    raw=(folder/(fmt['returnedReceiptId']+'.json')).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=fmt['returnedReceiptSha256']:raise ValueError('原局部返工SHA不符')
    original_candidate=__import__('listing_returned_polish_rework').normalize_returned_attribute_paragraph(
        scope['candidatePolish'],job['inputSnapshot']['product'].get('packageContents'),job['market'])
    if original_candidate!=fmt['candidate']:raise ValueError('原格式修复候选被改写')
    for step in stages[1:]:
        rid=step['receiptId'];raw=(folder/(rid+'.json')).read_bytes();record=actual[rid]
        if record.get('listingTask')!=expected or record.get('purpose')!=step['purpose']or record['response']['choices'][0].get('finish_reason')!='stop':
            raise ValueError('原审校回执身份或完整性不一致')
        records.append(record);proof.append({'id':rid,'sha256':hashlib.sha256(raw).hexdigest(),'purpose':record['purpose']})
    result,context,audit=reconstruct(job,records)
    result['description']=p.format_listing_description(result['description'],context['facts']['packageContents'],job['market'])
    product=job['inputSnapshot']['product'];settings=p.text_settings()
    finished=p.finalize_listing_result(result,job['market'],facts=context['facts'],plan=context['plan'],
      keyword_packing=context['keywordPacking'],payload={'confirmed_product_facts':context['facts'],'Competitor Data (from market research)':{'keywords':context['keywordRows']}},
      skill_snapshot=p.listing_skills.current(),material_insights=p.product_insights.context(product),missing=context['missing'],
      repair_count=audit['originalReviewRepairCount'],use_sellersprite=context['useSellerSprite'],raw=scope['initialRaw'],settings=settings,
      receipt_id=scope['originalReceipts'][0]['id'],allow_paid_repairs=False)
    scope['backendFinalization']={'originalError':job['error'],'originalReviewReceipts':proof,**audit}
    jobs.save_result_receipt(job,finished);scope['phase']='completed';fmt['phase']='completed'
    job.update(status='ready',result=finished,responseReceipt=finished.get('responseReceipt'))
    jobs.safe_apply_result(conn,job)
    return jobs.public(job,include_result=True,reused=True)
