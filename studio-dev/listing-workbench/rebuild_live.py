import json,time
from pathlib import Path
import live_e2e as live,provider,visual_studio as visual
out=Path(__file__).parent/'data'/'ivyea-rebuild-live';out.mkdir(exist_ok=True)
def dump(name,value):(out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
p=live.product()
print('COPY_START',flush=True)
c=provider.generate_listing(p,'UK')['copy'];dump('copy.json',c)
def save(s,p):
 old=s['copy'].get(p['id']+'-UK');p.setdefault('copyVersions',[]).append({'at':time.time(),'reason':'Ivyea source rebuild backup','copy':old})
 s['copy'][p['id']+'-UK']=c;p['status']='待审核';s.setdefault('reviews',{})[p['id']]={'copy':False,'images':False,'note':'原版源码新流程实测草稿，待审核'}
live.modify(save);print('COPY_SAVED',flush=True)
refs=[(Path(__file__).parent/'data/live-check/source-url.txt').read_text(encoding='utf-8').strip()]
print('PLAN_START',flush=True)
pr=visual.plan({'references':refs,'count':7,'deliverable':'gallery','language':'en','brief':'Create a commercially persuasive British apparel gallery. Preserve the real jacket. No invented packaging, measurements or thermal claims. Use authentic product photography, varied compositions, restrained fashion editorial typography. Never reproduce floating source flame graphics.'},p,c)
dump('project.json',pr);print('PLAN_SAVED '+pr['id'],flush=True)
