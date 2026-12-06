"""Isolated local UI preview with disposable fake data and no provider credentials."""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'listing-workbench'))


def main():
    with tempfile.TemporaryDirectory(prefix='junfei-agent-preview-') as folder:
        data = Path(folder)
        os.environ['JUNFEI_ACCOUNT_DATA'] = str(data)
        os.environ['JUNFEI_ACCOUNTS_DB'] = str(data / 'accounts.sqlite3')
        for key in ('DEEPSEEK_API_KEY', 'APIMART_API_KEY', 'SELLERSPRITE_MCP_KEY', 'JUNFEI_SHARED_CREDENTIALS'):
            os.environ.pop(key, None)
        import secrets_store
        secrets_store.ROOT = data / 'credentials'
        import server
        server.accounts.register({'username': 'preview', 'password': 'preview-only-12345', 'name': '隔离演示账号'}, setup=True)
        fixture = {'products': [{'id': 'preview-product', 'name': '隔离测试产品（不刊登）', 'cat': '日用百货',
                                'owner': '演示', 'status': '制作中', 'color': '#778b79', 'colors': 1, 'sizes': 1,
                                'market': 'US', 'colorNames': 'Black', 'sizeNames': 'M'}], 'copy': {}, 'reviews': {}}
        if '--supplier-demo' in sys.argv:
            capture = json.loads((ROOT / 'automation/data/1688-705907720182-capture-20261101.json').read_text(encoding='utf-8'))
            server.importer.merge_browser_capture(fixture, dict(capture, targetProductId='preview-product', market='US'))
            fixture['products'][0]['name'] = '真实货源资料的隔离展示（不刊登）'
        with server.database() as c:
            c.execute('INSERT INTO workspace VALUES (1,1,?)', (json.dumps(fixture, ensure_ascii=False),))
        if '--selection-demo' in sys.argv:
            server.agent_center.save_profile(1, {'name': '隔离核验店铺（测试）', 'store': '测试店铺，不提交ERP',
                'marketplace': 'US', 'shippingTemplate': '测试模板', 'quantity': 88, 'mode': 'draft'})
            candidate = server.market_research.candidate({'asin': 'B012345678', 'title': '隔离演示候选（模拟数据，不代表真实商品）'}, 'US')
            server.market_research.save({'id': 'preview-selection', 'created': 1, 'status': 'completed',
                'stage': '隔离演示候选，不是真实调研', 'request': {'market': 'US', 'month': '202609', 'query': '隔离演示'},
                'candidates': [candidate], 'evidence': [], 'warnings': ['模拟测试资料，不用于选品结论或刊登'], 'analysis': None})
        http = server.ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        print('PREVIEW_URL=http://127.0.0.1:' + str(http.server_port), flush=True)
        try: http.serve_forever()
        finally: http.server_close()


if __name__ == '__main__': main()
