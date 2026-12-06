import json
from pathlib import Path
import visual_studio as v
import ivyea_render_core as core
p=json.loads(Path('data/ivyea-rebuild-live/project.json').read_text(encoding='utf-8'))
for i in p['uiPlan']['images']:
 if i.get('shot_type') not in core._LAYOUT_DEFAULT_BY_TYPE:i['shot_type']={'white_main':'white_main','poster_hero':'hero_feature','detail_macro':'detail','human_context':'lifestyle','scenario_mosaic':'lifestyle','spec_grid':'specs','trust_close':'trust','in_box_flatlay':'in_box','split_compare':'comparison','result_showcase':'hero_feature'}[i['layout']]
p['confirmed']=True;v.save_project(p)
runs=[]
for index in (0,1,2):
 r=v.generate({'id':p['id'],'slot':index,'model':'gemini-3-pro-image-preview-official','size':'1:1','resolution':'2K','autoRepair':False});runs.append(r);print(index,r['id'],r['status'],flush=True)
Path('data/ivyea-rebuild-live/runs.json').write_text(json.dumps(runs,ensure_ascii=False,indent=2),encoding='utf-8')
