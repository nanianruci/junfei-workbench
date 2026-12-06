"""Repair verified hem framing and template-only positions, retaining real pixels."""
import copy
import time
from image_engine_suite_revision import digest,passed


def start(data,product,engine):
    if set(data)!={'productId','fixSourceDetailLayoutDefects'}or data['productId']!=product['id']:
        raise ValueError('细节排版修复须沿当前商品原任务')
    with engine.LOCK:
        task=engine.get(data['fixSourceDetailLayoutDefects']);scope=task.get('sourceDetailLayoutRework',{}).get('correction',{})
        if task['productId']!=product['id']:raise ValueError('原任务不属于当前商品')
        if scope.get('finalLayoutRepair'):return task
        rows=task.get('results',[])
        if (task['id']in engine.ACTIVE or task['status']!='needs_revision'or task.get('pending')
                or scope.get('phase')!='completed'or len(rows)!=7
                or any(rows[i].get('sourceLayoutRound')!=2 or passed(rows[i])for i in(1,2))
                or rows[1]['review'].get('templateFollowed')is not True
                or rows[2]['review'].get('sourceStructureMatched')is not True
                or rows[2]['review'].get('sourceColourMatched')is not True
                or rows[2]['review'].get('patternPlacementMatched')is not True
                or rows[2]['review'].get('templateFollowed')is not False):
            raise ValueError('只修复已核实的首图下摆裁切和第二图模板位置，不重检其他失败')
        engine.assert_assets(task);engine.require_codex()
        proposals=[scope['layouts'][str(i)]['proposal']for i in(1,2)]
        hems=[[layer for layer in proposal['sourceLayers']if layer.get('sourceIndex')==0]for proposal in proposals]
        if any(len(x)!=1 for x in hems):raise ValueError('无法唯一对应真实下摆图层')
        scope['finalLayoutRepair']={'phase':'queued','originalResults':copy.deepcopy(rows),
            'originalLayoutRecords':copy.deepcopy(scope['layouts']),'priorResultsDigest':digest(rows),
            'verifiedHemCrop':copy.deepcopy(hems[1][0]['crop']),'maximumLayoutRepairs':1,
            'newImageGenerations':0,'qualityThresholdsChanged':False,'plannedAt':time.time()}
        task['status']='queued';engine.save(task);engine.launch(task['id'])
    return engine.get(task['id'])


def execute(task,engine):
    from source_detail_layout_rework import compose
    scope=task['sourceDetailLayoutRework']['correction'];repair=scope['finalLayoutRepair']
    if repair['phase']!='queued'or digest(task['results'])!=repair['priorResultsDigest']:
        raise ValueError('本次排版缺陷修复已开始或结果改变，只能对账')
    repair['phase']='started';engine.save(task)
    refs=task['request']['references'];sources={i:engine.asset(refs[i])[0]for i in(0,2)}
    for slot in(1,2):
        old=copy.deepcopy(task['results'][slot]);record=scope['layouts'][str(slot)]
        proposal=copy.deepcopy(record['proposal']);hem=next(l for l in proposal['sourceLayers']if l.get('sourceIndex')==0)
        if slot==1:
            # The second actual result independently passed construction QA and
            # visibly includes the hem; reuse that AI-planned crop, not hand points.
            hem['crop']=copy.deepcopy(repair['verifiedHemCrop'])
            proposal['reason']='Use the independently source-structure-checked hem crop from original slot2 in the existing C2 third circular inset; all other positions remain fixed.'
        else:
            template=old['shot']['officialTemplate']
            plan=engine.json_model(
                'Correct ONLY the layout positions of this actual C9 detail artwork to match the supplied original template. '
                'Return {insetBoxes:[[x,y,w,h],[x,y,w,h],[x,y,w,h]],texts:[{text:str,style:"caption",box:[x,y,w,h]}],reason:str}. '
                'Coordinates normalized0..1, square canvas1600x1600, x+w<=1,y+h<=1. The template has THREE circular '
                'hotspots in an ASYMMETRIC pattern, including its LOWER LEFT circle. Keep all THREE circles, not '
                'a right-side column and not a rectangular lower-right inset. Keep the headline modest with compact '
                'callout type,42px bold. Exact four texts: RIB KNIT DETAILS, ROUND NECKLINE, ARMHOLE EDGE, STITCHED HEM. '
                'All actual source photo crops are frozen; output only their new canvas boxes in the same order, '
                'and four compact factual text positions. Do not change source crops or product pixels. Ensure '
                'the third circle shows the actual lower edge, allowing the hem to remain legible within the circle. '
                'The base is a large flat neckline/armhole photo filling the canvas. Reference1 actual current output, '
                'reference2 original template. This is a genuine template-position correction, not a request for approval.',
                {'originalProposal':proposal,'actualFailures':old['review']['issues'],'originalTemplatePrompt':template['prompt']},
                [old['image'],template['url']],'source_detail_template_positions_repair_2')
            layers=proposal['sourceLayers'][1:];boxes=plan.get('insetBoxes')
            if not isinstance(boxes,list)or len(boxes)!=len(layers):raise ValueError('须返回三个原图圆形热点位置')
            for layer,box in zip(layers,boxes):layer.update(box=box,shape='ellipse')
            texts=plan.get('texts')
            if (not isinstance(texts,list)or len(texts)!=4 or {x.get('text')for x in texts}!=set(old['shot']['copy'])):
                raise ValueError('原有真实标签缺失或出现新断言')
            proposal.update(texts=texts,reason=plan.get('reason'));repair['positionPlan']=copy.deepcopy(plan)
        repair.setdefault('proposals',{})[str(slot)]=copy.deepcopy(proposal);engine.save(task)
        output=compose(sources,proposal['sourceLayers'],proposal['texts']);saved=engine.cache(output)
        row=copy.deepcopy(old);row.update(image=saved['url'],raw=saved['url'],sha256=saved['sha256'],
            sourceLayoutPlanDigest=digest(proposal));row.pop('review',None);row.pop('compositionReview',None)
        row['shot'].update(sourceLayers=copy.deepcopy(proposal['sourceLayers']),copy=[x['text']for x in proposal['texts']])
        old['candidateRole']='superseded_source_crop_or_template_positions';task.setdefault('attempts',[]).append(old)
        task['results'][slot]=row;task['plan']['shots'][slot]=copy.deepcopy(row['shot']);record['proposal']=copy.deepcopy(proposal)
        engine.save(task);engine.review(task,row,refs[2]);engine.save(task)
    if any(task['results'][i]!=repair['originalResults'][i]for i in(0,3,4,5,6)):
        raise ValueError('不得修改其他原图位')
    repair.update(phase='completed',completed=time.time())
    task.update(status='completed'if all(map(passed,task['results']))and task.get('lifestyleSetReview',{}).get('blocking')is False else'needs_revision',completed=time.time());engine.save(task)
