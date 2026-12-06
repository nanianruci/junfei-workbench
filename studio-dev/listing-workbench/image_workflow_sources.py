"""Read-only checked mother artworks for the current account's image workflow."""
import json
from contextlib import closing

def list_sources(product_id):
    import image_engine as engine
    items=[]
    with closing(engine.db())as connection:
        rows=connection.execute("SELECT body FROM tasks WHERE product_id=? AND json_extract(body,'$.status')='completed' AND json_extract(body,'$.request.mode')='suite' ORDER BY updated DESC LIMIT 100",(product_id,)).fetchall()
    retired=set();retired_hashes=set()
    for raw, in rows:
        candidate=json.loads(raw);scope=candidate.get('request',{}).get('detailTemplateRevision')or{}
        if scope.get('colourFeasibilityEvidence'):
            retired.update((scope['baseTaskId'],int(slot))for slot in scope.get('leaves',{}));retired_hashes.add(scope['colourFeasibilityEvidence']['sourceSha256'])
    for row in rows:
        task=json.loads(row[0])
        for result in task.get('results',[]):
            if(task['id'],result.get('index'))in retired:continue
            review=result.get('review',{});shot=result.get('shot',{})
            if review.get('blocking')is not False or review.get('identityPreserved')is not True or review.get('issues'):continue
            policy=None
            if task.get('request',{}).get('sourceDetailPolicy'):
                import source_detail_contract as details
                try:details.assert_contract(task.get('sourceDetailContract'),task['request']['referenceSha256'])
                except ValueError:continue
                if any(review.get(k)is not True for k in details.FLAGS):continue
                policy='source-grounded-colour-variant-v3'
            if shot.get('apparelKind')=='size' or result.get('productionMethod')=='verified-size-data-typesetting':continue
            if type(result.get('index'))is not int or not result.get('image'):continue
            try:_,digest=engine.asset(result['image'])
            except(ValueError,OSError):continue
            if digest in retired_hashes:continue
            if result.get('sha256')and result['sha256']!=digest:continue
            template=shot.get('officialTemplate')or{}
            receipt=result.get('templateExecution')or{}
            is_main=shot.get('apparelKind')=='white' or shot.get('layout')=='main'
            if not is_main and (not template.get('id') or receipt.get('artworkReferenceSubmitted')is not True or receipt.get('completeOriginalPromptSubmitted')is not True):continue
            items.append({'taskId':task['id'],'resultIndex':result['index'],'image':result['image'],'sha256':digest,
              'kind':shot.get('apparelKind')or shot.get('layout')or'gallery','created':task.get('created'),
              'templateStyle':template.get('style'),'brief':task['request'].get('brief','')[:180],
              'warnings':review.get('warnings',[]),'colourVariantPolicy':policy})
    return items
