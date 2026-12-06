"""Summarize the actual USPTO export; never upgrades patent clearance."""
import csv
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent / 'data'
source = root / 'pvc-patent-title-export-20261102.csv'
with source.open(encoding='utf-8-sig', newline='') as handle:
    rows = list(csv.DictReader(handle))
designs = [r for r in rows if r['Document ID'].startswith('US D')]
result = {
    'source': str(source.resolve()),
    'sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
    'officialSource': 'https://ppubs.uspto.gov/pubwebapp/',
    'query': '(tablecloth OR (table ADJ protector) OR (desk ADJ mat)).TI.',
    'displayedHitCount': 112,
    'exportedRepresentativeCount': len(rows),
    'familyFilter': True,
    'designRepresentativeCount': len(designs),
    'designs': [{key: r[key] for key in ('Document ID', 'Date Published', 'Title', 'Application Number')} for r in designs],
    'nextDocumentReviews': ['US D1078746 S', 'US D1072547 S', 'US D971646 S', 'US D758764 S', 'US 20060032416 A1', 'US 20040177526 A1'],
    'status': 'review',
    'limits': '83 family-filtered representatives exported, not all112 publication rows. Titles are triage only; drawings, claims and status remain to be reviewed. Not clearance.',
}
target = root / 'pvc-patent-export-review-20261102.json'
target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({key: result[key] for key in ('exportedRepresentativeCount', 'designRepresentativeCount', 'status')}, ensure_ascii=False))
