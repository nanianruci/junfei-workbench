"""Account-local FIFO from a saved product to a verified ERP draft."""
import hashlib
import json
import logging
import sqlite3
import threading
import time
import uuid
from contextlib import closing, contextmanager

import app_paths
import erp_collection as erp
import listing_jobs
import supplier_variants
import variant_colours


STAGES = {'prepare': '检查资料', 'listing': 'Listing 文案', 'images': '商品配图',
          'export': '交付备份', 'erp': 'ERP 草稿', 'done': 'ERP 草稿已核验'}
WORKER_LOCK = threading.Lock()
WORKERS = {}


@contextmanager
def database():
    with closing(sqlite3.connect(app_paths.DATA / 'product-production.sqlite3', timeout=20)) as conn, conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS jobs(
            sequence INTEGER PRIMARY KEY, owner INTEGER NOT NULL, product_id TEXT NOT NULL,
            status TEXT NOT NULL, body TEXT NOT NULL, UNIQUE(owner, product_id))''')
        yield conn


def workspace():
    with closing(sqlite3.connect(app_paths.DATA / 'studio.sqlite3', timeout=20)) as conn:
        row = conn.execute('SELECT revision, body FROM workspace WHERE id=1').fetchone()
    return (row[0], json.loads(row[1])) if row else (0, {'products': [], 'copy': {}, 'reviews': {}})


def update_product(product, revised):
    """Update only this product and reject edits made during expensive checks."""
    with closing(sqlite3.connect(app_paths.DATA / 'studio.sqlite3', timeout=20)) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        revision, raw = conn.execute('SELECT revision, body FROM workspace WHERE id=1').fetchone()
        state = json.loads(raw)
        current = erp.product_for(state, product['id'])
        if current == revised:
            return
        if current != product:
            raise ValueError('商品资料在核验期间已修改，请检查后继续原任务')
        current.update(revised)
        conn.execute('UPDATE workspace SET revision=?, body=? WHERE id=1',
                     (revision + 1, json.dumps(state, ensure_ascii=False)))


def saved_drafts(owner, *, product_id=None):
    from product_progress import rows
    clause = 'WHERE account_id=?' + (' AND product_id=?' if product_id is not None else '')
    values = (owner,) if product_id is None else (owner, product_id)
    return [json.loads(row[0]) for row in rows(erp.ROOT, 'jobs.sqlite3', 'jobs', 'body', clause, values)]


def is_verified(draft):
    return (draft.get('status') == 'verified' and draft.get('published') is False
            and str(draft.get('draftId') or '').isdigit() and bool(draft.get('verifiedAt')))


def public_job(job):
    result = {k: job[k] for k in ('id', 'productId', 'parentSku', 'status', 'stage', 'destinationId',
              'error', 'createdAt', 'updatedAt', 'listingJobId', 'erpJobId', 'draftId', 'draftUrl') if k in job}
    result['phase'] = STAGES[job['stage']]
    return result


def overview(owner):
    with database() as conn:
        jobs = [public_job(json.loads(row[0])) for row in conn.execute(
            'SELECT body FROM jobs WHERE owner=? ORDER BY sequence', (owner,))]
    drafts = [{key: draft.get(key) for key in ('id', 'productId', 'parentSku', 'draftId', 'draftUrl', 'store',
               'marketplace', 'destinationId', 'verifiedAt')} for draft in saved_drafts(owner) if is_verified(draft)]
    destinations = [{key: target.get(key) for key in ('id', 'name', 'store', 'marketplace')}
                    for target in erp.destinations(owner)]
    revision, state = workspace()
    supplier_checks = {}
    for product in state.get('products', []):
        check = supplier_variants.production_readiness(product)
        if check['required']:
            supplier_checks[product['id']] = check
    return {'jobs': jobs, 'drafts': drafts, 'destinations': destinations,
            'revision': revision, 'supplierChecks': supplier_checks}


def target_for(product, destinations, requested):
    market = product.get('sourceImport', {}).get('market') or product.get('market') or 'US'
    targets = [target for target in destinations if target.get('marketplace') == market
               and (not requested or target['id'] == requested)]
    if len(targets) != 1:
        raise ValueError(f'请为 {market} 站配置并选择唯一的 ERP 草稿店铺')
    return targets[0]


def target_identity(target):
    return {key: target.get(key) for key in ('id', 'marketplace', 'store', 'storeId', 'erpAccount',
                                            'erpUserId', 'marketId', 'marketplaceId', 'seller')}


def enqueue(owner, data):
    if not isinstance(data, dict) or set(data) - {'productId', 'productIds', 'destinationId'}:
        raise ValueError('制作请求无效')
    one = data.get('productId')
    many = data.get('productIds')
    requested = data.get('destinationId')
    ids = [one] if one is not None and many is None else many if one is None else None
    if (not isinstance(ids, list) or not ids or any(not isinstance(pid, str) or not pid for pid in ids)
            or (requested is not None and not isinstance(requested, str))):
        raise ValueError('请选择需要制作的商品和草稿店铺')
    wanted = set(ids)
    _, state = workspace()
    # New products are inserted at the top of the archive, so process the oldest
    # saved product first within a batch. Existing queue positions stay fixed.
    ordered = [p for p in reversed(state['products']) if p['id'] in wanted]
    if len(ordered) != len(wanted):
        raise ValueError('部分商品已不存在于当前账号产品档案')
    drafts = {(draft['productId'], draft.get('parentSku')) for draft in saved_drafts(owner) if is_verified(draft)}
    destinations = erp.destinations(owner)
    now = time.time()
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        result = []
        skipped = []
        for product in ordered:
            pid, sku = product['id'], product.get('sku')
            row = conn.execute('SELECT body FROM jobs WHERE owner=? AND product_id=?', (owner, pid)).fetchone()
            if row:
                job = json.loads(row[0])
                if sku != job['parentSku']:
                    raise ValueError('商品父 SKU 已变化，先核对原制作记录')
                if requested and job['destinationId'] != requested:
                    raise ValueError('此商品已有其他目标的制作任务，请沿原店铺继续')
                if job['status'] == 'blocked' and one is not None:
                    job.update(status='queued', error='', resumeDraft=job['stage'] == 'erp', updatedAt=now)
                    conn.execute('UPDATE jobs SET status=?,body=? WHERE owner=? AND product_id=?',
                                 ('queued', json.dumps(job, ensure_ascii=False), owner, pid))
            else:
                if (pid, sku) in drafts:
                    continue
                check = supplier_variants.production_readiness(product)
                if not check['ready']:
                    if one is not None:
                        raise ValueError('货源规格待核对：' + ' '.join(check['issues']))
                    skipped.append({'productId': pid, 'parentSku': sku, 'issues': check['issues']})
                    continue
                target = target_for(product, destinations, requested)
                job = {'id': uuid.uuid4().hex, 'owner': owner, 'productId': pid, 'parentSku': sku,
                       'destinationId': target['id'], 'market': target['marketplace'], 'status': 'queued',
                       'targetIdentity': target_identity(target), 'stage': 'prepare',
                       'createdAt': now, 'updatedAt': now}
                conn.execute('INSERT INTO jobs(owner,product_id,status,body) VALUES(?,?,?,?)',
                             (owner, pid, 'queued', json.dumps(job, ensure_ascii=False)))
            result.append(public_job(job))
    ensure_worker(owner)
    return {'jobs': result, 'skipped': skipped}


def save(job, **changes):
    job.update(changes, updatedAt=time.time())
    with database() as conn:
        conn.execute('UPDATE jobs SET status=?,body=? WHERE owner=? AND product_id=?',
                     (job['status'], json.dumps(job, ensure_ascii=False), job['owner'], job['productId']))


def head(owner):
    with database() as conn:
        row = conn.execute("SELECT body FROM jobs WHERE owner=? AND status IN ('queued','running','blocked') "
                           'ORDER BY sequence LIMIT 1', (owner,)).fetchone()
    return json.loads(row[0]) if row else None


def draft_context(job):
    pid = job['productId']
    key = pid + '-' + job['market']
    with closing(sqlite3.connect(app_paths.DATA / 'studio.sqlite3', timeout=20)) as conn:
        rows = conn.execute('''SELECT p.value, (SELECT c.value FROM json_each(w.body,'$.copy') c WHERE c.key=?)
            FROM workspace w, json_each(w.body,'$.products') p WHERE w.id=1 AND json_extract(p.value,'$.id')=?
            LIMIT 2''', (key, pid)).fetchall()
    if len(rows) != 1:
        raise ValueError('原制作档案不存在或编号重复，请核对产品档案')
    product = json.loads(rows[0][0])
    if product.get('sku') != job['parentSku']:
        raise ValueError('原制作任务的父 SKU 已变化，请核对原记录')
    target = target_for(product, erp.destinations(job['owner']), job['destinationId'])
    if job.get('targetIdentity', target_identity(target)) != target_identity(target):
        raise ValueError('ERP 草稿店铺身份发生变化，请恢复原目标后继续')
    listing = json.loads(rows[0][1]) if rows[0][1] else {}
    return {'products': [product], 'copy': {key: listing}}, product, target, listing


def prepare(job, product, target):
    import agent_center
    import agent_erp_collection
    from image_engine import require_codex
    from production_images import preflight, sources
    prior = agent_erp_collection.saved_job(job['owner'], product['id'], target['id'])
    if prior:
        save(job, stage='erp', erpJobId=prior['id'])
        return
    supplier_variants.require_production_readiness(product)
    agent_erp_collection.assert_no_legacy_operations(job['owner'], {
        'id': job['id'], 'productId': product['id'], 'profile': target,
        'snapshot': {'product': product}}, agent_center.DB)
    commerce = erp.inputs.commerce(job['owner'], product, target, erp.eligible_variant_rows(product))
    erp.inputs.transport(job['owner'], product, commerce)
    if not (product.get('engineGallerySelection') or product.get('generatedGallerySelection')):
        if not product.get('masterColor'):
            groups = variant_colours.catalog(product)
            source_asin = (product.get('sourceImport') or {}).get('asin')
            preferred = next((key for key, group in groups.items() if any(
                child.get('asin') == source_asin for child in group['children'])), None)
            key = preferred or next(iter(groups), None)
            revised, _ = variant_colours.set_master(product, {'colorKey': key, 'confirmed': True},
                                                    f"production:{job['owner']}")
            update_product(product, revised)
            product = revised
        groups, _, _ = preflight(product)
        for key, group in groups.items():
            if not next(sources(product, key, groups), None):
                raise ValueError('缺少清晰且有原文件哈希的同色供应商图：' + group['color'])
        require_codex()
    save(job, stage='listing')


def listing_complete(copy):
    bullets = copy.get('bullets') or ''
    if isinstance(bullets, str):
        bullets = [line.strip() for line in bullets.splitlines() if line.strip()]
    return (60 <= len(copy.get('title') or '') <= 75 and len(bullets) == 5
            and all(copy.get(k) for k in ('description', 'terms')))


def make_listing(job, product, listing):
    owner, pid, market = job['owner'], product['id'], job['market']
    job_id = job.get('listingJobId')
    if not job_id and listing_complete(listing):
        save(job, stage='images')
        return
    if not job_id:
        history = listing_jobs.list_jobs(owner, productId=pid, market=market)
        current = history[0] if history else None
        if current and current['status'] not in ('applied', 'superseded'):
            result = current
        else:
            supplier_variants.require_production_readiness(product)
            result = listing_jobs.start(owner, {'productId': pid, 'market': market, 'requestId': job['id']})
        save(job, listingJobId=result['id'])
        return
    native = listing_jobs.status(owner, job_id)
    if native['status'] in ('queued', 'running'):
        return
    if native['status'] == 'ready':
        listing_jobs.apply(owner, job_id)
        return
    # An operator may have resolved the original warning and saved the final copy.
    if listing_complete(listing) and native['status'] not in ('uncertain', 'interrupted'):
        save(job, stage='images')
        return
    raise ValueError('请核对原文案任务 ' + job_id + ' · ' + (native.get('message') or native['status']))


def make_images(job, product):
    import image_engine_gallery as gallery
    import production_images
    supplier_variants.require_production_readiness(product)
    if product.get('engineGallerySelection'):
        gallery.resolve(product)
    elif not product.get('generatedGallerySelection'):
        prepared = production_images.preflight(product)
        selection = production_images.selection(job, product, prepared, save)
        if not selection:
            return
        selected, _ = gallery.freeze(selection, product)
        revised = dict(product)
        gallery.store_selection(revised, selected)
        update_product(product, revised)
    save(job, stage='export')


def export_path(job):
    return app_paths.DATA / 'production-deliveries' / job['id'] / 'delivery.zip'


def content_signature(product, listing):
    return hashlib.sha256(json.dumps([product, listing], sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def export_delivery(job, product, listing):
    import delivery_export
    if not listing_complete(listing):
        raise ValueError('请先核对已保存的完整 Listing 文案')
    archive = export_path(job)
    archive.parent.mkdir(parents=True, exist_ok=True)
    data = delivery_export.build(product, listing)
    temporary = archive.with_suffix('.tmp')
    temporary.write_bytes(data)
    temporary.replace(archive)
    save(job, stage='erp', exportContent=content_signature(product, listing))


def complete(job, draft):
    save(job, status='completed', stage='done', error='', erpJobId=draft['id'],
         draftId=draft['draftId'], draftUrl=draft.get('draftUrl'))


def make_draft(job, state, product, listing):
    from agent_erp_collection import saved_job
    target = job['destinationId']
    prior = saved_job(job['owner'], product['id'], target)
    if prior:
        if job.get('erpJobId') and prior['id'] != job['erpJobId']:
            raise ValueError('原 ERP 任务号与当前记录不同，请先对账')
        if prior.get('parentSku') != job['parentSku']:
            raise ValueError('原 ERP 草稿的父 SKU 与当前制作档案不同，请先对账')
        if not job.get('erpJobId'):
            save(job, erpJobId=prior['id'])
        if is_verified(prior):
            complete(job, prior)
            return
        snapshot = erp.public(prior)
        if snapshot['status'] in ('queued', 'running'):
            return
        if not job.get('resumeDraft'):
            raise ValueError('请核对原 ERP 任务 ' + prior['id'] + ' · ' + (snapshot.get('error') or snapshot['phase']))
    elif job.get('erpJobId'):
        raise ValueError('原 ERP 任务记录暂不可读，请先对账')
    elif not export_path(job).is_file() or job.get('exportContent') != content_signature(product, listing):
        save(job, stage='export')
        return
    # One explicit continuation is consumed before calling the existing ERP
    # reconciliation entry point. That entry point owns all remote replay gates.
    save(job, resumeDraft=False)
    native = erp.start(job['owner'], state, {'productId': product['id'], 'destinationId': target,
                                           'expectedListing': listing},
                       expected_job_id=prior['id'] if prior else None, resume_existing=prior is not None)
    save(job, erpJobId=native['id'])


def tick(owner):
    job = head(owner)
    if not job or job['status'] == 'blocked':
        return False
    try:
        if job['status'] == 'queued':
            save(job, status='running')
        state, product, target, listing = draft_context(job)
        stage = job['stage']
        if stage == 'prepare':
            prepare(job, product, target)
        elif stage == 'listing':
            make_listing(job, product, listing)
        elif stage == 'images':
            make_images(job, product)
        elif stage == 'export':
            export_delivery(job, product, listing)
        elif stage == 'erp':
            make_draft(job, state, product, listing)
    except (ValueError, OSError) as error:
        save(job, status='blocked', error=str(error))
    except Exception:
        logging.exception('Production task %s failed', job['id'])
        save(job, status='blocked', error='制作任务暂时无法继续，请查看原任务记录或服务日志')
    return True


def run(owner, wake):
    while True:
        try:
            working = tick(owner)
        except sqlite3.Error:
            logging.exception('Could not read production queue for account %s', owner)
            working = False
        wake.wait(3 if working else 20)
        wake.clear()


def ensure_worker(owner):
    with WORKER_LOCK:
        if owner not in WORKERS:
            wake = threading.Event()
            threading.Thread(target=run, args=(owner, wake), daemon=True,
                             name=f'product-production-{owner}').start()
            WORKERS[owner] = wake
        WORKERS[owner].set()


def start_workers():
    if not (app_paths.DATA / 'product-production.sqlite3').is_file():
        return
    with database() as conn:
        owners = [row[0] for row in conn.execute("SELECT DISTINCT owner FROM jobs WHERE status IN ('queued','running')")]
    for owner in owners:
        ensure_worker(owner)
