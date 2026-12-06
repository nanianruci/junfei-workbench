"""Verify a complete native Amazon family across its actual pagination.

Single-page verification stays strict. Every page retains its own original
observation; no page total or SKU-prefix search substitutes for observed rows.
"""
import argparse
import copy
import json
import math
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from amazon_variation_family import assess


def assess_pages(expected, observations):
    if not observations:
        raise ValueError('Actual native family pages required')
    count = len(expected['children'])
    first = observations[0]
    parent = first.get('parentAsin')
    issues, seen, rows = [], [], []
    page_size = first.get('pagination', {}).get('pageSize')
    if type(page_size) is not int or page_size not in (10, 25, 50, 100):
        raise ValueError('Actual supported pagination metadata required')
    page_count = math.ceil(count / page_size)
    baseline = {**expected, 'parentAsin': expected.get('parentAsin') or parent}
    for observation in observations:
        check = assess(baseline, observation)
        issues.extend(i for i in check['issues'] if i['code'] != 'MISSING_CHILDREN')
        paging = observation.get('pagination') or {}
        page = paging.get('page')
        parts = urlsplit(observation.get('url', ''))
        query = parse_qs(parts.query)
        if (type(page) is not int or not 1 <= page <= page_count
                or paging.get('pageSize') != page_size or paging.get('totalItems') != count
                or query.get('page') != [str(page)] or query.get('pageSize') != [str(page_size)]
                or not parts.path.startswith('/myinventory/inventory/variations/')
                or parts.path != urlsplit(first.get('url', '')).path):
            issues.append({'code': 'PAGINATION_IDENTITY_MISMATCH', 'page': page})
        else:
            required_rows = min(page_size, count - (page - 1) * page_size)
            if len(observation.get('children', [])) != required_rows:
                issues.append({'code': 'INCOMPLETE_PAGE', 'page': page, 'required': required_rows})
        seen.append(page)
        rows.extend(observation.get('children', []))
    if len(seen) != page_count or set(seen) != set(range(1, page_count + 1)):
        issues.append({'code': 'MISSING_OR_REPEATED_PAGE', 'observedPages': seen})
    combined = copy.deepcopy(first)
    combined['children'] = rows
    combined['observedAt'] = max(str(o.get('observedAt', '')) for o in observations)
    report = assess(baseline, combined)
    report['captureMode'] = 'complete_paginated_amazon_family'
    report['sourceObservationCount'] = len(observations)
    report['pages'] = [o.get('pagination') for o in observations]
    report['issues'].extend(issues)
    if report['issues']:
        report.update(verified=False, status='unverified', verifiedChildCount=0,
                      originalChildSkusAndAsinsPreserved=False)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', required=True)
    parser.add_argument('--observation', action='append', required=True)
    parser.add_argument('--report', required=True)
    args = parser.parse_args()
    expected = json.loads(Path(args.baseline).read_text('utf8'))
    packets = [json.loads(Path(p).read_text('utf8')) for p in args.observation]
    observations = [p.get('observation', p) for p in packets]
    result = assess_pages(expected, observations)
    from capture_amazon_variation_family import atomic_json
    atomic_json(args.report, {'verification': result, 'observations': observations,
                             'sourceFiles': args.observation, 'baseline': args.baseline})
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result['verified'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
