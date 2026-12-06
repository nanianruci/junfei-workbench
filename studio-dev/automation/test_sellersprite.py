import io
import json
import unittest
from unittest.mock import patch
import sellersprite


class Response(io.BytesIO):
    def __init__(self, data, headers=None):
        super().__init__(data)
        self.headers = headers or {'Content-Type': 'application/json'}


class SellerSpriteTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path
        self.cache_tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.cache_tmp.cleanup)
        self.cache_patch=patch('sellersprite_cache.DB',Path(self.cache_tmp.name)/'shared.sqlite3')
        self.cache_patch.start()
        self.addCleanup(self.cache_patch.stop)

    def test_shared_cache_reuses_across_clients_and_preserves_parameters(self):
        import sellersprite_cache
        a=sellersprite.Client('first');b=sellersprite.Client('second')
        with patch.object(a,'_call_remote',return_value={'title':'Robe'}) as first,patch.object(b,'_call_remote',return_value={'title':'Other'}) as second:
            self.assertEqual(a.call('asin_detail',{'asin':'b07rknspbr','marketplace':'de'}),{'title':'Robe'})
            self.assertEqual(b.call('asin_detail',{'marketplace':'DE','asin':'B07RKNSPBR'}),{'title':'Robe'})
            second.assert_not_called()
            b.call('asin_detail',{'marketplace':'US','asin':'B07RKNSPBR'})
            second.assert_called_once()
        self.assertEqual(sellersprite_cache.stats()['hits'],1)

    def test_cache_expiry_errors_and_empty_results(self):
        import sellersprite_cache
        a=sellersprite.Client('key');args={'asin':'B07RKNSPBR','marketplace':'DE'}
        with patch.object(a,'_call_remote',side_effect=[ValueError('failed'),{}, {'title':'Robe'},{'title':'Fresh'}]) as remote:
            with self.assertRaises(ValueError):a.call('asin_detail',args)
            self.assertEqual(a.call('asin_detail',args),{})
            self.assertEqual(a.call('asin_detail',args),{'title':'Robe'})
            with sellersprite_cache.connection() as c:c.execute('UPDATE cache SET expires=0')
            self.assertEqual(a.call('asin_detail',args),{'title':'Fresh'})
            self.assertEqual(remote.call_count,4)

    def test_cache_concurrent_requests_fetch_once(self):
        import sellersprite_cache,time
        from concurrent.futures import ThreadPoolExecutor
        def fetch():
            time.sleep(.1)
            return {'items':[{'keyword':'robe'}]}
        with patch('sellersprite_cache.time.sleep', wraps=time.sleep),patch.object(sellersprite.Client,'_call_remote',side_effect=lambda *a:fetch()) as remote:
            with ThreadPoolExecutor(2) as pool:
                results=list(pool.map(lambda _:sellersprite.Client('key').call('keyword_miner',{'keyword':'robe','marketplace':'DE','page':1}),range(2)))
            self.assertEqual(results[0],results[1])
            self.assertEqual(remote.call_count,1)

    def test_official_url_parsing_and_secret_stays_private(self):
        self.assertEqual(sellersprite.key_value('https://mcp.sellersprite.com/mcp?secret-key=test%2Bkey'), 'test+key')
        with self.assertRaises(ValueError):
            sellersprite.key_value('https://evil.example/mcp?secret-key=test')
        with patch.object(sellersprite, 'current_key', return_value='private'):
            self.assertEqual(sellersprite.current_key(), 'private')

    def test_json_and_sse_rpc(self):
        for sse in (False, True):
            def open_request(req, **kwargs):
                self.assertIn('secret-key=key', req.full_url)
                rid = json.loads(req.data)['id']
                payload = json.dumps({'jsonrpc': '2.0', 'id': rid, 'result': {'tools': []}}).encode()
                return Response(b'data: '+payload+b'\n\n' if sse else payload, {'Content-Type': 'text/event-stream' if sse else 'application/json', 'Mcp-Session-Id': 'session'})
            with patch('sellersprite.build_opener') as opener:
                opener.return_value.open.side_effect = open_request
                client = sellersprite.Client('key')
                self.assertEqual(client.rpc('tools/list'), {'tools': []})
                self.assertEqual(client.session, 'session')

    def test_tools_error_never_echoes_remote_secret(self):
        client = sellersprite.Client('key')
        client.tools = {'asin_detail': {'inputSchema': {'properties': {'asin': {}}, 'required': ['asin']}}}
        with patch.object(client, 'rpc', return_value={'isError': True, 'content': [{'type': 'text', 'text': 'secret-key=private'}]}):
            with self.assertRaises(ValueError) as error:
                client.call('asin_detail', {'asin': 'B0FVS1X3SP'})
            self.assertNotIn('private', str(error.exception))

