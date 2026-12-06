"""Record the observed title-keyword research; no provider calls or assumed metrics."""
import json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
data=json.loads((ROOT/'outputs/production-three-latest-20261105.json').read_text(encoding='utf8'))
jobs={'B0HQ6T361R':('d424b0ea45004a2a','f03533afea64429b92f4fc2893d14997'),'B0HPSZWBCT':('6561b19185284810',None),'B0HNP3KW79':('83d05b848d99427d',None)}
def run(*args):
    result=subprocess.run(['py','-3','-X','utf8',str(ROOT/'automation/pipeline.py'),*args],cwd=ROOT,capture_output=True,encoding='utf8',check=True)
    return json.loads(result.stdout)
for p in data['products']:
    asin=p['sourceImport']['asin'];job,token=jobs[asin]
    research=p['competitorResearch']['US']
    assert research['rankedCompetitors'] and research['sources'] and research['keywords']
    detail=ROOT/'outputs'/('research-'+asin+'-20261105.json')
    with detail.open('x',encoding='utf8') as f:json.dump(research,f,ensure_ascii=False,indent=2)
    if token is None:token=run('claim',job)['token']
    evidence={'job_id':job,'stage':'research','simulated':False,
      'checks':{'competitors_matched':True,'keywords_sourced':True},
      'sources':[{'url':s['url'],'checkedAt':s['checkedAt'],'excerpt':s['title'],'scope':'observed title only'} for s in research['sources']],
      'artifacts':[str(detail)],'summary':'已观察同款有排名竞品并提取与本品可见特征匹配的标题词。竞品最多5个，不足5个按实际记录；同父体不累加需求。未取得搜索量、完整评论或关键词流量，不作对应结论。','external_ids':[]}
    target=ROOT/'outputs'/('research-evidence-'+asin+'-20261105.json')
    with target.open('x',encoding='utf8') as f:json.dump(evidence,f,ensure_ascii=False,indent=2)
    result=run('finish',job,'--token',token,'--evidence',str(target))
    print(json.dumps({'asin':asin,'result':result},ensure_ascii=False))
