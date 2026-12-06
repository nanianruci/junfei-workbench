import json
from pathlib import Path
import visual_studio as v
p=json.loads(Path('data/ivyea-rebuild-live/project.json').read_text(encoding='utf-8'))
for index in (0,1):
 r=v.generate({'id':p['id'],'slot':index,'model':'gpt-image-2','size':'1:1','resolution':'2K','autoRepair':False});print(index,r['id'],r['status'],flush=True)
