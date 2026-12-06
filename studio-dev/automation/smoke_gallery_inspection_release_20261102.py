"""Isolated packaged HTTP export check with synthetic job/cache fixtures, no paid calls."""
import hashlib
import http.cookiejar
import io
import json
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from PIL import Image

EXE=Path('D:/AmazonAgentReleases/20261102-generated-gallery-inspection/AmazonAgent/AmazonAgent.exe')
with tempfile.TemporaryDirectory(prefix='gallery-export-smoke-') as temp:
    folder=Path(temp)
    process=subprocess.Popen([str(EXE)],env={**os.environ,'JUNFEI_ACCOUNT_DATA':temp,'JUNFEI_PORT':'18791','JUNFEI_OPEN_BROWSER':'0'},creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        def call(path,data=None,binary=False):
            req=urllib.request.Request('http://127.0.0.1:18791'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
            with opener.open(req,timeout=15) as r:
                raw=r.read();return raw if binary else json.loads(raw)
        for _ in range(60):
            try:
                assert call('/api/desktop-health')['app']=='amazon-listing-workbench';break
            except Exception:time.sleep(.2)
        else:raise RuntimeError('EXE not ready')
        pw=secrets.token_urlsafe(24)
        call('/api/auth/setup',{'username':'gallerytest','password':pw})
        assert call('/api/auth/login',{'username':'gallerytest','password':pw})['user']['id']==1
        assert b'generated-gallery.js' in call('/',binary=True)
        assert b'mountGeneratedGallery' in call('/generated-gallery.js',binary=True)
        call('/api/image/jobs')
        job={'id':'synthetic-job','productId':'smoke-product','status':'completed','slot':'main','images':['https://example.com/synthetic.png']}
        with sqlite3.connect(folder/'image_jobs.sqlite3') as conn:
            conn.execute('INSERT INTO jobs VALUES (?,?)',(job['id'],json.dumps(job)))
        conn.close()
        buf=io.BytesIO();Image.new('RGB',(1600,1600),'white').save(buf,format='PNG');raw=buf.getvalue()
        cache=folder/'generated-gallery-results';cache.mkdir()
        key=hashlib.sha256(json.dumps([job['id'],0,job['images'][0]]).encode()).hexdigest()
        (cache/(key+'.image')).write_bytes(raw)
        product={'id':'smoke-product','sku':'SMOKE','name':'Synthetic fixture','cat':'test','owner':'test','status':'draft','color':'white','colors':1,'sizes':1,'market':'US','generatedGallerySelection':{'version':1,'sourceStudioProjectId':None,'items':[{'jobId':job['id'],'sha256':hashlib.sha256(raw).hexdigest()}]}}
        workspace={'products':[product],'copy':{'smoke-product-US':{'title':'Synthetic draft'}},'reviews':{}}
        state=call('/api/state');call('/api/state',{'revision':state.get('revision',0),'state':workspace})
        export=call('/api/listing/export?productId=smoke-product',binary=True)
        with zipfile.ZipFile(io.BytesIO(export)) as z:
            manifest=json.loads(z.read('SMOKE/image-manifest.json'))
            assert len(manifest['images'])==1
            item=manifest['images'][0]
            assert item['jobId']=='synthetic-job' and item['humanReviewed'] is False
            assert z.read(item['file'])==raw
        profile=call('/api/agent/profile',{'name':'Inspection','store':'Test','marketplace':'US','shippingTemplate':'FBM','quantity':88})['profile']
        task=call('/api/agent/create',{'goal':'Inspect generated gallery','profileId':profile['id'],'productId':'smoke-product','taskMode':'inspect'})['task']
        call('/api/agent/start',{'id':task['id']})
        for _ in range(100):
            task=call('/api/agent/task?id='+task['id'])
            if task['status'] in ('inspection_done','blocked','needs_review'):break
            time.sleep(.1)
        check=task['results']['images']
        assert check['gallerySource']=='generated_jobs' and check['galleryCount']==1
        assert check['selectedGeneratedImages'][0]['jobId']=='synthetic-job'
        assert check['ok'] is False and check['imageRunsAwaitingAttention']==1
        assert b'agentGeneratedGalleryStatus' in call('/agent-center.js',binary=True)
        # The new account has the same product ID, but no owner job rows/cache.
        call('/api/auth/register',{'username':'galleryother','password':pw})
        with sqlite3.connect(folder/'accounts.sqlite3') as conn:
            conn.execute("UPDATE users SET status='active' WHERE username='galleryother'")
        conn.close()
        assert call('/api/auth/login',{'username':'galleryother','password':pw})['user']['id']==2
        state=call('/api/state');call('/api/state',{'revision':state.get('revision',0),'state':workspace})
        try:call('/api/listing/export?productId=smoke-product',binary=True)
        except urllib.error.HTTPError as e:
            assert e.code==400 and 'error' in json.loads(e.read())
        else:raise AssertionError('Other account exported owner image')
        print(json.dumps({'exe':str(EXE),'isolatedSmoke':'passed','syntheticExportImageCount':1,'crossAccountRejected':True,'paidCalls':0}))
    finally:
        # Stop this isolated process tree so employee runtimes release fixture files.
        subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],check=True,capture_output=True)
        process.wait(timeout=10)
        # taskkill can return before Windows has released the child's file handles.
        time.sleep(.5)
