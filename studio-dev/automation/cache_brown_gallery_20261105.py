"""Preserve completed provider outputs; never submit or retry a generation."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,sys,shutil,argparse
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'listing-workbench'))
import app_paths,openai_image_provider
app_paths.DATA=ROOT/'listing-workbench/data'
parser=argparse.ArgumentParser();parser.add_argument('--revisions',action='store_true');args=parser.parse_args()
record_path=ROOT/'outputs'/('brown-gallery-revisions-20261105.json' if args.revisions else 'brown-gallery-submissions-20261105.json')
record=json.loads(record_path.read_text(encoding='utf-8'))
out=ROOT/'outputs/brown-gallery-20261105';out.mkdir(exist_ok=True)
def cache(pair):
 index,item=pair
 if item.get('cachedAsset') or item.get('latest',{}).get('status')!='completed':return None
 url=item['latest']['images'][0]
 asset=openai_image_provider.remote_image(url)
 target=out/(str(index+2).zfill(2)+'-'+item['slot']+'.png')
 if target.exists():raise RuntimeError('Existing artifact must be reconciled: '+str(target))
 shutil.copyfile(app_paths.DATA/'uploads'/asset['url'].split('/')[-1],target)
 return index,asset,str(target)
with ThreadPoolExecutor(max_workers=3) as pool:
 for result in pool.map(cache,enumerate(record['requests'])):
  if result:
   index,asset,target=result;record['requests'][index].update(cachedAsset=asset,output=target)
   record_path.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
   print(json.dumps({'slot':record['requests'][index]['slot'],'asset':asset,'output':target},ensure_ascii=False))
