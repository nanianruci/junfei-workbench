"""Read and recover previously saved task research reports."""
from urllib.parse import quote_plus, urlsplit, parse_qs
import re
import hashlib
import json
import sqlite3
import time
from contextlib import closing

import agent_center as agent


MARKET_DOMAINS = {
    'US': 'www.amazon.com', 'UK': 'www.amazon.co.uk', 'DE': 'www.amazon.de',
    'FR': 'www.amazon.fr', 'IT': 'www.amazon.it', 'ES': 'www.amazon.es',
    'JP': 'www.amazon.co.jp', 'CA': 'www.amazon.ca', 'AU': 'www.amazon.com.au',
    'IN': 'www.amazon.in', 'MX': 'www.amazon.com.mx', 'BR': 'www.amazon.com.br',
}

_WORD = re.compile(r"[a-z0-9]+", re.I)
_MIN_TITLE_JACCARD = 0.25


def title_tokens(value):
    return {word.lower() for word in _WORD.findall(str(value or '')) if len(word) > 1}


def observed_competitors(task, limit=3):
    """Choose research-only ASINs from this product's validated front-search captures.

    This does not establish exact-match or product-selection eligibility.
    """
    product = (task.get('snapshot') or {}).get('product') or {}
    research = product.get('selectionResearch') or {}
    reference = research.get('reference') or {}
    own_asin = str(reference.get('asin') or product.get('asin') or '').upper()
    market = str(task.get('profile', {}).get('marketplace') or '').upper()
    domain = MARKET_DOMAINS.get(market)
    title = product.get('name') or product.get('title') or ''
    wanted = title_tokens(title)
    if not own_asin or not domain or not wanted:
        return []
    observations = product.get('selectionObservations')
    if not isinstance(observations, list):
        return []
    ranked = {}
    for observation in observations:
        if not isinstance(observation, dict) or observation.get('captureType') != 'browser_front_search':
            continue
        if str(observation.get('asin', '')).upper() != own_asin or str(observation.get('marketplace', '')).upper() != market:
            continue
        parsed = urlsplit(str(observation.get('url') or ''))
        try:
            port = parsed.port
        except ValueError:
            continue
        if (parsed.scheme != 'https' or parsed.username or port not in (None, 443)
                or parsed.hostname not in (domain, domain.removeprefix('www.')) or parsed.path != '/s'):
            continue
        query = parse_qs(parsed.query).get('k', [''])[0].strip()
        search = observation.get('search') if isinstance(observation.get('search'), dict) else {}
        if not query or query != str(search.get('query') or '').strip():
            continue
        for row in search.get('results') or []:
            if not isinstance(row, dict):
                continue
            asin = str(row.get('asin') or '').upper()
            if not re.fullmatch(r'[A-Z0-9]{10}', asin) or asin == own_asin:
                continue
            tokens = title_tokens(row.get('title'))
            score = len(wanted & tokens) / len(wanted | tokens) if wanted and tokens else 0
            if score < _MIN_TITLE_JACCARD:
                continue
            prior = ranked.get(asin)
            if prior is None or score > prior['score']:
                ranked[asin] = {'asin': asin, 'title': str(row.get('title') or '')[:500],
                                'score': round(score, 4), 'sourceUrl': observation['url'][:1000],
                                'capturedAt': str(observation.get('capturedAt') or '')[:40],
                                'status': 'research_candidate_unverified'}
    return sorted(ranked.values(), key=lambda item: (-item['score'], item['asin']))[:max(1, min(3, limit))]


def search_plan(task):
    """Build browser hand-off links without pretending a competitor is verified."""
    product = task.get('snapshot', {}).get('product') or {}
    market = str(task.get('profile', {}).get('marketplace') or 'US').upper()
    title = str(product.get('name') or product.get('title') or '').strip()
    if not title:
        return {'status': 'blocked', 'requiresBrowserReview': True,
                'warning': '缺少产品标题，无法生成前台竞品搜索计划'}
    query = ' '.join(title.split())[:180]
    encoded = quote_plus(query)
    domain = MARKET_DOMAINS.get(market, MARKET_DOMAINS['US'])
    return {
        'status': 'needs_browser',
        'marketplace': market,
        'query': query,
        'amazonUrl': f'https://{domain}/s?k={encoded}',
        'sellerSpriteUrl': 'https://www.sellersprite.com/',
        'requiresBrowserReview': True,
        'warning': '前台搜索和 SellerSprite 入口仅用于人工核验候选 ASIN、同款关系及排名；不会自动认定竞品、写入研究证据或调用付费服务',
    }


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()


def snapshot(workspace, task):
    pid, market = task['productId'], task['profile']['marketplace']
    return {'product': next((p for p in workspace['products'] if p['id'] == pid), None),
            'listing': workspace.get('copy', {}).get(pid + '-' + market, {}),
            'review': workspace.get('reviews', {}).get(pid, {})}


def report(user, tid):
    with agent.LOCK, closing(agent.connect()) as c:
        task = agent.owned(c, user, tid)
    if not task.get('researchReportAvailable'):
        raise ValueError('没有已保存的竞品研究报告')
    raw = (agent.DATA / 'agent-results' / tid / 'research-report.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != task['researchAttempt']['sha256']:
        raise ValueError('研究报告文件已变更，请核对')
    return json.loads(raw)


def save_plan(user, task, plan):
    """Persist the browser hand-off plan so it remains auditable after refresh/restart."""
    raw = json.dumps(plan, ensure_ascii=False, sort_keys=True).encode('utf-8')
    folder = agent.DATA / 'agent-results' / task['id']
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / 'research-plan.json'
    digest_value = hashlib.sha256(raw).hexdigest()
    if path.exists():
        existing = path.read_bytes()
        if hashlib.sha256(existing).hexdigest() != digest_value:
            raise ValueError('研究核验计划已变化，请先核对旧计划')
    else:
        path.write_bytes(raw)
    with agent.LOCK, closing(agent.connect()) as c, c:
        current = agent.owned(c, user, task['id'])
        current['researchPlanAvailable'] = True
        current['researchPlanSha256'] = digest_value
        agent.put(c, current)
        if not current.get('researchPlanRecorded'):
            current['researchPlanRecorded'] = True
            agent.event(c, current, 'research_plan_saved', '竞品浏览器核验计划已保存；未调用付费服务', sha256=digest_value)
            agent.put(c, current)
    return plan


def plan_report(user, tid):
    with agent.LOCK, closing(agent.connect()) as c:
        task = agent.owned(c, user, tid)
    if not task.get('researchPlanAvailable'):
        raise ValueError('没有已保存的竞品核验计划')
    raw = (agent.DATA / 'agent-results' / tid / 'research-plan.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != task.get('researchPlanSha256'):
        raise ValueError('竞品核验计划文件已变更，请核对')
    return json.loads(raw)


def collect(user, task):
    baseline = agent.inspect_research(task)
    if baseline['ok']:
        return baseline  # Existing usable research does not trigger a paid refresh.
    with agent.LOCK, closing(agent.connect()) as c:
        current = agent.owned(c, user, task['id'])
    attempt = current.get('researchAttempt')
    if attempt:
        if attempt['state'] != 'saved':
            raise ValueError('旧竞品研究结果尚未确认，请核对原记录')
        return apply_report(user, task, report(user, task['id']))
    return baseline


def apply_report(user, task, result):
    probe = json.loads(json.dumps(task))
    market = task['profile']['marketplace']
    probe['snapshot']['product'].setdefault('competitorResearch', {})[market] = result
    check = agent.inspect_research(probe)
    if not check['ok']:
        errors = [str(s.get('error')) for s in result['sources'] if isinstance(s, dict) and s.get('error')]
        return {**check, 'reportAvailable': True, 'issues': check['issues'] + errors,
                'note': '未取得可用研究数据；报告保留，不重复请求，不用空数据覆盖原资料'}
    with agent.LOCK, closing(agent.connect()) as c, c:
        current = agent.owned(c, user, task['id'])
        if digest(task['snapshot']['product']) != current['researchAttempt']['productHash']:
            return {'ok': False, 'reportAvailable': True, 'issues': ['研究后产品资料已变化；请对比报告，不自动采用旧分析或再次付费']}
        with closing(sqlite3.connect(agent.DATA / 'studio.sqlite3', timeout=30)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT revision, body FROM workspace WHERE id=1').fetchone()
            if not row: raise ValueError('工作台资料不存在；研究报告已保留')
            workspace = json.loads(row[1])
            if snapshot(workspace, task) != task['snapshot']:
                return {'ok': False, 'reportAvailable': True, 'issues': ['采集期间资料或文案发生变化；报告已保留，未覆盖，请对比处理']}
            product = next(p for p in workspace['products'] if p['id'] == task['productId'])
            product.setdefault('competitorResearch', {})[market] = result
            workspace.setdefault('reviews', {}).setdefault(task['productId'], {})['copy'] = False
            revision = row[0] + 1
            db.execute('UPDATE workspace SET revision=?, body=? WHERE id=1', (revision, json.dumps(workspace, ensure_ascii=False)))
        current.setdefault('revisions', []).append({'at': time.time(), 'snapshot': current['snapshot'],
                                                  'results': current['results'], 'reason': '自动竞品研究更新资料'})
        current.update(snapshot=snapshot(workspace, task), workspaceRevision=revision)
        agent.put(c, current)
        agent.event(c, current, 'research_applied', '来源及关键词已保存到工作台；下一阶段使用同一研究结果，文案需重新审核', revision=revision)
    return {**check, 'reportAvailable': True, 'note': '已采用真实来源研究结果；数据存在不等于同款、搜索量及相关性已独立验证'}
