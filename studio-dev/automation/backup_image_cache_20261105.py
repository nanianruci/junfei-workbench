"""Online SQLite backup before reloading the source-based workbench service."""
from pathlib import Path
import datetime, json, sqlite3, zipfile, argparse
ROOT=Path(__file__).resolve().parent.parent
DATA=ROOT/'listing-workbench/data'
parser=argparse.ArgumentParser()
parser.add_argument('--label',default='image-result-cache')
args=parser.parse_args()
if not args.label.replace('-','').isalnum():raise SystemExit('Invalid backup label')
stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
target=Path('D:/AmazonAgentBackups')/(args.label+'-'+stamp)
target.mkdir(parents=True,exist_ok=False)
active={'running','submitting','generating','reviewing','repairing','queued','processing','submitted','pending'}
report={'createdAt':stamp,'backupDirectory':str(target),'active':[],'uncertain':[],'databases':[]}
for path in DATA.glob('*.sqlite3'):
    with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as source:
        tables=[x[0] for x in source.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        for table in tables:
            name='"'+table.replace('"','""')+'"'
            if 'body' not in [r[1] for r in source.execute('PRAGMA table_info('+name+')')]:continue
            for row in source.execute('SELECT body FROM '+name):
                try:body=json.loads(row[0])
                except (ValueError,TypeError):continue
                if not isinstance(body,dict):continue
                status=body.get('status',body.get('state',''))
                item={'database':path.name,'table':table,'id':body.get('id'),'status':status}
                if status in active:report['active'].append(item)
                if isinstance(status,str) and ('uncertain' in status or 'unknown' in status):report['uncertain'].append(item)
        with sqlite3.connect(target/path.name) as dest:
            source.backup(dest)
            assert dest.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        report['databases'].append(path.name)
with zipfile.ZipFile(target/'deployed-source.zip','w',zipfile.ZIP_DEFLATED) as archive:
    for path in (ROOT/'listing-workbench').glob('*.py'):archive.write(path,path.name)
    for path in (ROOT/'listing-workbench').glob('*.js'):archive.write(path,path.name)
(ROOT/'outputs'/f'{args.label}-predeploy-{stamp}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(report,ensure_ascii=False))
if report['active']:raise SystemExit('Active work found; do not restart')
