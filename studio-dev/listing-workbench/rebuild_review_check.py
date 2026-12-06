import visual_studio as v,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
p=json.loads(Path('data/ivyea-rebuild-live/project.json').read_text(encoding='utf-8'))
runs=[r for r in v.list_projects(p['productId'])['runs'] if r['projectId']==p['id'] and r['config']['model']=='gpt-image-2' and r['status'] in ('needs_revision','review_error') and r['slot']!=5]
def work(r):
 try:
  q=v.review(v.get_project(p['id']),r['slot'],r['image']);r['qc'].append(q);r['status']='awaiting_manual' if q['pass'] else 'needs_revision';r.pop('error',None);v.save_run(r);print(r['slot'],r['status'],q['issues'],flush=True)
 except Exception as e:print(r['slot'],str(e),flush=True)
with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(work,runs))
