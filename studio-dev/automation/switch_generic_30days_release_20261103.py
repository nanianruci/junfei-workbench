"""Switch the tested global patent policy EXE, preserving production data and ERP history."""
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import time
import urllib.request

root = Path(__file__).resolve().parents[1]
data = Path('C:/Users/ExampleUser00/AmazonListingWorkbenchData')
release = Path('D:/AmazonAgentReleases/20261103-generic-30days')
exe = release/'AmazonAgent/AmazonAgent.exe'
old = Path('D:/AmazonAgentReleases/20261103-patent-policy/AmazonAgent/AmazonAgent.exe')
ledger = root/'automation/data/ego-library-draft-executions/1-WYJ20261102142256.json'
ledger_sha = hashlib.sha256(ledger.read_bytes()).hexdigest()

def snapshot():
    result = {}
    for path in data.rglob('*.sqlite3'):
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro', uri=True)) as db:
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for table in ('tasks', 'jobs', 'runs', 'studio_tasks', 'workspace', 'image_costs', 'submission_attempts'):
                if table not in tables:
                    continue
                columns = [r[1] for r in db.execute(f'PRAGMA table_info({table})')]
                rows = db.execute(f'SELECT * FROM {table}').fetchall()
                if 'body' in columns and table in ('tasks', 'jobs', 'runs', 'studio_tasks'):
                    for row in rows:
                        body = json.loads(row[columns.index('body')])
                        terminal = ('blocked', 'inspection_done', 'completed', 'failed', 'cancelled', 'paused', 'awaiting_manual', 'needs_revision')
                        if body.get('status') not in terminal:
                            raise RuntimeError(f'Nonterminal {table}: stop release switch')
                encoded = json.dumps(sorted(rows,key=repr),ensure_ascii=False,default=lambda v:v.hex()).encode()
                result[str(path.relative_to(data))+'::'+table] = {'count':len(rows),'sha256':hashlib.sha256(encoded).hexdigest()}
    return result

protected_receipts = [root/'automation/data'/name for name in (
    'woven-erp-library-operation-20261103.json', 'woven-add-amazon-operation-20261103.json',
    'woven-store-draft-save-operation-20261103.json', 'woven-publish-operation-20261103.json')]
receipt_hashes = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in protected_receipts}
before = snapshot()
assert exe.is_file()
backup = release/'pre-switch-data'
backup.mkdir(exist_ok=False)
count = 0
for path in data.rglob('*.sqlite3'):
    target = backup/path.relative_to(data)
    target.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db, closing(sqlite3.connect(target)) as dest:
        db.backup(dest)
        assert dest.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
    count += 1
assert snapshot() == before, 'Data changed during backup; do not switch'
command = "Get-CimInstance Win32_Process -Filter \"name='AmazonAgent.exe'\" | Where-Object {$_.ExecutablePath -eq '"+str(old).replace('/','\\')+"'} | ForEach-Object {Stop-Process -Id $_.ProcessId}"
subprocess.run(['powershell','-NoProfile','-Command',command],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
process = subprocess.Popen([str(exe)],env={**os.environ,'JUNFEI_OPEN_BROWSER':'0'},creationflags=subprocess.CREATE_NO_WINDOW)
for _ in range(50):
    try:
        with urllib.request.urlopen('http://127.0.0.1:18765/api/desktop-health',timeout=2) as response:
            assert json.load(response)['app']=='amazon-listing-workbench'
        assert process.poll() is None
        break
    except Exception:
        time.sleep(.2)
else:
    raise RuntimeError('New EXE not ready; preserve backup for recovery')
after = snapshot()
assert after == before, 'Protected production state changed: reconcile before continuing'
assert hashlib.sha256(ledger.read_bytes()).hexdigest() == ledger_sha
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == digest for p, digest in receipt_hashes.items())
record = {'protectedPublicationReceiptHashes': receipt_hashes,'checkedAt':datetime.now(timezone.utc).isoformat(),'pid':process.pid,'executable':str(exe),
    'exeSha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'backup':str(backup),'databaseCount':count,
    'protectedData':after,'erpLedgerSha256':ledger_sha,'productionDataUnchanged':True,
    'tests':{'selectionAgentCenterApi':92,'pipeline':24,'bundledGenericThirtyDayDecision':'passed','isolatedExeSevenImagePricingAccountIsolation':'passed'},
    'paidCalls':0,'erpWrites':0,'fullPipelineComplete':False}
(root/'automation/data/generic-30days-deployment-20261103.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in record.items() if k!='protectedData'},ensure_ascii=False))
