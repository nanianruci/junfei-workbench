"""One authorized review of a deletion-only short bullet on its original task."""
import copy
import re
import unicodedata
import uuid


def prepare(frozen, proposal, provider, records=None):
    if not isinstance(proposal, dict) or proposal.get('targetBullet') != 3:
        raise ValueError('只允许已授权的第3条短稿')
    old, new = proposal['before'], proposal['proposed']
    lines = frozen['result']['bullets'].splitlines()
    zh = frozen['result'].get('translations',{}).get('bullets','').splitlines()
    target_zh = zh[2] if len(zh)==5 else next((x.get('translation') for x in provider.response_json(records[-2]['response']).get('revisions',[]) if x.get('bullet')==3),None) if records else None
    issues = frozen['lastIssues']
    if (len(issues) != 1 or issues[0] != proposal['lastReviewIssue']
            or issues[0]['kind'] != 'padding' or issues[0]['bullet'] != 3
            or lines[2] != old['text'] or target_zh != old['translation']):
        raise ValueError('短稿与原末次审校/中英文不符')
    quote = issues[0]['quote']
    candidates = {old['text'].replace(' ' + quote, '', 1),
                  old['text'].replace('; ' + quote + '.', '.', 1)}
    # A translation may lose only a trailing clause and its punctuation.
    compact = lambda s: ''.join(c for c in s if not unicodedata.category(c).startswith('P') and not c.isspace())
    if (old['text'].count(quote) != 1 or new['text'] not in candidates
            or quote in new['text'] or not 1 <= len(new['text']) < 250
            or new.get('characters') != len(new['text'])
            or not compact(old['translation']).startswith(compact(new['translation']))
            or compact(old['translation']) == compact(new['translation'])):
        raise ValueError('短稿超出删除原审校赘句范围')
    frozen = copy.deepcopy(frozen)
    frozen['preparedBullet'] = {'bullet': 3, 'text': new['text'], 'translation': new['translation']}
    frozen['approvedShortBullet'] = {'bullet': 3, 'characters': len(new['text']), 'scope': 'approved_deletion_only'}
    frozen['completeOriginalFormatting'] = True
    return frozen


def start(owner, data, jobs):
    jobs.account(owner)
    required = {'id','requestId','preparedShortReview','inputDigest','receipts','bulletsSha256','proposal','authorization'}
    if (set(data) != required or data['preparedShortReview'] is not True
            or not re.fullmatch(r'[A-Za-z0-9_-]{8,100}', str(data.get('requestId','')))
            or data.get('authorization') != '允许这两条短稿各追加一次审校，保留原记录和次数，继续一款一款推进。'):
        raise ValueError('需要两条已提议短稿的明确单次审校授权')
    with jobs.LOCK, jobs.database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        job = jobs.owned(conn, owner, data['id']); jobs.recover(conn, job)
        if job.get('exhaustedContinuation'):
            scope = job['exhaustedContinuation']
            if scope.get('preparedRequestDigest') != jobs.digest(data):
                raise ValueError('原短稿审校已存在，不可换请求或稿件重发')
            return jobs.public(job, include_result=True, reused=True)
        if (job['status'] != 'needs_review' or job.get('result') or jobs.result_path(job).exists()
                or job.get('reviewRecovery') or job['inputDigest'] != data['inputDigest']):
            raise ValueError('原三次返修任务不是可接续的完整返回状态')
        revision, state = jobs.workspace(conn)
        if jobs.digest(jobs.input_snapshot(state,jobs.product_for(state,job['productId']),job['market'])) != job['inputDigest']:
            raise ValueError('原商品或文案已变化')
        proposal = data['proposal']
        if proposal.get('productId') != job['productId'] or proposal.get('originalListingJobId') != job['id']:
            raise ValueError('短稿归属不符')
        if proposal.get('originalRepairReceipt') != data['receipts'][-2] or proposal.get('originalReviewReceipt') != data['receipts'][-1]:
            raise ValueError('短稿未绑定原末次返修和审校')
        records, frozen, routing = jobs.exhausted_receipt_bundle(job,data['receipts'],target_bullets=[3])
        if frozen['bulletsSha256'] != data['bulletsSha256']:
            raise ValueError('原五点摘要不符')
        frozen = prepare(frozen,proposal,jobs.provider,records)
        identity = jobs.provider.exhausted_model_identity(jobs.provider.text_settings())
        if (identity['provider'],identity['model']) != routing:
            raise ValueError('原模型身份变化')
        job['exhaustedContinuation'] = {'id':uuid.uuid4().hex,'scope':'approved_prepared_short_bullet_review_once',
            'requestId':data['requestId'],'preparedRequestDigest':jobs.digest(data),'preparedProposal':copy.deepcopy(proposal),
            'authorization':data['authorization'],'authorizedAt':jobs.stamp(),'originalError':job.get('error',''),
            'originalFailureUpdatedAt':job['updatedAt'],'originalStatus':job['status'],'inputDigest':job['inputDigest'],
            'receipts':copy.deepcopy(data['receipts']),'bulletsSha256':frozen['bulletsSha256'],
            'bulletSha256s':frozen['bulletSha256s'],'frozen':frozen,'frozenSha256':jobs.digest(frozen),'modelIdentity':identity,
            'limits':{'targetBullets':[3],'repairCalls':0,'freshReviewCalls':1,'initialCalls':0,'polishCalls':0,
                      'historicalRepairCalls':3,'historicalReviewCalls':4,'originalFormattingOnly':True},
            'phase':'queued','intents':{},'stageResponses':[],'history':[]}
        job.update(status='queued',runOwner=jobs.RUNTIME,stage='原短稿单次完整审校已排队',message='保留全部原回执和三次返修；不再改写五点')
        jobs.write_outcome(conn,state,revision,job); jobs.save(conn,job); jobs.ACTIVE.add(job['id'])
    try:
        jobs.THREAD_FACTORY(target=jobs.execute_exhausted_review,args=(owner,job['id']),daemon=True,name='listing-short-'+job['id'][:8]).start()
    except Exception as error:
        jobs.ACTIVE.discard(job['id'])
        with jobs.LOCK, jobs.database() as conn:
            current=jobs.owned(conn,owner,job['id']); current['exhaustedContinuation'].update(phase='dispatch_failed',error=str(error))
            current.update(status='needs_review'); jobs.save(conn,current)
        raise
    return jobs.public(job,reused=False)
