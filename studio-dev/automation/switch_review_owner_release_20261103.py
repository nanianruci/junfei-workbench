"""Install the tested release after a fresh idle-state check and SQLite backup."""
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
release = Path('D:/AmazonAgentReleases/20261103-agent-draft-review-owner')
pre = json.loads((root/'automation/data/agent-draft-review-owner-predeploy-20261103.json').read_text(encoding='utf-8'))
assert 0 <= (datetime.now(timezone.utc)-datetime.fromisoformat(pre['checkedAt'].replace('Z','+00:00'))).total_seconds() < 600
assert not any(t['status'] in ('running','queued','needs_review') for t in pre['tasks'])
assert all(j['status'] in ('completed','failed','cancelled') for j in pre['imageJobs'])
old = r'D:\AmazonAgentReleases\20261103-agent-draft-review\AmazonAgent\AmazonAgent.exe'
exe = release/'AmazonAgent/AmazonAgent.exe'
assert exe.is_file()
backup = release/'pre-switch-data'
backup.mkdir(exist_ok=False)
files = []
for path in Path('C:/Users/ExampleUser00/AmazonListingWorkbenchData').glob('*.sqlite3'):
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db, closing(sqlite3.connect(backup/path.name)) as dest:
        db.backup(dest)
        assert dest.execute('pragma integrity_check').fetchone()[0] == 'ok'
    files.append(path.name)
command = "Get-CimInstance Win32_Process -Filter \"name='AmazonAgent.exe'\" | Where-Object {$_.ExecutablePath -eq '"+old+"'} | ForEach-Object {Stop-Process -Id $_.ProcessId}"
subprocess.run(['powershell','-NoProfile','-Command',command],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
process = subprocess.Popen([str(exe)],env={**os.environ,'JUNFEI_OPEN_BROWSER':'0'},creationflags=subprocess.CREATE_NO_WINDOW)
for _ in range(50):
    try:
        with urllib.request.urlopen('http://127.0.0.1:18765/api/desktop-health',timeout=2) as response:
            assert json.load(response)['app'] == 'amazon-listing-workbench'
        assert process.poll() is None
        break
    except Exception:
        time.sleep(.2)
else:
    raise RuntimeError('New EXE did not become ready; preserve backup and inspect process')
record = {'checkedAt':datetime.now(timezone.utc).isoformat(),'pid':process.pid,
          'executable':str(exe),'exeSha256':hashlib.sha256(exe.read_bytes()).hexdigest(),
          'backup':str(backup),'databaseCount':len(files),
          'tests':{'reviewGalleryAgentCenterApiLibrary':94,'pipeline':21,'javascriptSyntax':'passed','isolatedExeSmoke':'passed'},
          'paidCalls':0,'erpWrites':0,'fullPipelineComplete':False}
(root/'automation/data/agent-draft-review-owner-deployment-20261103.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(record))
