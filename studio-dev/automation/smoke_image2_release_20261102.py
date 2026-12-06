"""Isolated packaged-app smoke; no provider calls and no production credentials."""
import http.cookiejar
import json
import os
from pathlib import Path
import secrets
import subprocess
import tempfile
import time
import urllib.request

exe = Path('D:/AmazonAgentReleases/20261102-image2-resolution/AmazonAgent/AmazonAgent.exe')
with tempfile.TemporaryDirectory(prefix='image2-release-smoke-') as temp:
    env = {**os.environ, 'JUNFEI_ACCOUNT_DATA':temp, 'JUNFEI_PORT':'18791', 'JUNFEI_OPEN_BROWSER':'0'}
    process = subprocess.Popen([str(exe)], env=env, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        def request(path, data=None):
            body=None if data is None else json.dumps(data).encode()
            req=urllib.request.Request('http://127.0.0.1:18791'+path, data=body,
                                       headers={'Content-Type':'application/json'})
            with opener.open(req,timeout=5) as response:return json.load(response)
        for attempt in range(50):
            try:
                assert request('/api/desktop-health')['app']=='amazon-listing-workbench'
                break
            except Exception:time.sleep(.2)
        else:raise RuntimeError('EXE did not start')
        password=secrets.token_urlsafe(24)
        request('/api/auth/setup', {'username':'smoketest','name':'Isolated smoke','password':password})
        assert request('/api/auth/login', {'username':'smoketest','password':password})['user']['id']==1
        assert request('/api/image/jobs')['jobs']==[]
        budget=request('/api/image/budget')
        assert budget['limits']['enabled'] is True
        assert budget['limits']['perProductFen']==500 and budget['limits']['dailyFen']==20000
        print(json.dumps({'exe':str(exe),'isolatedSmoke':'passed','paidCalls':0,'budget':budget},ensure_ascii=False))
    finally:
        process.terminate()
        process.wait(timeout=10)
