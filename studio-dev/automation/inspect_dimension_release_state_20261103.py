"""Read-only inventory for the dimensions release; never loads account secrets."""
import hashlib
import json
from pathlib import Path
import sqlite3
from contextlib import closing

root = Path('C:/Users/ExampleUser00/AmazonListingWorkbenchData')
result = []
for path in root.rglob('*.sqlite3'):
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro', uri=True)) as db:
        tables = [row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        record = {'path': str(path.relative_to(root)), 'tables': tables}
        for table in ('tasks', 'jobs', 'runs', 'workspace'):
            if table not in tables:
                continue
            columns = [row[1] for row in db.execute(f'PRAGMA table_info({table})')]
            if 'body' not in columns:
                continue
            rows = [json.loads(row[0]) for row in db.execute(f'SELECT body FROM {table}')]
            record[table] = {'count': len(rows), 'sha256': hashlib.sha256(json.dumps(rows,sort_keys=True,ensure_ascii=False).encode()).hexdigest()}
            if table != 'workspace':
                record[table]['statuses'] = [{'id': row.get('id'), 'status': row.get('status')} for row in rows]
    result.append(record)
print(json.dumps(result, ensure_ascii=False, indent=2))
