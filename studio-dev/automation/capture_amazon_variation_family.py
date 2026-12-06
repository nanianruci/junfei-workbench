"""Read the currently opened Amazon family through the native Ziniao CLI.

No navigation, upload, publishing, cookies or credentials. A search for a SKU
prefix cannot pass: capture requires Amazon's dedicated parent variation page.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from amazon_variation_family import assess


CAPTURE_SCRIPT = r"""JSON.stringify((()=>{
 const text=document.body.innerText, family=/^\/myinventory\/inventory\/variations\//.test(location.pathname);
 const parentSku=text.match(/(?:父 SKU[：:]|Parent SKU:)\s*([^\s]+)/)?.[1]||null;
 const parentAsin=text.match(/Parent ASIN:\s*([A-Z0-9]{10})\b/)?.[1]||null;
 const headers=[...document.querySelectorAll('.dropdown-account-switcher-header')].filter(e=>e.getClientRects().length).map(e=>e.innerText.trim());
 const children=[...document.querySelectorAll('[data-sku]')].map(row=>{
  const sku=row.getAttribute('data-sku'),body=row.innerText;
  const asins=[...new Set([...row.querySelectorAll('a[href]')].map(a=>a.href.match(/amazon\.[^/]+\/dp\/([A-Z0-9]{10})(?:[/?]|$)/)?.[1]).filter(Boolean))];
  return{sku,asin:asins.length===1?asins[0]:null,parentSku,parentAsin,
   rowText:body.slice(0,1100),asinLinks:asins};
 });
 return{url:location.href,observedAt:new Date().toISOString(),source:'ziniao_cli_amazon_inventory',
  pagination:{page:Number(document.querySelector('kat-pagination')?.getAttribute('page'))||null,
   pageSize:Number(document.querySelector('kat-pagination')?.getAttribute('items-per-page'))||null,
   totalItems:Number(document.querySelector('kat-pagination')?.getAttribute('total-items'))||null,
   urlPage:new URL(location.href).searchParams.get('page'),urlPageSize:new URL(location.href).searchParams.get('pageSize')},
  selectedHeader:headers.length===1?headers[0]:null,selectedHeaders:headers,parentSku,parentAsin,
  relationshipEvidence:family&&parentSku&&parentAsin?'expanded_variation_family':'unverified_page',
  children,familyHeaderText:text.slice(Math.max(0,text.indexOf('父 SKU')),Math.max(0,text.indexOf('父 SKU'))+500)};
})())"""


def atomic_json(path, value):
    path = Path(path)
    if path.exists():
        shutil.copy2(path, path.with_name(path.name + '.previous'))
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf8')
    os.replace(temporary, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cli', required=True, help='Absolute path of ziniao-cli.exe')
    parser.add_argument('--target-id', required=True)
    parser.add_argument('--baseline', required=True, help='Approved original SKU/ASIN baseline JSON')
    parser.add_argument('--report', required=True, help='Output JSON, previous version retained')
    args = parser.parse_args()
    cli = Path(args.cli)
    if not cli.is_absolute() or not cli.is_file():
        parser.error('--cli must identify the installed native executable')
    expected = json.loads(Path(args.baseline).read_text('utf8'))
    process = subprocess.run([str(cli), 'page', 'exec', '--store-id', str(expected['storeId']),
                              '--target-id', args.target_id, '--script', CAPTURE_SCRIPT],
                             capture_output=True, encoding='utf8', timeout=45,
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    receipt = {'returnCode': process.returncode, 'stdout': process.stdout, 'stderr': process.stderr}
    atomic_json(args.report + '.cli-receipt.json', receipt)
    response = json.loads(process.stdout)
    if process.returncode or not response.get('ok'):
        raise RuntimeError('Native read failed; original receipt retained, no business action')
    actual_store = response.get('data', {}).get('storeId')
    if str(actual_store) != str(expected['storeId']):
        raise RuntimeError('Native store identity mismatch; no verification recorded')
    data = response['data']['data']
    if data.get('exceptionDetails'):
        raise RuntimeError(data['exceptionDetails'])
    observation = json.loads(data['result'])
    observation['storeId'] = str(actual_store)
    report = assess(expected, observation)
    atomic_json(args.report, {'verification': report, 'observation': observation})
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report['verified'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
