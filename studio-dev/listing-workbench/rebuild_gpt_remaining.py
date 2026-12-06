import visual_studio as v,json
from pathlib import Path
p=json.loads(Path('data/ivyea-rebuild-live/project.json').read_text(encoding='utf-8'))
for index in range(2,7):
 r=v.generate({'id':p['id'],'slot':index,'model':'gpt-image-2','size':'1:1','resolution':'2K','autoRepair':False});print(index,r['id'],flush=True)
