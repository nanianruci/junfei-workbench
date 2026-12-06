"""A separately approved change of approach to completed, failed bullet edits."""

import copy
import hashlib
import json
import re

import listing_measurement_audit


def bundle(job, jobs, requested):
    records, result, findings, invalid = listing_measurement_audit.returned_bundle(job, jobs)
    if invalid or not findings:
        raise ValueError('新文案方案须对应已完整返回且有效的审校问题')
    topics = requested.get('topics')
    targets = sorted({finding['bullet'] for finding in findings})
    validate_topics(topics, targets)
    authorization = requested.get('userInstruction')
    if not isinstance(authorization, str) or not 8 <= len(authorization.strip()) <= 2000:
        raise ValueError('须保留用户明确继续处理本款问题稿的指令')
    frozen = copy.deepcopy(job['exhaustedContinuation']['frozen'])
    frozen.update(result=result, lastIssues=findings, targetBullets=targets, historicalRepairCount=4,
                  repairInstruction=jobs.provider.exhausted_repair_instruction(targets),
                  editorialTopics=copy.deepcopy(topics))
    return records, frozen


def requested_rewrite_bundle(job, jobs, request):
    """Rebuild the latest candidate from both completed editorial receipts."""
    root = job['targetAfterAudit']
    if not root.get('editorialRevision') or root.get('requestCorrection'):
        raise ValueError('仅接续已完整返回的指定五点修订和审校')
    previous = root
    if request.get('scopeExpansion'):
        previous = root['requestedRewrite']
    if request.get('singleRemaining'):
        rewrite = root['requestedRewrite']
        previous = rewrite.get('scopeExpansion') or rewrite
    if request.get('preparedBullet'):
        rewrite = root['requestedRewrite']
        previous = (rewrite.get('scopeExpansion') or rewrite)['singleRemaining']
        if 'removedUnprotectedPhrase' in request:
            previous = previous['preparedReview']
        if request.get('approvedShortBullet'):
            prepared_review = previous['preparedReview']
            previous = prepared_review.get('constraintCorrection') or prepared_review
    if previous is root:
        records, frozen = bundle(job, jobs, root['editorialRevision'])
    else:
        records, frozen = requested_rewrite_bundle(job, jobs, previous['rewriteRequest'])
    result, issues, returned = returned_editorial_result(job, jobs, previous, frozen)
    if sorted({issue['bullet'] for issue in issues}) != request['targets']:
        raise ValueError('仅可重写用户指定且末次审校有效指出的五点')
    topics = request['topics']
    validate_topics(topics, request['targets'])
    prior_drafted_by_model = 'preparedBullet' not in frozen
    frozen.update(result=result, lastIssues=issues, targetBullets=request['targets'],
                  historicalRepairCount=frozen['historicalRepairCount'] + int(prior_drafted_by_model),
                  repairInstruction=jobs.provider.exhausted_repair_instruction(request['targets']), editorialTopics=topics)
    if 'preparedBullet' in request:
        value = request['preparedBullet']
        approved_short = request.get('approvedShortBullet') is True
        if (not isinstance(value, dict) or set(value) != {'bullet', 'text', 'translation'}
                or type(value['bullet']) is not int or [value['bullet']] != request['targets']
                or not isinstance(value['text'], str) or not (1 if approved_short else 250) <= len(value['text'].strip()) <= 500
                or not isinstance(value['translation'], str) or not value['translation'].strip()
                or any(len(value[key].splitlines()) != 1 for key in ('text', 'translation'))):
            raise ValueError('待审单条须含同一已核实序号、合规英文长度及准确翻译')
        if 'removedUnprotectedPhrase' in request:
            phrase = request['removedUnprotectedPhrase']
            active_terms = [row['phrase'] for row in (frozen['draftKeywordHits'] + frozen['facts']['keywordPlan'])
                            if isinstance(row, dict) and isinstance(row.get('phrase'), str)]
            previous_request = previous['rewriteRequest']
            if (not isinstance(phrase, str) or not 5 <= len(phrase.strip()) <= 120
                    or any(phrase.casefold() in term.casefold() for term in active_terms)
                    or not any(phrase.casefold() in issue['quote'].casefold() for issue in issues)
                    or phrase.casefold() not in previous_request['preparedBullet']['text'].casefold()
                    or phrase.casefold() in value['text'].casefold()):
                raise ValueError('只可移除原审校明确指出且不在任何原关键词保护范围的词组')
        if approved_short:
            if any(issue['kind'] not in ('padding', 'repetition') for issue in issues):
                raise ValueError('字数例外只用于删除原审校指出的重复表述')
            cuts = jobs.provider.trim_bullet_restatements(
                result['bullets'], request['targets'], issues, keyword_hits=frozen['draftKeywordHits'], allow_short=True)
            if (cuts.get(value['bullet'], (None,))[0] != value['text']
                    or len(value['text']) >= jobs.provider.BULLET_MIN_CHARS):
                raise ValueError('缩短稿只可逐字删除已确认的重复句')
            frozen['approvedShortBullet'] = {'bullet': value['bullet'], 'characters': len(value['text']),
                                             'instruction': request['userInstruction']}
        frozen['preparedBullet'] = copy.deepcopy(value)
    return records + returned, frozen


def returned_editorial_result(job, jobs, previous, frozen):
    steps = previous.get('stageResponses', [])
    prepared = frozen.get('preparedBullet')
    operations = ['review'] if prepared else ['repair', 'review']
    if (previous.get('phase') != 'failed_checks' or previous.get('pendingOperations')
            or previous.get('error') != '一次新审校仍有有效问题或无效引用，已停在原任务，不追加返修'
            or [step.get('operation') for step in steps] != operations):
        raise ValueError('前一版本修订和审校必须已完整返回')
    if jobs.digest(frozen) != previous['frozenSha256']:
        raise ValueError('原指定五点修订文案发生变化')
    provider = jobs.provider
    returned = []
    identity = {'jobId': job['id'], 'owner': job['owner'], 'productId': job['productId'],
                'inputDigest': job['inputDigest'], 'exhaustedContinuationId': previous['id'], 'targetAfterAuditId': previous['id']}
    for step in steps:
        rid = step.get('receiptId', '')
        if not re.fullmatch('[a-f0-9]{32}', rid):
            raise ValueError('原五点回执编号无效')
        raw = (jobs.DB.parent / 'listing-responses' / (rid + '.json')).read_bytes()
        record = json.loads(raw)
        if (hashlib.sha256(raw).hexdigest() != step.get('sha256')
                or record.get('purpose') != 'listing_bullet_exhausted_' + step['operation']
                or record.get('market') != job['market']
                or any(record.get('listingTask', {}).get(key) != value for key, value in identity.items())):
            raise ValueError('原五点回执的内容或任务身份变化')
        returned.append(record)
    result = copy.deepcopy(frozen['result'])
    repaired = {'revisions': [prepared]} if prepared else provider.response_json(returned[0]['response'])
    result['bullets'], result['translations']['bullets'] = provider.merge_bullet_revisions(
        result['bullets'], result['translations']['bullets'], frozen['targetBullets'], repaired['revisions'])
    provider._assert_exhausted_fields_fixed(result, frozen)
    issues, invalid = provider.bullet_review_findings(provider.response_json(returned[-1]['response']),
                                                     result['bullets'], frozen['draftKeywordHits'])
    if invalid or not issues:
        raise ValueError('原审校必须保留可与待修原文逐字核对的问题')
    return result, issues, returned


def validate_topics(topics, targets):
    if (not isinstance(topics, list) or len(topics) != len(targets)
            or any(not isinstance(row, dict) or set(row) != {'bullet', 'focus', 'boundary'}
                   or type(row['bullet']) is not int
                   or any(not isinstance(row[key], str) or not 20 <= len(row[key].strip()) <= 650
                          for key in ('focus', 'boundary')) for row in topics)
            or [row['bullet'] for row in topics] != targets
            or len({row['focus'].strip().casefold() for row in topics}) != len(targets)):
        raise ValueError('按末次真实问题逐条指定不同的选购重点和事实范围')


def requested_rewrite_snapshot(job, state, jobs, gallery_sha):
    snapshot_state = copy.deepcopy(state)
    product = jobs.product_for(snapshot_state, job['productId'])
    gallery = product.pop('engineGallerySelection', {})
    if gallery.get('contentSha256') != gallery_sha or gallery.get('productId') != job['productId']:
        raise ValueError('已过检的图库或原文案事实已变化')
    restore_prior_gallery_sources(product, job['inputSnapshot']['product'], gallery)
    if jobs.digest(verified_snapshot(job, snapshot_state, jobs)) != job['targetAfterAudit']['authorizedInputDigest']:
        raise ValueError('已过检的图库或原文案事实已变化')
    return jobs.input_snapshot(state, jobs.product_for(state, job['productId']), job['market'])


def restore_prior_gallery_sources(product, original, gallery):
    """Compare editorial facts independently of a new checked main photo."""
    prior = original.get('supplierColorReferences', [])
    current = product.get('supplierColorReferences', [])
    if current == prior:
        return
    if (not isinstance(prior, list) or not isinstance(current, list)
            or len(current) != len(prior) + 1 or current[:-1] != prior
            or not isinstance(current[-1], dict)):
        raise ValueError('原文案商品的供货色样已改变')

    import image_engine_gallery
    resolved = image_engine_gallery.resolve({**product, 'engineGallerySelection': gallery})
    if current[-1].get('url') != resolved['plan']['product_source_url']:
        raise ValueError('新增色样与正式图库的已核实主图原片不同')

    if 'supplierColorReferences' in original:
        product['supplierColorReferences'] = prior
    else:
        product.pop('supplierColorReferences')


def verified_snapshot(job, state, jobs):
    """Keep all copy and facts fixed except evidenced catalogue updates only."""
    original = job['inputSnapshot']
    product = jobs.product_for(state, job['productId'])
    snapshot = jobs.input_snapshot(state, product, job['market'])
    comparable = copy.deepcopy(snapshot)
    prior, current = original['product'], comparable['product']
    if original == comparable:
        return snapshot
    from publication_inputs import publication_facts

    source = prior.get('sourceUrl')
    care = current.pop('publicationCareOverride', None) or {}
    basis = current.pop('specialSizeTypeBasis', None) or {}
    standard = current.pop('specialSizeType', None)
    chart = prior.get('selectionHandoff', {}).get('bundle', {}).get('sizeChart', {})
    supplier = current.get('sourceImport', {}).get('supplier', {})
    prior_supplier = prior.get('sourceImport', {}).get('supplier', {})
    if (not source or care.get('productId') != job['productId'] or care.get('sourceUrl') != source
            or care.get('source') != 'user_product_override' or care.get('sourceValue') != '手洗'
            or care.get('value') != 'Hand Wash Only' or prior.get('careInstructions') != care['value']
            or supplier.get('url') != source or supplier.get('attributes', {}).get('洗涤方式') != '手洗'
            or prior_supplier.get('attributes', {}).get('洗涤方式') not in (None, '手洗')
            or publication_facts(product).get('careInstructions') != care['value']
            or standard != 'Standard' or basis.get('source') != 'catalogue_classification'
            or basis.get('sourceUrl') != source or basis.get('eligibleSize') != prior.get('sizeNames')
            or basis.get('series') != [row[0] for row in chart.get('rows', []) if row]
            or basis.get('eligibleSize') not in (basis.get('series') or [])):
        raise ValueError('当前商品变化未能核实为相同货源的洗护与尺码目录补充')
    if '洗涤方式' not in prior_supplier.get('attributes', {}):
        supplier['attributes'].pop('洗涤方式', None)
    if comparable != original:
        raise ValueError('原商品实质资料、刊登文案或审核发生变化')
    return snapshot
