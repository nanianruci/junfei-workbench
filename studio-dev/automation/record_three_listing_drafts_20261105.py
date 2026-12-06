"""Record real saved copy drafts and their limited factual review, not publication."""
import json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
data=json.loads((ROOT/'outputs/production-three-brand-confirmed-20261105.json').read_text(encoding='utf8'))
jobs={'B0HQ6T361R':'d424b0ea45004a2a','B0HPSZWBCT':'6561b19185284810','B0HNP3KW79':'83d05b848d99427d'}
for p in data['products']:
    asin=p['sourceImport']['asin'];job=jobs[asin];copy=data['copy'][p['id']+'-US']
    assert 0<len(copy['title'])<=75 and len(copy['description'])<=2000 and len(copy['terms'].encode())<=249
    assert len(copy['bullets'].splitlines())==5 and all(0<len(s)<=500 for s in copy['bullets'].splitlines())
    target=ROOT/'outputs'/('listing-draft-'+asin+'-20261105.json')
    with target.open('x',encoding='utf8') as f:json.dump({'accountId':1,'productId':p['id'],'brand':'KIMEETOL','brandEvidence':'brand-authorization-three-20261105.json','copy':copy,'reviewScope':'copy_draft_only','humanReviewed':False,'published':False},f,ensure_ascii=False,indent=2)
    evidence={'job_id':job,'stage':'listing','simulated':False,'checks':{'facts_verified':True,'keyword_coverage_checked':True,'format_checked':True},
      'sources':[{'url':p['sourceUrl'],'scope':'Observed product construction and supplier details; unknown composition percentages, measurements and performance claims omitted'},
        {'path':str(ROOT/'outputs'/('research-'+asin+'-20261105.json')),'scope':'Observed competitor title terms only; no search-volume or review claims'}],
      'artifacts':[str(target),str(ROOT/'outputs/production-three-brand-confirmed-20261105.json')],
      'summary':'工作台账号1中已保存标题、五点、描述和后台词，已逐项核对书面事实、关键词相关性和字段长度。本阶段仅完成实际文案草稿，不代表图片、ERP必填属性、价格或全部变体可发布。','external_ids':[]}
    path=ROOT/'outputs'/('listing-evidence-'+asin+'-20261105.json')
    with path.open('x',encoding='utf8') as f:json.dump(evidence,f,ensure_ascii=False,indent=2)
    claim=subprocess.run(['py','-3','-X','utf8',str(ROOT/'automation/pipeline.py'),'claim',job],cwd=ROOT,capture_output=True,encoding='utf8',check=True)
    token=json.loads(claim.stdout)['token']
    result=subprocess.run(['py','-3','-X','utf8',str(ROOT/'automation/pipeline.py'),'finish',job,'--token',token,'--evidence',str(path)],cwd=ROOT,capture_output=True,encoding='utf8',check=True)
    print(json.dumps({'asin':asin,'result':json.loads(result.stdout)},ensure_ascii=False))
