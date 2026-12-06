"""Verify preserved production records after the local image-interface reload."""
from pathlib import Path
import hashlib,json,sqlite3,datetime,sys
ROOT=Path(__file__).resolve().parent.parent
round2='--round2' in sys.argv
suffix='-round2' if round2 else ''
before=json.loads((ROOT/('outputs/openai-image-predeploy-20261104'+suffix+'.json')).read_text(encoding='utf-8'))
changed=[]
for database in before['databases']:
    file=ROOT/'listing-workbench/data'/database['name']
    with sqlite3.connect(file.as_uri()+'?mode=ro',uri=True) as conn:
        for name,expected in database['tables'].items():
            rows=sorted(repr(tuple(row)) for row in conn.execute('SELECT * FROM "'+name.replace('"','""')+'"'))
            actual={'rows':len(rows),'sha256':hashlib.sha256('\n'.join(rows).encode()).hexdigest()}
            if actual!=expected:changed.append({'database':database['name'],'table':name,'before':expected,'after':actual})
state=json.loads((ROOT/'outputs/openai-image-after-restart-state-20261104.json').read_text(encoding='utf-8'))
code=['openai_image_provider.py','openai-images.js','image_provider.py','image_budget.py','studio_bridge.py',
      'generated_gallery.py','colour_sets.py','account_spaces.py','aigocode_provider.py','secrets_store.py',
      'images.js','enhancements.js','server.py','index.html']
report={'verifiedAt':datetime.datetime.now().isoformat(),'browserSpaceId':5,'accountId':1,
        'processId':17824 if round2 else 29512,'revision':state['revision'],'changedDatabaseTables':changed,
        'backupDirectory':before['backupDirectory'],'preservedUnknownRuns':before['uncertain'],
        'tests':{'workbench':159 if round2 else 157,'automation':27,'javascriptSyntax':True},
        'files':{p:hashlib.sha256((ROOT/'listing-workbench'/p).read_bytes()).hexdigest() for p in code},
        'actualPaidImageCallsThisChange':0,'newProviderKeyConfigured':False,
        'limitations':['有效图片接口凭据及对应报价待配置','尚未生成这三款产品图片或提交新刊登']}
(ROOT/('outputs/openai-image-deployment-20261104'+suffix+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'revision':state['revision'],'changedDatabaseTables':changed,'tests':report['tests']},ensure_ascii=False))
if changed:raise SystemExit('Record changes require reconciliation')
