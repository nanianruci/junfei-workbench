"""Merge actual browser observations only; never qualifies or imports products."""
from pathlib import Path
import csv
import json
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'outputs/cyclic30-A1CL1EHU54VFT9-20261104'


def read(name):
    return json.loads((OUT / name).read_text(encoding='utf-8'))


def save(name, value):
    path = OUT / name
    backup = path.with_name(path.stem + '-before-resume-20261105' + path.suffix)
    if path.exists() and not backup.exists():
        backup.write_bytes(path.read_bytes())
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


products, keywords, edges = read('products.json'), read('keywords.json'), read('edges.json')
known = {p['asin'] for p in products}
edge_keys = {(e['from_type'], e['from_id'], e['relation'], e['to_type'], e['to_id']) for e in edges}
search, store = read('search-velvet-hooded-ruffle-20261105.json'), read('store-A28XD8KEJK6AAY-20261105.json')


def edge(a, aid, relation, b, bid, observation):
    key = a, aid, relation, b, bid
    if key not in edge_keys:
        edges.append(dict(zip(('from_type', 'from_id', 'relation', 'to_type', 'to_id'), key),
                          round=2, evidence_url=observation['url'], observed_at=observation['checkedAt']))
        edge_keys.add(key)


keyword_id = 'kw-B0HN7BD9QN'
if not any(k['keyword_id'] == keyword_id for k in keywords):
    keywords.append({'keyword_id': keyword_id, 'keyword': search['query'], 'keyword_type': 'title_phrase',
                     'source_asin': search['sourceAsin'], 'source_seller_id': search['sourceSellerId'],
                     'round': 2, 'status': 'searched', 'evidence_url': search['url']})
edge('product', search['sourceAsin'], 'title_generated_keyword', 'keyword', keyword_id, search)
for observation, cards, seller in ((search, search['cards'], None), (store, store['products'], 'A28XD8KEJK6AAY')):
    for card in cards:
        if card['asin'] not in known:
            products.append({**card, 'source_store_id': seller, 'source_keyword': search['query'] if not seller else '',
                             'first_seen_at': observation['checkedAt'], 'status': 'observation_only',
                             'evidence_url': observation['url']})
            known.add(card['asin'])
        edge('seller' if seller else 'keyword', seller or keyword_id,
             'seller_has_product' if seller else 'searched_to_product', 'product', card['asin'], observation)
detail, seller = read('detail-B0HLDGYBJF-20261105.json'), read('seller-A28XD8KEJK6AAY-20261105.json')
assert '\nCN\n' in seller['text'] and 'Shipper / Seller' in detail['shipsSold']
edge('product', 'B0HLDGYBJF', 'sold_by', 'seller', 'A28XD8KEJK6AAY', detail)
for name, asin, phrase, kind in [
    ('search-cape-20261105.json', 'B0HQ6J7QST', 'Women Christmas Velvet Cape Costume Santa Hooded Poncho', 'title_phrase'),
    ('search-cape-expanded-20261105.json', 'B0HQ6J7QST', 'Christmas Cape Pom Pom Ruffle Collar Women', 'expanded'),
    ('search-elf-20261105.json', 'B0HQ6V2ZW8', 'Unisex Christmas Elf Costume Velvet Holiday Party Role Play Outfits', 'title_phrase'),
]:
    observation = read(name)
    kid = 'kw-' + asin + ('-structure' if kind == 'expanded' else '')
    if not any(k['keyword_id'] == kid for k in keywords):
        keywords.append({'keyword_id': kid, 'keyword': phrase, 'keyword_type': kind,
                         'source_asin': asin, 'source_seller_id': 'A28XD8KEJK6AAY',
                         'round': 2, 'status': 'searched', 'evidence_url': observation['url']})
    edge('product', asin, 'title_generated_keyword' if kind == 'title_phrase' else 'structure_expanded_keyword', 'keyword', kid, observation)
    for card in observation['cards']:
        if card['asin'] not in known:
            products.append({**card, 'source_keyword': phrase, 'first_seen_at': observation['checkedAt'],
                             'status': 'observation_only', 'evidence_url': observation['url']})
            known.add(card['asin'])
        edge('keyword', kid, 'searched_to_product', 'product', card['asin'], observation)
for name, value in [('products.json', products), ('keywords.json', keywords), ('edges.json', edges)]:
    save(name, value)
path = ROOT / 'outputs/同行店铺记忆库.csv'
with path.open(encoding='utf-8-sig', newline='') as stream:
    reader = csv.DictReader(stream)
    fields, rows = reader.fieldnames, list(reader)
if not any(r['seller_id'] == 'A28XD8KEJK6AAY' for r in rows):
    backup = OUT / 'store-pool-before-resume-20261105.csv'
    if not backup.exists():
        backup.write_bytes(path.read_bytes())
    row = dict.fromkeys(fields, '')
    row.update(marketplace='US', seller_id='A28XD8KEJK6AAY', seller_name='QINGheFF', seller_country='CN',
               seller_country_evidence=seller['url'] + '; seller-A28XD8KEJK6AAY-20261105.json; Business Address CN',
               seller_country_confidence='explicit_front_page', store_url=seller['storeLinks'][0]['href'],
               newest_url=store['url'], discovery_depth='2', parent_seller_id='A1CL1EHU54VFT9',
               parent_asin='B0HN7BD9QN', fulfillment_type='FBM',
               fulfillment_evidence=detail['url'] + '; Shipper / Seller QINGheFF',
               first_seen_at=seller['checkedAt'], visited_at='2026-11-05', status='visited',
               notes='标题首句→Generic连帽绒面上衣→Seller→Newest Arrivals；16张商品卡已观察，未计为入围；入口上衣日期2026-09-29超30天，仅作发现链，不把排名作其他款同款证明。')
    rows.append(row)
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
batch = read('batch.json')
batch.update(unique_asin_observations=len(known), keywords_searched=len([k for k in keywords if k['status'] == 'searched']),
             last_resumed_at=datetime.now().isoformat(), activeTaskSpaceId=5)
save('batch.json', batch)
print(json.dumps({'observedAsins': len(known), 'searchedKeywords': batch['keywords_searched'],
                  'newStore': 'QINGheFF', 'qualifiedUnchanged': batch['qualified_count']}, ensure_ascii=False))
