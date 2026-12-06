"""Resume an SDK dispatch stop only after its exact original task was repaired.

This changes dispatch state, never image QA or a user stop. All original IDs,
requests, counters and the full old stopped record are retained.
"""
import argparse,copy,hashlib,json,os,shutil,urllib.request
from datetime import datetime,timezone
from pathlib import Path


def repaired_stop(state,tasks,controller,batch_control):
    stopped=state.get('stopped')or{}
    if (stopped.get('cause')!='nonpassing_native_task'or batch_control.get('action')=='stop'
        or not controller.get('enabled')or controller.get('schedulerEnabled')is not False
        or controller.get('storeOperationHold',{}).get('enabled')or state.get('accountId')!=1):
        raise ValueError('不是已授权的已知自动失败停点，或用户控制仍停止')
    index=stopped['job']-1
    if state['jobs'][index].get('taskId')!=stopped['taskId']:raise ValueError('自动停点与原任务不符')
    for job in state['jobs']:
        tid=job.get('taskId')
        if not tid:
            if job.get('submitState')or job.get('payload'):raise ValueError('未完成提交意图须先对账')
            continue
        task=tasks[tid]
        if (task.get('id')!=tid or task.get('requestId')!=job['requestId']
            or task.get('request')!=job['task'].get('request')or task.get('pending')
            or task.get('productId')!=controller.get('currentProductId')
            or task.get('status')!='completed'or len(task.get('results',[]))!=1):
            raise ValueError('原任务未真实完成或原请求变化')
        row=task['results'][0];review=row.get('review')or{}
        if (not row.get('image')or review.get('blocking')is not False or review.get('identityPreserved')is not True
            or review.get('issues')or row.get('compositionReview',{}).get('pass')is not True):
            raise ValueError('原图实际复核未通过')
    new=copy.deepcopy(state)
    new.setdefault('stopHistory',[]).append({'stopped':copy.deepcopy(stopped),
        'resumedAt':datetime.now(timezone.utc).isoformat(),'reason':'same_original_task_completed_with_actual_QA',
        'resolvedTaskId':stopped['taskId'],'resolvedTaskDigest':hashlib.sha256(json.dumps(tasks[stopped['taskId']],sort_keys=True).encode()).hexdigest()})
    new.pop('stopped')
    for job in new['jobs']:
        if job.get('taskId'):job['task']=copy.deepcopy(tasks[job['taskId']])
    return new


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--descriptor',type=Path,required=True)
    args=parser.parse_args();root=Path(__file__).resolve().parents[2];path=args.descriptor.resolve()
    if not path.is_relative_to(root/'artifacts'):raise ValueError('必须使用当前工作区原任务目录')
    state=json.loads(path.read_text('utf8'));control=root/'artifacts/junfei-pilot-20261121/example-data/continuous-production-controller.json'
    controller=json.loads(control.read_text('utf-8-sig'));stop=path.parent/'batch-control.json'
    batch_control=json.loads(stop.read_text('utf8'))if stop.exists()else{}
    if state['base']!='http://127.0.0.1:18765':raise ValueError('非原本机服务')
    def get(endpoint):
        req=urllib.request.Request(state['base']+endpoint,headers={'X-Workspace-Account':'1'})
        with urllib.request.urlopen(req,timeout=60)as response:return json.load(response)
    if get('/api/auth/status')['user']['id']!=1:raise ValueError('当前真实账号不符')
    tasks={j['taskId']:get('/api/image-engine/task?id='+j['taskId'])['task']for j in state['jobs']if j.get('taskId')}
    new=repaired_stop(state,tasks,controller,batch_control)
    if path.read_text('utf8')!=json.dumps(state,ensure_ascii=False,indent=2):
        # Preserve arbitrary original formatting while still detecting concurrent writes.
        if json.loads(path.read_text('utf8'))!=state:raise ValueError('原描述文件正在变化')
    shutil.copy2(path,path.with_suffix('.json.previous'))
    temporary=path.with_suffix('.json.tmp');temporary.write_text(json.dumps(new,ensure_ascii=False,indent=2),'utf8');os.replace(temporary,path)
    print(json.dumps({'status':'original_auto_stop_resolved','taskId':state['stopped']['taskId'],'originalStopPreserved':True,'schedulerEnabled':False}))


if __name__=='__main__':main()
