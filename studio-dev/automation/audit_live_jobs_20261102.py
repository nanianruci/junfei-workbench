"""Read-only deployment audit. Do not print account credentials or job payloads."""
import json
import sqlite3
from pathlib import Path

root = Path('C:/Users/ExampleUser00/AmazonListingWorkbenchData')
for p in root.glob('*.sqlite3'):
    with sqlite3.connect(p.as_uri() + '?mode=ro', uri=True) as c:
        for (table,) in c.execute("select name from sqlite_master where type='table'").fetchall():
            if not table.replace('_', '').isalnum():
                continue
            columns = [v[1] for v in c.execute(f'pragma table_info({table})')]
            if p.name in ('image_jobs.sqlite3','visual_studio.sqlite3','colour_sets.sqlite3'):
                print(json.dumps({'db':p.name,'table':table,'columns':columns}))
                if 'body' in columns:
                    counts={}
                    for (body,) in c.execute(f'select body from {table}'):
                        item=json.loads(body)
                        status=str(item.get('status',item.get('state','unset')))
                        counts[status]=counts.get(status,0)+1
                    print(json.dumps({'table':table,'bodyStatuses':counts}))
                if 'state' in columns:
                    print(json.dumps({'table':table,'states':c.execute(f'select state,count(*) from {table} group by state').fetchall()}))
            if 'status' in columns:
                counts = c.execute(f'select status,count(*) from {table} group by status').fetchall()
                print(json.dumps({'db':p.name,'table':table,'statuses':counts},ensure_ascii=False))
            if table == 'tasks' and p.name == 'agent-center.sqlite3':
                counts = {}
                for body, in c.execute('select body from tasks'):
                    status = json.loads(body).get('status')
                    counts[str(status)] = counts.get(str(status), 0) + 1
                print(json.dumps({'db':p.name,'table':table,'statuses':counts}))
