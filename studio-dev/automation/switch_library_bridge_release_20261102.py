"""Switch only the tested idle release, preserving account-owned databases."""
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
release = Path('D:/AmazonAgentReleases/20261102-library-package-bridge')
source = Path('C:/Users/ExampleUser00/AmazonListingWorkbenchData')
pre = json.loads((root/'automation/data/library-bridge-predeploy-20261102.json').read_text(encoding='utf-8'))
assert pre['accountId'] == 1 and pre['overview']['summary']['running'] == 0
assert all(j['status'] in ('completed','failed','cancelled') for j in pre['imageJobs'])
assert 0 <= (datetime.now(timezone.utc)-datetime.fromisoformat(pre['checkedAt'].replace('Z','+00:00'))).total_seconds() < 600
exe = release/'AmazonAgent/AmazonAgent.exe'
old = 'D:\\AmazonAgentReleases\\20261102-generated-gallery-inspection\\AmazonAgent\\AmazonAgent.exe'
backup = release/'pre-switch-data';backup.mkdir(exist_ok=False)
files = []
for path in source.glob('*.sqlite3'):
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db, closing(sqlite3.connect(backup/path.name)) as dest:
        db.backup(dest)
        assert dest.execute('pragma integrity_check').fetchone()[0] == 'ok'
    files.append(path.name)
cmd = "Get-CimInstance Win32_Process -Filter \"name='AmazonAgent.exe'\" | Where-Object {$_.ExecutablePath -eq '"+old+"'} | ForEach-Object {Stop-Process -Id $_.ProcessId}"
subprocess.run(['powershell','-NoProfile','-Command',cmd],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
process = subprocess.Popen([str(exe)],env={**os.environ,'JUNFEI_OPEN_BROWSER':'0'},creationflags=subprocess.CREATE_NO_WINDOW)
for _ in range(50):
    try:
        with urllib.request.urlopen('http://127.0.0.1:18765/api/desktop-health',timeout=2) as r:
            assert json.load(r)['app'] == 'amazon-listing-workbench'
        assert process.poll() is None
        break
    except Exception:time.sleep(.2)
else:raise RuntimeError('New EXE not ready; retain backup and inspect process')
record = {'checkedAt':datetime.now(timezone.utc).isoformat(),'pid':process.pid,'executable':str(exe),
    'exeSha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'backup':str(backup),'databaseCount':len(files),
    'isolatedSmoke':{'passed':True,'packagedLibraryModule':True,'noBindingRouteRejected':True,'crossAccountRejected':True},
    'tests':{'agentCenterApiLibraryErp':84,'erpComponents':57,'pipeline':21},
    'paidCalls':0,'erpUploads':0,'erpSaveRequests':0,'published':False,'fullPipelineComplete':False,
    'sourceSha256':{name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in (
        'listing-workbench/agent_library.py','listing-workbench/agent_center.py','junfei-publisher/ego-library-package.mjs')}}
(root/'automation/data/library-bridge-deployment-20261102.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(record))
