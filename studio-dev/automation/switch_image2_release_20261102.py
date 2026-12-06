import json
import os
from pathlib import Path
import sqlite3
import subprocess
import time
import urllib.request

release=Path('D:/AmazonAgentReleases/20261102-image2-resolution')
source=Path('C:/Users/ExampleUser00/AmazonListingWorkbenchData')
backup=release/'pre-switch-data'
backup.mkdir(exist_ok=False)
files=[]
for path in source.glob('*.sqlite3'):
    with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as db, sqlite3.connect(backup/path.name) as dest:
        db.backup(dest)
        assert dest.execute('pragma integrity_check').fetchone()[0]=='ok'
    files.append(path.name)
subprocess.run(['powershell','-NoProfile','-Command',
    "Get-CimInstance Win32_Process -Filter \"name='AmazonAgent.exe'\" | Where-Object {$_.ExecutablePath -eq 'D:\\AmazonAgentReleases\\20261102-supplier-default-images\\AmazonAgent\\AmazonAgent.exe'} | ForEach-Object {Stop-Process -Id $_.ProcessId}"], check=True)
exe=release/'AmazonAgent/AmazonAgent.exe'
process=subprocess.Popen([str(exe)],env={**os.environ,'JUNFEI_OPEN_BROWSER':'0'},creationflags=subprocess.CREATE_NO_WINDOW)
for _ in range(50):
    try:
        with urllib.request.urlopen('http://127.0.0.1:18765/api/desktop-health',timeout=2) as r:
            assert json.load(r)['app']=='amazon-listing-workbench'
        break
    except Exception:time.sleep(.2)
else:raise RuntimeError('New process not ready')
record={'pid':process.pid,'executable':str(exe),'backup':str(backup),'databaseCount':len(files),
        'isolatedSmoke':'passed','tests':{'images_budget_agent':95,'pipeline':21},
        'fix':'gpt-image-2 sends the selected ratio and explicit lower-case resolution tier',
        'paidImageSubmitted':False,'erpModified':False,'fullPipelineComplete':False}
Path('automation/data/image2-resolution-deployment-20261102.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(record))
