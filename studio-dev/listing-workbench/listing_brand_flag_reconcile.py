"""Finish the exact returned, semantically passed copy after a questionnaire parser fix.

No model requests are issued; each original review and repair is replayed through
the original validators. Actual marks and explicit exclusions still block.
"""
import copy
import hashlib
import json
import re
import listing_jobs as jobs
import provider as p


def replay(result, records, *, facts, market, hits):
    if len(records)!=7 or [r.get('purpose')for r in records]!=[
            'listing_bullet_review','listing_bullet_repair','listing_bullet_review',
            'listing_bullet_repair','listing_bullet_review','listing_bullet_repair','listing_bullet_review']:
        raise ValueError('须完整核对原有三次返修及最终审校')
    numbers=None
    for index in range(0,7,2):
        review=p.response_json(records[index]['response'])
        valid,invalid=p.bullet_review_findings(review,result['bullets'],hits)
        if invalid or numbers is not None and any(v['bullet']not in numbers for v in valid):
            raise ValueError('原审校引用无效或超出原目标')
        issues=p.listing_bullet_issues(result['bullets'],market=market,facts=facts,
            draft_keyword_hits=hits,review_numbers=numbers,semantic_issues=valid)
        if index==6:
            if issues:raise ValueError('原最终审校未通过，不放行')
            break
        if not issues:raise ValueError('已通过稿不应有后续返修')
        targets=[]
        for issue in issues:
            if isinstance(issue,dict):targets.append(issue['bullet'])
            else:
                match=re.match(r'第 (\d+) 条',issue)
                if not match:raise ValueError('无法定位原返修范围')
                targets.append(int(match[1]))
        numbers=sorted(set(targets))
        cuts=p.trim_bullet_restatements(result['bullets'],numbers,issues,keyword_hits=hits,allow_short=True)
        exact={n:text for n,(text,complete)in cuts.items()if complete}
        refined=p.response_json(records[index+1]['response']);revisions=copy.deepcopy(refined.get('revisions'))
        if isinstance(revisions,list):
            revisions=[{**item,'text':exact[item['bullet']]}if isinstance(item,dict)
                and type(item.get('bullet'))is int and item['bullet']in exact else item for item in revisions]
        revised,translated=p.merge_bullet_revisions(result['bullets'],result.get('translations',{}).get('bullets',''),
                                                    numbers,revisions,require_translation=True)
        p.validate_market_language({'bullets':revised},market)
        result['bullets']=revised;result.setdefault('translations',{})['bullets']=translated;result['zh']=''
        result['warnings']+='\n已自动返修五点：'+str(refined.get('warnings',''))
    return result


def start(owner,data):
    if set(data)!={'id','reconcileBrandQuestionnaire'}or data['reconcileBrandQuestionnaire']is not True:
        raise ValueError('品牌问卷纠错接续参数无效')
    jobs.account(owner)
    with jobs.LOCK,jobs.database()as conn:
        conn.execute('BEGIN IMMEDIATE');job=jobs.owned(conn,owner,data['id'])
        if job.get('brandQuestionnaireReconciliation'):return jobs.public(job,reused=True)
        scope=job.get('returnedPolishRework')or{}
        if (job['id']in jobs.ACTIVE or job['status']!='needs_review'or job.get('result')
                or job.get('error')!='Listing 含未授权品牌/商标词：否；草稿已拦截，未覆盖现有文案'
                or scope.get('phase')!='needs_review'or not scope.get('candidatePolish')):
            raise ValueError('不是已返回且仅因品牌问卷否值停止的原稿')
        revision,state=jobs.workspace(conn)
        product=jobs.product_for(state,job['productId'])
        if jobs.digest(jobs.input_snapshot(state,product,job['market']))!=job['inputDigest']:
            raise ValueError('原商品输入改变，不使用过期文案')
        records=[];proof=[]
        identity={'jobId':job['id'],'owner':job['owner'],'productId':job['productId'],
            'inputDigest':job['inputDigest'],'returnedPolishReworkId':scope['id']}
        stages=scope.get('stageResponses',[])
        if len(stages)!=8:raise ValueError('原返工回执链不完整')
        for stage in stages:
            rid=stage['receiptId']
            if not re.fullmatch('[a-f0-9]{32}',rid):raise ValueError('原回执编号无效')
            raw=(jobs.DB.parent/'listing-responses'/(rid+'.json')).read_bytes();record=json.loads(raw)
            if (record.get('listingTask')!=identity or record.get('market')!=job['market']
                    or record.get('purpose')!=stage['purpose']):raise ValueError('原回执不属于本任务')
            p.response_json(record['response']);proof.append({'id':rid,'sha256':hashlib.sha256(raw).hexdigest()})
            records.append(record)
        if records[0].get('purpose')!='listing_returned_polish_targeted_rework':raise ValueError('缺原局部返工')
        context=p.listing_fact_context(product,job['market']);facts=context['facts']
        # This field is an authorization question; an actual name must still be checked.
        attrs=product.get('sourceImport',{}).get('supplier',{}).get('attributes',{})
        if attrs.get('有可授权的自有品牌')!='否'or '否'in facts['brandExclusions']:
            raise ValueError('品牌否值并非源自授权问卷，仍受品牌限制')
        result=p.merge_polished_listing(p.response_json(scope['initialRaw']),scope['candidatePolish'])
        result['bullets']=p.normalize_bullet_lines(result['bullets'])
        result['description']=p.format_listing_description(result['description'],facts['packageContents'],job['market'])
        hits={}
        for h in p.draft_bullet_keyword_hits(p.response_json(scope['initialRaw'])['bullets'],facts['keywordPlan'])+p.draft_bullet_keyword_hits(result['bullets'],facts['keywordPlan']):
            hits.setdefault(h['phrase'],set()).update(h['bullets'])
        result=replay(result,records[1:],facts=facts,market=job['market'],hits=[{'phrase':k,'bullets':sorted(v)}for k,v in hits.items()])
        result['generationEngine']={'name':'IvyeaOps production Listing','version':11,'editingSkill':'unslop-writing'}
        skills=p.listing_skills.current()
        payload={'confirmed_product_facts':facts}
        if context['useSellerSprite']:payload['Competitor Data (from market research)']={'keywords':context['keywordRows']}
        finished=p.finalize_listing_result(result,job['market'],facts=facts,plan=context['plan'],
            keyword_packing=context['keywordPacking'],payload=payload,skill_snapshot=skills,
            material_insights=p.product_insights.context(product),missing=context['missing'],repair_count=3,
            use_sellersprite=context['useSellerSprite'],raw=scope['initialRaw'],settings=p.text_settings(),
            receipt_id=scope['originalReceipts'][0]['id'],allow_paid_repairs=False)
        proof={'receipts':proof,'paidCalls':0,'semanticReviewReused':True,'question':'有可授权的自有品牌','answer':'否'}
        finished['copy']['generationEngine']['brandQuestionnaireReconciliation']=proof
        jobs.save_result_receipt(job,finished);job['brandQuestionnaireReconciliation']=proof
        job.update(status='ready',result=finished,responseReceipt=finished.get('responseReceipt'))
        jobs.safe_apply_result(conn,job)
        return jobs.public(job,include_result=True)
