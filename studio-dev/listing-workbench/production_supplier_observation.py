"""Explicit observations of the active handed-off archive, via the original FIFO.

The handoff is immutable here. A new observation is not a product fact update,
SKU expansion, production approval, image request, or publication permission.
"""
import copy
import json
import os
from pathlib import Path
import re
import threading
import uuid

import app_paths

LOCK = threading.RLock()


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        previous = path.with_name(path.name + '.previous')
        prior_temporary = previous.with_name(previous.name + '.' + uuid.uuid4().hex + '.tmp')
        prior_temporary.write_bytes(path.read_bytes())
        os.replace(prior_temporary, previous)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    os.replace(temporary, path)


def _context(owner, workspace, data, queue):
    if not isinstance(data, dict) or set(data) != {'url', 'productionObservation'}:
        raise ValueError('原档案复查仅接受货源URL和独立生产观察范围')
    observation = data['productionObservation']
    if (not isinstance(observation, dict) or set(observation) != {'productId', 'requestId', 'reason'}
            or not isinstance(observation.get('requestId'), str)
            or not re.fullmatch(r'[A-Za-z0-9_-]{16,100}', observation['requestId'])
            or not isinstance(observation.get('reason'), str) or not observation['reason'].strip()
            or len(observation['reason']) > 500):
        raise ValueError('原档案复查必须绑定商品、持久请求号和具体原因')
    controller = json.loads((app_paths.DATA / 'continuous-production-controller.json').read_text('utf-8'))
    if (type(owner) is not int or controller.get('accountId') != owner
            or controller.get('enabled') is not True
            or controller.get('activeProductId') != observation.get('productId')
            or controller.get('executionMode') != 'current_chat_serial_existing_archives'):
        raise ValueError('当前账号未启用该原档案的串行生产，不新增货源观察')
    manifest = Path(controller['batchCheckpoint']).parent / 'backlog-with-original-jobs.json'
    if observation['productId'] not in {p['id'] for p in json.loads(manifest.read_text('utf-8'))}:
        raise ValueError('商品不属于原已交接批次，不扩大生产范围')
    product = next((p for p in workspace.get('products', []) if p.get('id') == observation['productId']), None)
    url = queue.canonical(data['url'])
    supplier = (product or {}).get('sourceImport', {}).get('supplier', {})
    if (not product or not product.get('sku') or product.get('sourceUrl') != url
            or supplier.get('url') != url or not queue.valid_supplier(supplier, url)):
        raise ValueError('缺少当前账号原商品、原父SKU和同款货源绑定')
    return product, observation, url


def _identity(owner, product, observation, url):
    return {'accountId': owner, 'productId': product['id'], 'parentSku': product['sku'],
            'sourceUrl': url, 'requestId': observation['requestId'], 'reason': observation['reason'],
            'source': 'active_original_archive_supplier_observation', 'updatesProduct': False,
            'imageOrListingRequests': 0, 'publicationRequests': 0}


def request(owner, workspace, data, queue):
    with LOCK:
        product, observation, url = _context(owner, workspace, data, queue)
        identity = _identity(owner, product, observation, url)
        path = app_paths.DATA / 'production-supplier-observations' / (observation['requestId'] + '.json')
        if path.exists():
            record = json.loads(path.read_text('utf-8'))
            if record['identity'] != identity:
                raise ValueError('原观察请求号已绑定其他输入；不能替换或重复采集')
        else:
            if queue.status().get('paused'):
                raise ValueError('正式货源队列已暂停，保留人工验证或未知请求现场，不新增复查')
            # Read first. A missing cache may be initialized from the existing
            # archive without a browser call, before freezing the revisit.
            # Never start an unjournalled queue request here.
            try:
                before = queue.item(url)
            except ValueError as error:
                if str(error) != '采集任务不存在':
                    raise
                queue.remember(copy.deepcopy(product['sourceImport']['supplier']))
                before = queue.item(url)
            refresh = None
            if before['status'] == 'collected':
                supplier = before['supplier']
                captured = supplier.get('capturedAt', supplier.get('retrievedAt'))
                if not captured:
                    raise ValueError('原采集缺少版本时间，保留原记录待核对')
                refresh = {'requestId': observation['requestId'], 'captureId': before['id'],
                           'capturedAt': captured, 'reason': observation['reason']}
            record = {'identity': identity, 'before': copy.deepcopy(before), 'refresh': refresh,
                      'phase': 'intent_persisted', 'queueCaptureId': before['id']}
            _write(path, record)
        try:
            # The queue's persisted refresh event makes this original intent
            # idempotent even if the HTTP request stopped before its reply.
            result = queue.request(url, refresh=record['refresh']) if record['refresh'] else queue.item(url)
            if result['id'] != record['queueCaptureId']:
                raise ValueError('原采集ID变化，不采用替代任务')
            record['lastResult'] = copy.deepcopy(result)
            record['phase'] = 'original_queue_observed'
            _write(path, record)
        except Exception as error:
            record['lastError'] = str(error)
            _write(path, record)
            raise
        return {**result, 'productionObservation': identity, 'handoffUnchanged': True}


def result(owner, workspace, data, queue):
    with LOCK:
        product, observation, url = _context(owner, workspace, data, queue)
        path = app_paths.DATA / 'production-supplier-observations' / (observation['requestId'] + '.json')
        record = json.loads(path.read_text('utf-8'))
        if record['identity'] != _identity(owner, product, observation, url):
            raise ValueError('只读取原观察范围，不能更换商品或货源')
        reply = queue.item(url)
        if reply['id'] != record['queueCaptureId']:
            raise ValueError('原采集ID变化，不采用替代任务')
        return {**reply, 'productionObservation': record['identity'], 'handoffUnchanged': True}
