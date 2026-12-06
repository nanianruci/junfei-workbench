"""Switch the tested EXE after checking idle state and backing up account1 databases."""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import time
import urllib.request

root=Path(__file__).resolve().parents[1]
release=Path('D:/AmazonAgentReleases/20261102-generated-gallery-inspection')
source=Path('C:/Users/ExampleUser00/AmazonListingWorkbenchData')
pre=json.loads((root/'automation/data/gallery-inspection-predeploy-20261102.json').read_text(encoding='utf-8'))
assert pre['accountId']==1 and pre['overview']['summary']['running']==0
assert all(j['status'] in ('completed','failed','cancelled') for j in pre['imageJobs'])
backup=release/'pre-switch-data';backup.mkdir(exist_ok=False)
files=[]
for path in source.glob('*.sqlite3'):
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db,closing(sqlite3.connect(backup/path.name)) as dest:
        db.backup(dest)
        assert dest.execute('pragma integrity_check').fetchone()[0]=='ok'
    files.append(path.name)
old='D:\\AmazonAgentReleases\\20261102-generated-gallery-export\\AmazonAgent\\AmazonAgent.exe'
cmd="Get-CimInstance Win32_Process -Filter \"name='AmazonAgent.exe'\" | Where-Object {$_.ExecutablePath -eq '"+old+"'} | ForEach-Object {Stop-Process -Id $_.ProcessId}"
subprocess.run(['powershell','-NoProfile','-Command',cmd],check=True)
exe=release/'AmazonAgent/AmazonAgent.exe'
process=subprocess.Popen([str(exe)],env={**os.environ,'JUNFEI_OPEN_BROWSER':'0'},creationflags=subprocess.CREATE_NO_WINDOW)
for _ in range(50):
    try:
        with urllib.request.urlopen('http://127.0.0.1:18765/api/desktop-health',timeout=2) as r:
            assert json.load(r)['app']=='amazon-listing-workbench'
        # Confirm this endpoint is serving the new packaged JS, not a previous listener.
        with urllib.request.urlopen('http://127.0.0.1:18765/generated-gallery.js',timeout=2) as r:
            assert b'mountGeneratedGallery' in r.read()
        with urllib.request.urlopen('http://127.0.0.1:18765/agent-center.js',timeout=2) as r:
            assert b'agentGeneratedGalleryStatus' in r.read()
        break
    except Exception:time.sleep(.2)
else:raise RuntimeError('New EXE not ready')
record={'pid':process.pid,'executable':str(exe),'backup':str(backup),'databaseCount':len(files),
        'isolatedSmoke':'passed','tests':{'gallery_export_agent':81,'pipeline':21},
        'paidCalls':0,'erpModified':False,'fullPipelineComplete':False}
(root/'automation/data/gallery-inspection-deployment-20261102.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(record))
