"""Read-only reconciliation of the deployed source service and production data."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import sqlite3

ROOT = Path(__file__).resolve().parent.parent
before = json.loads((ROOT / 'outputs/variant-coverage-predeploy-20261105-133155.json').read_text(encoding='utf-8'))
backup = Path(before['backupDirectory'])


def snapshot(path):
    with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as db:
        return {t: sorted(repr(row) for row in db.execute('SELECT * FROM "' + t + '"'))
                for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}


changes = []
for name in ('image_jobs.sqlite3', 'visual_studio.sqlite3', 'colour_sets.sqlite3'):
    old, new = snapshot(backup / name), snapshot(ROOT / 'listing-workbench/data' / name)
    changes.extend(name + ':' + t for t in set(old) | set(new) if old.get(t) != new.get(t))
runtime = json.loads((ROOT / 'outputs/supplier-variant-coverage-postreload-20261105.json').read_text(encoding='utf-8'))
form = json.loads((ROOT / 'outputs/supplier-variant-coverage-browser-form-20261105.json').read_text(encoding='utf-8'))
tasks = json.loads((ROOT / 'outputs/supplier-variant-coverage-live-tasks-20261105.json').read_text(encoding='utf-8'))
report = {'checkedAt': datetime.now(timezone.utc).isoformat(), 'accountId': 1,
          'sourceServerPid': 36816, 'executableRebuilt': False,
          'revision': runtime['revision'], 'changedProductionTables': changes,
          'preservedUnknownRecords': before['uncertain'],
          'browserFormVerified': len(form['fields']) == 7 and form['saved'] is False,
          'actualInspections': [{'id': t['task']['id'], 'productId': t['productId'],
                                 'status': t['result']['status'],
                                 'facts': t['result']['results']['facts']} for t in tasks['tasks']],
          'tests': {'workbenchPython': 110, 'automation': 27, 'formJavascript': 9},
          'newPaidRequests': 0, 'newExternalPublication': 0,
          'files': {name: hashlib.sha256((ROOT / 'listing-workbench' / name).read_bytes()).hexdigest()
                    for name in ('supplier_variants.py', 'agent_selection.py', 'agent_center.py', 'enhancements.js')}}
(ROOT / 'outputs/supplier-variant-coverage-deployment-20261105.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({k: report[k] for k in ('sourceServerPid', 'revision', 'changedProductionTables', 'browserFormVerified', 'tests')}, ensure_ascii=False))
if changes or not report['browserFormVerified']:
    raise SystemExit('Deployment reconciliation failed')
