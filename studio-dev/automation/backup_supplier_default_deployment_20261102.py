import json
import sqlite3
from pathlib import Path

source=Path('C:/Users/ExampleUser00/AmazonListingWorkbenchData')
destination=Path('D:/AmazonAgentReleases/20261102-supplier-default-images/pre-switch-data')
destination.mkdir(exist_ok=False)
files=[]
for path in source.glob('*.sqlite3'):
    with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as db, sqlite3.connect(destination/path.name) as backup:
        db.backup(backup)
        if backup.execute('pragma integrity_check').fetchone()[0]!='ok':raise RuntimeError('Backup integrity failed')
    files.append(path.name)
print(json.dumps({'backup':str(destination),'files':files}))
