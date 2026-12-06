"""Account-local Amazon store observations and historical market reports."""
from contextlib import contextmanager
import json
import math
import re
import sqlite3
import time
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
import app_paths

DB = app_paths.DATA / 'market_research.sqlite3'
RATE_ROOT = app_paths.APP / 'data' / 'logistics'


@contextmanager
def connect():
    c = sqlite3.connect(DB, timeout=20)
    c.execute('CREATE TABLE IF NOT EXISTS reports(id TEXT PRIMARY KEY, body TEXT NOT NULL, created REAL)')
    c.commit()
    try:
        with c:
            yield c
    finally:
        c.close()


def save(report):
    with connect() as c:
        c.execute('INSERT OR REPLACE INTO reports VALUES(?,?,?)', (report['id'], json.dumps(report, ensure_ascii=False), report['created']))
    return report


def get(report_id):
    with connect() as c:
        row = c.execute('SELECT body FROM reports WHERE id=?', (report_id,)).fetchone()
    if not row:
        raise ValueError('选品记录不存在')
    r = json.loads(row[0])
    if r['status'] == 'running':
        r.update(status='interrupted', stage='服务已重启，查询中断；已有数据保留，请新建查询')
    return r


def save_seller_store_capture(observation):
    """Wrap account-local visible storefront data in the existing candidate intake."""
    captured = datetime.fromisoformat(observation['capturedAt'].replace('Z', '+00:00'))
    candidates = []
    for item in observation['products']:
        candidates.append({
            'asin': item['asin'], 'market': observation['marketplace'],
            'title': item['title'], 'price': None, 'monthlySales': None,
            'ratings': None, 'rating': None, 'brand': item['brandText'],
            'fulfillment': '', 'imageUrl': item['imageUrl'],
            'pkgWeight': '', 'pkgDimensions': '', 'category': '',
            'riskStatus': '待核验：卖家身份、FBM、近7天上架、同款排名、知识产权与货源',
            'source': 'Amazon seller storefront visible page',
            'raw': {'productCard': item, 'storeObservation': observation},
            'freight': {'status': 'missing', 'reason': '店铺页观察无自有货源包装数据'},
        })
    report = {
        'id': uuid.uuid4().hex, 'created': time.time(), 'status': 'completed',
        'stage': '店铺页面采集完成；商品仅为未核验观察',
        'request': {'mode': 'seller-store', 'query': observation['sellerId'],
                    'market': observation['marketplace'], 'month': '',
                    'collectionDate': captured.date().isoformat(), 'ai': False,
                    'source': 'Amazon visible storefront page'},
        'evidence': [{'tool': 'Amazon visible storefront page',
                      'arguments': {'url': observation['url'], 'sellerId': observation['sellerId']},
                      'fetchedAt': time.time(), 'data': observation}],
        'candidates': candidates, 'warnings': [observation['limitations']],
        'analysis': None,
    }
    return save(report)


def history():
    with connect() as c:
        rows = c.execute('SELECT body FROM reports ORDER BY created DESC LIMIT 60').fetchall()
    reports = [get(json.loads(row[0])['id']) for row in rows]
    return {'items': [{k: r.get(k) for k in ('id','created','status','stage','request','warnings')} for r in reports]}


def number(value):
    if isinstance(value, bool) or value in ('', None): return None
    try:
        n = float(str(value).replace(',', '').replace('$', ''))
        return n if math.isfinite(n) else None
    except (TypeError, ValueError): return None


def validate(data):
    mode = data.get('mode', 'discover')
    if mode not in ('discover', 'keyword', 'asin'): raise ValueError('不支持的调研入口')
    query = str(data.get('query', '')).strip()
    if len(query) > 250: raise ValueError('关键词过长')
    if mode != 'discover' and not query: raise ValueError('请填写关键词或 ASIN')
    if mode == 'asin' and not re.fullmatch(r'[A-Z0-9]{10}', query.upper()): raise ValueError('ASIN 应为10位字母数字')
    market = data.get('market', 'US')
    if market not in ('US','UK'): raise ValueError('当前支持美国和英国站')
    now = datetime.now(timezone(timedelta(hours=8)))
    previous = now.replace(day=1) - timedelta(days=1)
    month = str(data.get('month') or previous.strftime('%Y%m'))
    if not re.fullmatch(r'20\d{2}(0[1-9]|1[0-2])', month) or month >= now.strftime('%Y%m'): raise ValueError('请选择已经结束的历史月份')
    out = {'mode':mode,'query':query.upper() if mode=='asin' else query,'market':market,'month':month,'ai':data.get('ai',True) is True}
    for key, default, low, high in [('minPrice',15,0,10000),('maxPrice',60,0,10000),('minUnits',30,0,1000000),('maxRatings',500,0,10000000),('limit',10,1,30)]:
        n = number(data.get(key,default))
        if n is None or not low <= n <= high: raise ValueError('筛选范围无效：'+key)
        out[key] = int(n) if key in ('minUnits','maxRatings','limit') else n
    if out['minPrice'] > out['maxPrice']: raise ValueError('最低售价不能高于最高售价')
    out['sellerNation'] = 'CN' if data.get('sellerNation','CN')=='CN' else ''
    return out


def rows(payload):
    if isinstance(payload,list): return [r for r in payload if isinstance(r,dict)]
    if isinstance(payload,dict):
        for key in ('items','list','rows','records','data'):
            if key in payload:
                found = rows(payload[key])
                if found: return found
    return []


def candidate(row, market):
    asin = str(row.get('asin','')).upper()
    if not re.fullmatch(r'[A-Z0-9]{10}',asin): return None
    return {'asin':asin,'market':market,'title':str(row.get('title') or row.get('productTitle') or asin),
            'price':number(row.get('price')),'monthlySales':number(row.get('totalUnits',row.get('units'))),
            'ratings':number(row.get('ratings',row.get('reviews'))),'rating':number(row.get('rating')),
            'brand':str(row.get('brand','')),'fulfillment':str(row.get('fulfillment','')),
            'imageUrl':str(row.get('imageUrl','')),'pkgWeight':str(row.get('pkgWeight','')),
            'pkgDimensions':str(row.get('pkgDimensions','')),'category':str(row.get('nodeLabelPath','')),
            'riskStatus':'待核查：类目限制、资质、商标、外观及结构专利、素材授权','source':'卖家精灵','raw':row}


def auto_select_candidates(report_id, limit=10):
    """Choose a review queue from saved market signals; never assert product eligibility.

    Demand/review signals prioritize which candidates receive free evidence checks
    first. Unknown metrics retain the report's source order and are explicitly
    marked, which is especially important for visible seller-store observations.
    """
    report = get(report_id)
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError('自动筛选数量须为1至30')
    if not 1 <= limit <= 30:
        raise ValueError('自动筛选数量须为1至30')
    candidates = report.get('candidates') or []
    request = report.get('request') or {}
    if request.get('mode') == 'asin':
        limit = 1
    else:
        requested = number(request.get('limit'))
        if requested and requested > 0:
            limit = min(limit, int(requested))

    scored = []
    for index, item in enumerate(candidates):
        sales = number(item.get('monthlySales'))
        ratings = number(item.get('ratings'))
        price = number(item.get('price'))
        # Historical sales are a demand proxy; review count is a coarse
        # competition proxy. This is an ordering aid, not a profit/eligibility score.
        score = None
        if sales is not None and sales >= 0 and ratings is not None and ratings >= 0:
            score = math.log1p(sales) - 0.35 * math.log1p(ratings)
        in_price_band = (price is not None and
                         (number(request.get('minPrice')) is None or price >= number(request.get('minPrice'))) and
                         (number(request.get('maxPrice')) is None or price <= number(request.get('maxPrice'))))
        scored.append((index, item, score, in_price_band, sales, ratings, price))

    # Use saved metrics when both are present; stable source order otherwise.
    scored.sort(key=lambda row: (row[2] is None,
                                -(row[2] + (0.15 if row[3] else 0)) if row[2] is not None else 0,
                                row[0], str(row[1].get('asin', ''))))
    picked = []
    for index, item, score, in_band, sales, ratings, price in scored[:limit]:
        signals = []
        if sales is not None: signals.append(f'历史月销量观察 {sales:g}')
        if ratings is not None: signals.append(f'评论数观察 {ratings:g}')
        if price is not None: signals.append(f'价格观察 {price:g}')
        picked.append({
            'asin': item.get('asin'), 'title': item.get('title', ''),
            'sourceIndex': index, 'priorityScore': round(score, 4) if score is not None else None,
            'reason': ('；'.join(signals) if signals else '无可用于排序的数值，沿用来源顺序') +
                      ('；价格位于本次筛选区间' if in_band else ''),
            'status': 'review_queue_only',
        })
    return {'reportId': report_id, 'limit': limit, 'candidates': picked,
            'note': '此排序只决定先运行免费证据核验，不代表需求预测、利润判断、同款确认或选品合格；资格仍由硬证据门槛决定。'}


def channels(market='US'):
    result=[];seen=set()
    for f in sorted(RATE_ROOT.glob('*.json')):
        data=json.loads(f.read_text(encoding='utf8'))
        for row in data.get('records',[]):
            name=row.get('channel_name') or row.get('channel_code','')
            key=f.name+'|'+str(row.get('channel_code',''))
            if row.get('country_code')==market and key not in seen:
                seen.add(key);result.append({'id':key,'name':name,'source':f.name,'sourceDate':data.get('source_header')})
    return result


def freight(data):
    weight=number(data.get('weightKg'));dims=[number(data.get(k)) for k in ('lengthCm','widthCm','heightCm')]
    if weight is None or weight<=0 or any(v is None or v<=0 for v in dims):raise ValueError('请填写包装实重和长宽高，均须大于0')
    channel=str(data.get('channel',''));options=channels(data.get('market','US'));option=next((c for c in options if c['id']==channel),None)
    if not option:raise ValueError('请选择报价表中的物流渠道')
    file,code=channel.split('|',1);raw=json.loads((RATE_ROOT/file).read_text(encoding='utf8'));bill=max(weight,math.prod(dims)/8000);grams=math.ceil(bill*1000)
    tier=next((r for r in raw['records'] if r.get('country_code')==data.get('market','US') and str(r.get('channel_code',''))==code and number(r.get('start_weight')) is not None and number(r.get('end_weight')) is not None and r['start_weight']<=grams<=r['end_weight']),None)
    if not tier:raise ValueError('计费重超出该渠道报价区间')
    rate=number(tier.get('first_freight'));handling=number(tier.get('handling_fee'))
    if rate is None or handling is None:raise ValueError('该档报价缺少公斤价或处理费')
    result={'chargeableKg':round(bill,4),'volumetricKg':round(math.prod(dims)/8000,4),'freightCny':round(bill*rate+handling,2),'channel':option,'sourceRow':tier.get('source_row'),'rateCnyKg':rate,'handlingCny':handling,'warnings':['估算；请确认该线路接收此类产品。报价有效期、最低计费、进位、税费及燃油费待核实。美国8–10天为用户提供参考时效。'],'profit':None}
    price,cost,fx,fee,other=[number(data.get(k)) for k in ('price','costCny','exchangeRate','feePercent','otherCny')]
    if all(x is not None for x in (price,cost,fx,fee,other)):
        if price<=0 or cost<0 or fx<=0 or not 0<=fee<=100 or other<0:raise ValueError('售价、成本、汇率或费用比例无效')
        revenue=price*fx;profit=revenue*(1-fee/100)-cost-other-result['freightCny']
        result['profit']={'cny':round(profit,2),'marginPercent':round(profit/revenue*100,2),'scope':'按填写成本与费用假设的估算；其他费用应包含包装、税费、广告和退货预留。'}
    return result


def estimate_package(c):
    weight=c['pkgWeight'].lower();dims=c['pkgDimensions'].lower()
    wn=re.findall(r'\d+(?:\.\d+)?',weight);dn=re.findall(r'\d+(?:\.\d+)?',dims)
    if not wn or len(dn)!=3:return {'status':'missing','reason':'缺包装实重/长宽高，不能估算运费'}
    kg=float(wn[0]);v=list(map(float,dn))
    if 'pound' in weight or 'lb' in weight:kg*=.45359237
    elif 'ounce' in weight or 'oz' in weight:kg*=.028349523125
    elif 'kg' not in weight and re.search(r'\bg\b|gram',weight):kg/=1000
    elif 'kg' not in weight:return {'status':'missing','reason':'包装重量单位未知'}
    if 'inch' in dims or '"' in dims:v=[n*2.54 for n in v]
    elif 'cm' not in dims:return {'status':'missing','reason':'包装尺寸单位未知'}
    return {'status':'reference','weightKg':round(kg,4),'lengthCm':round(v[0],3),'widthCm':round(v[1],3),'heightCm':round(v[2],3),'chargeableKg':round(max(kg,math.prod(v)/8000),4),'reason':'竞品包装仅作参考；选择实际可用渠道后估算，自有货源包装需复测'}


def import_products(report_id, asins, workspace, user):
    r=get(report_id)
    if not isinstance(asins,list) or not 1<=len(asins)<=30:raise ValueError('请勾选1–30个候选')
    by={c['asin']:c for c in r['candidates']}
    if any(a not in by for a in asins):raise ValueError('候选不属于该调研记录')
    workspace.setdefault('products',[]);workspace.setdefault('copy',{});workspace.setdefault('reviews',{})
    added=[];skipped=[]
    import product_archive
    for asin in dict.fromkeys(asins):
        research = {'reportId': r['id'],
                    'sourceMonth': r['request'].get('month') or r['request'].get('collectionDate') or 'seller-store-observation',
                    'analysis': next((x for x in (r.get('analysis') or {}).get('recommendations', []) if x['asin'] == asin), None)}
        product, created = product_archive.ensure(workspace, user, by[asin], research)
        if created:
            product['productionReview']['remainingIssue'] = '待找货源、核实自有产品事实、物流成本、类目资质和侵权风险；不可直接生产发布。'
            added.append(product['id'])
        else:
            skipped.append(asin)
    return {'added':added,'skipped':skipped}
