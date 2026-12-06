import visual_studio as v,json
from pathlib import Path
r=v.get_run('4feca25484a04de6a86b724de003321b');p=v.get_project(r['projectId']);original=v.model_json

def capture(*a):
 value=original(*a);Path('data/ivyea-rebuild-live/worn-review-raw.json').write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8');print({k:(type(x).__name__,len(x) if hasattr(x,'__len__') else x) for k,x in value.items()},flush=True);return value
v.model_json=capture
try:
 q=v.review(p,r['slot'],r['image']);r['qc'].append(q);r['status']='awaiting_manual' if q['pass'] else 'needs_revision';r.pop('error',None);v.save_run(r);print(r['status'],q['issues'])
except Exception as e:print(str(e))
