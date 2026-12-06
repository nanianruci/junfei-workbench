import csv
import json
from pathlib import Path

root=Path(__file__).resolve().parents[1];out=root/'outputs/fission30-20261104';path=root/'outputs/同行店铺记忆库.csv'
with path.open(encoding='utf-8-sig',newline='') as stream:reader=csv.DictReader(stream);fields=reader.fieldnames;rows=list(reader)
known={row['seller_id'] for row in rows}
for seller,name,parent,source,matched,level in [
    ('A2T26ONCODMC8W','Mibxpn','A1W0RBT2IJ870P','B0HKND8RP2','B0HKN5ZRRX','strong'),
    ('AYLZ1YF9O40AB','HQSMRQ','A1RSPGZJ57UOQO','B0HKJ1WKT2','B0GWXSFRV8','exact')]:
    if seller in known:continue
    country=json.loads((out/f'country-{name}.json').read_text(encoding='utf-8'))
    detail=json.loads((out/f'detail-{matched}.json').read_text(encoding='utf-8'))
    rank=json.loads((out/f'matched-rank-{matched}.json').read_text(encoding='utf-8'))
    assert '\nCN\n' in country['raw'] and 'Shipper / Seller' in detail['shipsSold']
    assert type(rank['data']['bsrRank']) is int and rank['data']['bsrRank']>0
    assert rank['data']['asin']==matched and rank['data']['sellerId']==seller
    row={key:'' for key in fields};row.update(marketplace='US',seller_id=seller,seller_name=name,seller_country='CN',
        seller_country_evidence=f"{country['url']}; Detailed Seller Information Business Address CN; {out/f'country-{name}.json'}",
        seller_country_confidence='explicit_front_page',store_url=f'https://www.amazon.com/sp?seller={seller}',
        newest_url=f'https://www.amazon.com/s?me={seller}&s=date-desc-rank',discovery_depth='1',parent_seller_id=parent,
        parent_asin=source,matched_asin=matched,match_evidence=str(out/f'matched-rank-{matched}.json'),match_confidence=level,
        fulfillment_type='FBM',fulfillment_evidence=f"{detail['url']}; {detail['shipsSold']}; {out/f'detail-{matched}.json'}",
        first_seen_at=country['checkedAt'],visited_at='2026-11-04',status='queued',
        notes=f"backup_from_front_search; storefront observed; final candidate checks pending; SellerSprite matched rank {rank['data']['bsrRank']}; pack variants must be checked separately before product qualification")
    rows.append(row)
backup=out/'store-pool-before-new-stores.csv'
if not backup.exists():backup.write_bytes(path.read_bytes())
with path.open('w',encoding='utf-8-sig',newline='') as stream:writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)
print(json.dumps({'addedStores':[r['seller_name'] for r in rows if r['seller_id'] not in known],'totalStores':len(rows)},ensure_ascii=False))
