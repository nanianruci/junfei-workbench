"""Record the cyclic discovery graph and claim only dated Generic candidates."""
import csv,json,re
from datetime import date
from pathlib import Path
from pipeline import Pipeline
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'outputs/cyclic30-A1CL1EHU54VFT9-20261104'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def save(name,obj):(OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
config=read(ROOT/'automation/config.json')
excluded={r['asin'] for r in csv.DictReader((ROOT/'outputs/fbm-selected-products.csv').open(encoding='utf-8-sig')) if r['marketplace']=='US'}
library_path=ROOT/'outputs/fission30-20261104/existing-account1-products.json'
if library_path.exists():
    def library_asins(value):
        if isinstance(value,dict):
            for key,entry in value.items():
                if key.lower()=='asin' and isinstance(entry,str):yield entry
                else:yield from library_asins(entry)
        elif isinstance(value,list):
            for entry in value:yield from library_asins(entry)
    excluded.update(library_asins(read(library_path)))
products={};keywords=[];edges=[];stores=[]
seed=read(OUT/'seed-store-page1.json')
for r in seed['products']:
    products[r['asin']]={**r,'source_store_id':'A1CL1EHU54VFT9','status':'discovery_seed'}
    edges.append({'from_type':'seller','from_id':'A1CL1EHU54VFT9','relation':'seller_has_product','to_type':'product','to_id':r['asin'],'round':0,'evidence_url':seed['url'],'observed_at':seed['checkedAt']})
store_files={}
for path in sorted(OUT.glob('store-*.json'),key=lambda p:(p.stem.endswith('-visible'),p.name)):
    data=read(path)
    if data.get('sellerId'):store_files[data['url']]=(path,data)
for path,data in store_files.values():
    seller=data['sellerId']
    stores.append({'seller_id':seller,'seller_name':data.get('sellerName'),'store_url':data['url'],'marketplace':'US','products_found':len(data['products']),'first_discovered_from_asin':data.get('parentAsin'),'round':data.get('round',1),'store_status':'scanned','evidence_path':str(path)})
    for row in data['products']:
        item=products.setdefault(row['asin'],{})
        item.update({k:v for k,v in row.items() if v is not None})
        item.update(source_store_id=seller,seller_id=seller,seller_name=data.get('sellerName'),status='unverified_store_observation')
        for relation,from_type,from_id,to_type,to_id in [('seller_has_product','seller',seller,'product',row['asin']),('sold_by','product',row['asin'],'seller',seller)]:
            edges.append({'from_type':from_type,'from_id':from_id,'relation':relation,'to_type':to_type,'to_id':to_id,'round':data.get('round',1),'evidence_url':data['url'],'observed_at':data['checkedAt']})
search_files={}
for path in sorted(OUT.glob('search-*.json'),key=lambda p:(p.stem.endswith('-visible'),p.name)):
    data=read(path)
    if data.get('sourceAsin'):search_files[data['sourceAsin']]=(path,data)
for path,data in search_files.values():
    kwid='kw-'+data['sourceAsin']
    keywords.append({'keyword_id':kwid,'keyword':data['keyword'],'keyword_type':'title_phrase','source_asin':data['sourceAsin'],'source_seller_id':data.get('sourceSellerId','A1CL1EHU54VFT9'),'round':1,'status':'searched','evidence_url':data['url']})
    edges.append({'from_type':'product','from_id':data['sourceAsin'],'relation':'title_generated_keyword','to_type':'keyword','to_id':kwid,'round':1,'evidence_url':seed['url'],'observed_at':data['checkedAt']})
    for row in data['products']:
        item=products.setdefault(row['asin'],{'source_keyword':data['keyword'],'status':'unverified_search_observation'})
        item.update({k:v for k,v in row.items() if v is not None})
        raw=row.get('raw','')
        for key,pattern in [('brand',r'品牌:\s*([^\n]+)'),('date',r'上架时间:\s*(\d{4}-\d{2}-\d{2})')]:
            found=re.search(pattern,raw)
            if found:item[key]=found.group(1).strip()
        item.setdefault('search_evidence',[]).append({'keyword':data['keyword'],'url':data['url'],'path':str(path),'checkedAt':data['checkedAt']})
        edges.append({'from_type':'keyword','from_id':kwid,'relation':'searched_to_product','to_type':'product','to_id':row['asin'],'round':1,'evidence_url':data['url'],'observed_at':data['checkedAt']})
stores.insert(0,{'seller_id':'A1CL1EHU54VFT9','seller_name':'YONGQINGDIAN','store_url':seed['url'],'marketplace':'US','products_found':len(seed['products']),'round':0,'store_status':'scanned'})
save('keywords.json',keywords);save('products.json',list(products.values()));save('edges.json',edges);save('stores.json',stores)
records_path=OUT/'pipeline-candidates.json';records=read(records_path) if records_path.exists() else [];known={r['asin'] for r in records}
p=Pipeline(ROOT/'automation/data/pipeline.sqlite3',config)
for asin,row in products.items():
    if asin in known or asin in excluded or row.get('brand')!='Generic' or not row.get('date'):continue
    age=(date(2026,11,4)-date.fromisoformat(row['date'])).days
    if not 0<=age<=30:continue
    existing=p.db.execute('SELECT id,status FROM jobs WHERE market=? AND source_id=?',('US',asin)).fetchone()
    if existing:record={'asin':asin,'job_id':existing['id'],'status':'existing_'+existing['status']}
    else:
        job=p.add('US',asin,config['defaults']['profile']);claim=p.claim(job)
        record={'asin':asin,'job_id':job,'token':claim['token'],'status':'running'}
    record.update(discovery_evidence=row.get('search_evidence'),date=row['date'],public_brand_pending=True)
    records.append(record)
p.db.close();save('pipeline-candidates.json',records)
previous=read(OUT/'batch.json') if (OUT/'batch.json').exists() else {}
save('batch.json',{'batchId':OUT.name,'target':config['selection']['target_count'],'qualified_count':previous.get('qualified_count',0),'imported_count':previous.get('imported_count',0),'status':'researching','strategy':'cyclic-product-discovery','seed_seller_id':'A1CL1EHU54VFT9','seed_seller_name':'YONGQINGDIAN','marketplace':'US','taskSpaceId':4,'accountId':1,'keywords_searched':len(keywords),'unique_asin_observations':len(products),'dated_generic_candidates':len(records),'note':'Observations and task claims are not qualification or imports.'})
print(json.dumps({'keywords':len(keywords),'observations':len(products),'dated_generic_candidates':len(records)},ensure_ascii=False))
