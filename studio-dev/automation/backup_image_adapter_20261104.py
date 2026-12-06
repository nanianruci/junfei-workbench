"""Read-only job audit and online SQLite backup before the local service reload."""
from pathlib import Path
import datetime,hashlib,json,sqlite3,zipfile,sys

ROOT=Path(__file__).resolve().parent.parent
DATA=ROOT/'listing-workbench/data'
stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
target=Path('D:/AmazonAgentBackups')/('openai-images-'+stamp)
target.mkdir(parents=True,exist_ok=False)
archive=ROOT/'outputs/workbench-image-source-before-restart.zip'
with zipfile.ZipFile(archive) as z:
    assert z.read('server.py')==(ROOT/'listing-workbench/server.py').read_bytes(),'Serving source differs'
active={'running','submitting','generating','reviewing','repairing','queued','processing','submitted','pending'}
report={'createdAt':stamp,'backupDirectory':str(target),'active':[],'uncertain':[],'databases':[]}
tables={'agent-center.sqlite3':['tasks'],'visual_studio.sqlite3':['runs','studio_tasks'],
        'colour_sets.sqlite3':['sets'],'image_jobs.sqlite3':['jobs','submission_attempts']}
for file in sorted(DATA.glob('*.sqlite3')):
    with sqlite3.connect(file.as_uri()+'?mode=ro',uri=True) as conn:
        for table in tables.get(file.name,[]):
            names=[row[1] for row in conn.execute('PRAGMA table_info('+table+')')]
            if 'body' not in names:continue
            for row in conn.execute('SELECT body FROM '+table):
                body=json.loads(row[0]);status=body.get('status',body.get('state',''))
                item={'database':file.name,'table':table,'id':body.get('id'),'status':status}
                if status in active:report['active'].append(item)
                if 'unknown' in status or 'uncertain' in status:report['uncertain'].append(item)
        with sqlite3.connect(target/file.name) as dest:
            conn.backup(dest)
            assert dest.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        # Hash logical rows to verify records survive the reload; no values in evidence.
        hashes={}
        for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
            rows=sorted(repr(tuple(row)) for row in conn.execute('SELECT * FROM "'+name.replace('"','""')+'"'))
            hashes[name]={'rows':len(rows),'sha256':hashlib.sha256('\n'.join(rows).encode()).hexdigest()}
        report['databases'].append({'name':file.name,'tables':hashes})
name='openai-image-predeploy-20261104'+('-round2' if '--round2' in sys.argv else '')+'.json'
(ROOT/'outputs'/name).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'backupDirectory':str(target),'databaseCount':len(report['databases']),
                  'active':report['active'],'uncertain':report['uncertain']},ensure_ascii=False))
if report['active']:raise SystemExit('Active work found; do not restart')
