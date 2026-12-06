"""One format-only replan of a complete, unusable pixel-coordinate response."""
import copy
import hashlib
import json
import re
import time
from image_engine_suite_revision import digest


def start(data,product,engine):
    scope=data.get('repairSourceDetailCoordinates')
    if (set(data)!={'productId','repairSourceDetailCoordinates'}or data['productId']!=product['id']
            or not isinstance(scope,dict)or set(scope)!={'taskId','receiptId','sha256'}
            or not re.fullmatch('[a-f0-9]{32}',str(scope.get('receiptId','')))):
        raise ValueError('坐标格式纠错须明确完整原回执')
    with engine.LOCK:
        task=engine.get(scope['taskId']);correction=task.get('sourceDetailLayoutRework',{}).get('correction',{})
        if task['productId']!=product['id']:raise ValueError('原任务不属于当前商品')
        if correction.get('coordinateRecovery'):
            if correction['coordinateRecovery']['grant']!=scope:raise ValueError('已有一次坐标纠错，不重复')
            return task
        if (task['id']in engine.ACTIVE or task['status']!='failed'or task.get('pending')
                or task.get('error')!='原片图层的画面位置需要有效归一化坐标'
                or correction.get('phase')!='started'or set(correction.get('layouts',{}))!={'1'}
                or digest(task['results'])!=correction['priorResultsDigest']
                or digest(task['plan'])!=correction['priorPlanDigest']):
            raise ValueError('只纠正完整返回、尚未合成的首图坐标，不重置出图失败')
        import listing_jobs,provider,image_source_layers
        path=listing_jobs.DB.parent/'listing-responses'/(scope['receiptId']+'.json');raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=scope['sha256']:raise ValueError('原规划回执SHA变化')
        record=json.loads(raw);proposal=provider.response_json(record['response'])
        from datetime import datetime
        at=datetime.fromisoformat(record['createdAt'].replace('Z','+00:00')).timestamp()
        if (record.get('purpose')!='source_detail_layout_one_correction_1'
                or not correction['layouts']['1']['intentAt']<=at<=task['updated']+5):
            raise ValueError('原规划阶段或时间不匹配')
        try:image_source_layers.validate_layers(proposal)
        except ValueError as error:
            if str(error)!=task['error']:raise
        else:raise ValueError('原规划并无该格式错误')
        engine.assert_assets(task);engine.require_codex()
        correction['coordinateRecovery']={'grant':copy.deepcopy(scope),'originalError':task['error'],
            'originalLayoutRecord':copy.deepcopy(correction['layouts']['1']),'originalProposal':proposal,
            'maximumFormatRepairs':1,'newImageGenerations':0,'startedAt':time.time()}
        correction['phase']='coordinate_recovery_queued';task['status']='queued'
        engine.save(task);engine.launch(task['id'])
    return engine.get(task['id'])


class Planner:
    def __init__(self,engine,scope):self.engine=engine;self.scope=scope
    def __getattr__(self,key):return getattr(self.engine,key)
    def json_model(self,instruction,payload,refs,purpose):
        instruction+=' CRITICAL WIRE FORMAT: canvas is SQUARE 1600x1600. ALL box/crop coordinates are normalized [x,y,width,height] floats 0..1. x+width and y+height must not exceed1. A full-canvas base has box [0,0,1,1]. Source crops normalize by each actual source width/height separately. Never output pixels. Three insets and all labels must fit within the square; no 2133px portrait canvas.'
        if purpose=='source_detail_layout_one_correction_1':
            payload={**payload,'invalidReturnedPlan':self.scope['coordinateRecovery']['originalProposal'],
                     'formatCorrectionOnly':True}
            purpose='source_detail_coordinate_format_repair_1'
        return self.engine.json_model(instruction,payload,refs,purpose)
