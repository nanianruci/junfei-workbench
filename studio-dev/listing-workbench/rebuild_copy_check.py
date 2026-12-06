import json
from pathlib import Path
import live_e2e as live,provider
r=provider.generate_listing(live.product(),'UK');c=r['copy'];Path('data/ivyea-rebuild-live/copy.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf-8');live.modify(lambda s,p:s['copy'].__setitem__(p['id']+'-UK',c));print(json.dumps({k:c[k] for k in ('title','highlights','bullets','description')},ensure_ascii=False))
