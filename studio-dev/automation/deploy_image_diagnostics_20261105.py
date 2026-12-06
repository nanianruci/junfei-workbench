"""Back up and verify production SQLite records around the server-only reload."""
import datetime,hashlib,json,sqlite3,sys
from contextlib import closing
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
DATA=ROOT/'listing-workbench/data'
REPORT=ROOT/'outputs/image-diagnostics-deploy-20261105.json'
def hashes(conn):
    result={}
    for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
        rows=sorted(repr(tuple(r)) for r in conn.execute('SELECT * FROM "'+name.replace('"','""')+'"'))
        result[name]={'rows':len(rows),'sha256':hashlib.sha256('\n'.join(rows).encode()).hexdigest()}
    return result
if '--verify' in sys.argv:
    report=json.loads(REPORT.read_text(encoding='utf-8'));changed=[]
    for entry in report['databases']:
        with closing(sqlite3.connect((DATA/entry['name']).as_uri()+'?mode=ro',uri=True)) as conn:
            if hashes(conn)!=entry['tables']:changed.append(entry['name'])
    report.update(changedDatabases=changed,verifiedAt=datetime.datetime.now().isoformat())
    REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'changedDatabases':changed}));assert not changed
else:
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    target=Path('D:/AmazonAgentBackups')/('image-diagnostics-'+stamp);target.mkdir()
    report={'backupDirectory':str(target),'databases':[],'active':[],'uncertain':[]}
    for file in sorted(DATA.glob('*.sqlite3')):
        with closing(sqlite3.connect(file.as_uri()+'?mode=ro',uri=True)) as conn:
            tables=hashes(conn)
            for name in ('jobs','submission_attempts','runs','studio_tasks','tasks'):
                if name not in tables:continue
                if 'body' not in [r[1] for r in conn.execute('PRAGMA table_info('+name+')')]:continue
                for (raw,) in conn.execute('SELECT body FROM '+name):
                    body=json.loads(raw);state=body.get('status',body.get('state',''))
                    item={'id':body.get('id'),'state':state,'database':file.name}
                    if state in ('running','submitting','generating','processing','submitted','reviewing','repairing','queued','pending'):report['active'].append(item)
                    if 'unknown' in state or 'uncertain' in state:report['uncertain'].append(item)
            with closing(sqlite3.connect(target/file.name)) as dest:
                conn.backup(dest);assert dest.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
            report['databases'].append({'name':file.name,'tables':tables})
    REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='databases'},ensure_ascii=False));assert not report['active']
