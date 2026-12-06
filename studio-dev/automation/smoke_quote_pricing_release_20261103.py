"""Isolated EXE: seven synthetic images, real quote table, no provider or ERP calls."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
original=root/'automation/smoke_gallery_inspection_release_20261102.py'
source=original.read_text(encoding='utf-8').replace('20261102-generated-gallery-inspection','20261103-quote-pricing')
anchor="        workspace={'products':[product],'copy':{'smoke-product-US':{'title':'Synthetic draft'}},'reviews':{}}"
assert anchor in source
injection='''        import sys, copy
        sys.path.insert(0, str(Path.cwd()/'listing-workbench'))
        import agent_review
        fixture=json.loads((Path.cwd()/'automation/data/draft-review-prepared-20261103.json').read_text(encoding='utf-8'))
        inputs=json.loads((Path.cwd()/'automation/data/draft-review-inputs-20261103.json').read_text(encoding='utf-8'))
        product=copy.deepcopy(fixture['product']);product.update(id='smoke-product',sku='SMOKE')
        selected=[];reviewed=[]
        for i in range(7):
            j={**job,'id':'synthetic-job-'+str(i)}
            with sqlite3.connect(folder/'image_jobs.sqlite3') as conn:
                conn.execute('INSERT INTO jobs VALUES (?,?)',(j['id'],json.dumps(j)))
            conn.close()
            key=hashlib.sha256(json.dumps([j['id'],0,j['images'][0]]).encode()).hexdigest()
            (cache/(key+'.image')).write_bytes(raw)
            selected.append({'jobId':j['id'],'imageIndex':0,'sha256':hashlib.sha256(raw).hexdigest()})
            reviewed.append({'slot':i,'jobId':j['id'],'imageIndex':0,'sourceSha256':hashlib.sha256(raw).hexdigest(),
                'checks':dict.fromkeys(agent_review.IMAGE_CHECKS,True),'observations':'Synthetic test fixture only'})
        product['generatedGallerySelection']['items']=selected
        product['agentDraftReview'].update(images=reviewed,productSha256=agent_review.product_digest(product),
            reviewer='Synthetic fixture',evidence=['Synthetic fixture only'])
        workspace={'products':[product],'copy':{'smoke-product-US':inputs['listing']},'reviews':{}}
'''
source=source.replace(anchor,injection)
source=source.replace("assert len(manifest['images'])==1","assert len(manifest['images'])==7")
source=source.replace("item['jobId']=='synthetic-job'","item['jobId']=='synthetic-job-0'")
source=source.replace("check['galleryCount']==1","check['galleryCount']==7")
source=source.replace("check['selectedGeneratedImages'][0]['jobId']=='synthetic-job'","check['selectedGeneratedImages'][0]['jobId']=='synthetic-job-0'")
source=source.replace("check['ok'] is False and check['imageRunsAwaitingAttention']==1","check['ok'] is True and check['imageRunsAwaitingAttention']==0")
anchor='        # The new account has the same product ID, but no owner job rows/cache.'
production='''        production=call('/api/agent/create',{'goal':'Synthetic quote pricing test','profileId':profile['id'],
            'productId':'smoke-product','taskMode':'production','autoSourcing':False,'autoListing':False,'autoResearch':False})['task']
        call('/api/agent/start',{'id':production['id']})
        for _ in range(100):
            production=call('/api/agent/task?id='+production['id'])
            if production['status'] in ('blocked','needs_review'):break
            time.sleep(.1)
        preflight=production['results'].get('junfeiPreflight',{})
        assert preflight.get('ok'),production
        quote=next(iter(preflight['pricingBasis'].values()))
        assert quote['priceUsd']=='31.06' and quote['sourceRow']==9
        assert quote['scope']=='draft_estimate_only' and quote['finalPriceVerified'] is False
        assert production['status']=='blocked' and not production['results']['publish']['ok']
        refreshed=call('/api/agent/refresh-preflight',{'id':production['id']})['task']
        assert refreshed['status']=='blocked' and refreshed['localPreflightRevisions']
        assert next(iter(refreshed['results']['junfeiPreflight']['pricingBasis'].values()))['priceUsd']=='31.06'
        print(json.dumps({'quotePricingExeSmoke':'passed','priceUsd':quote['priceUsd'],'paidCalls':0,'erpWrites':0}))
'''
source=source.replace(anchor,production+anchor)
source=source.replace("'syntheticExportImageCount':1", "'syntheticExportImageCount':7")
exec(compile(source,str(original),'exec'))
