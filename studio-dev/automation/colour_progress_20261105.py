"""Read-only progress for the three explicit account-1 workbench colour sets."""
import json,sqlite3,argparse,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
parser=argparse.ArgumentParser();parser.add_argument('--wait',type=int,default=0);parser.add_argument('--compact',action='store_true');parser.add_argument('--brief',action='store_true');args=parser.parse_args()
if not 0<=args.wait<=50:raise SystemExit('Wait must be 0..50 seconds')
expected={'007cee33e8044a97918b11bc389efadb','3212b3b0c1b74eca90384086e81f64c6','089b8f687dfb409c80112d40b3b425ba'}
def read():
    with sqlite3.connect((ROOT/'listing-workbench/data/colour_sets.sqlite3').as_uri()+'?mode=ro',uri=True) as c:
        rows=[json.loads(r[0]) for r in c.execute('SELECT body FROM sets WHERE product_id=?',('IMP-US-B0HQ6T361R',))]
    return [dict(id=s['id'],color=s['color'],status=s['status'],error=s.get('error'),items=[{k:i[k] for k in ('slot','status','jobId','qc','error','image') if k in i} for i in s['items']]) for s in rows if s['id'] in expected]
before=read();deadline=time.monotonic()+args.wait
while time.monotonic()<deadline:
    time.sleep(min(5,max(0,deadline-time.monotonic())))
    after=read()
    if after!=before:break
rows=read()
if args.compact:
    rows=[dict(color=s['color'],status=s['status'],ready=sum(i['status']=='awaiting_manual' for i in s['items']),generated=sum('image' in i for i in s['items']),total=len(s['items']),error=s.get('error'),attention=[i for i in s['items'] if i['status'] in ('needs_revision','failed','submit_unknown')]) for s in rows]
if args.brief:
    rows=[dict(color=s['color'],status=s['status'],ready=sum(i['status']=='awaiting_manual' for i in s['items']),generated=sum('image' in i for i in s['items']),attention=[i['slot']+1 for i in s['items'] if i['status'] in ('needs_revision','failed','submit_unknown')]) for s in read()]
print(json.dumps(rows,ensure_ascii=False))
