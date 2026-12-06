"""Resume a known unsent automatic retry, not a new image or a new retry quota."""
import copy,time
from contextlib import closing
from image_engine_suite_revision import digest
POLICY='same-task-unsent-automatic-correction-input-v1'

def freeze(task,engine,journal_rows):
 import image_correction_prompt as correction,image_input_contract,image_provider
 contract=image_input_contract.current()
 if contract['maxPromptCharacters']!=32000:raise ValueError('当前模型不满足已验证Codex图像输入规范')
 proof=correction.freeze_local_format(task,journal_rows,max_chars=contract['maxPromptCharacters'])
 row=task['results'][-1];slot=row['index'];provider=image_provider.poll({'id':row['providerJobId']})
 if (provider.get('status')!='completed'or provider.get('productId')!=task['productId']
  or provider.get('slot')!='image-engine-'+task['id']+'-'+str(slot)):
  raise ValueError('原首次成图提供方未完成或不属于原商品图位，不重放')
 # Provider raw output, cached copy and final-size delivery have distinct URLs.
 # Use the formal gallery's exact original-output ledger and byte-hash check.
 import image_engine_gallery
 image_engine_gallery.provider_checked(row,{row['providerJobId']:provider})
 if(task.get('localAutomaticCorrectionFormatRecovery')or slot>=task['request']['count']or len(task['plan']['shots'])!=task['request']['count']
   or [r.get('index')for r in task['results']]!=list(range(slot+1))):raise ValueError('原图位或纠正格式已有接续，不增加次数')
 for kept in task['results'][:-1]:
  if kept.get('review',{}).get('blocking')is not False or kept.get('compositionReview',{}).get('pass')is not True:raise ValueError('早期图位尚未独立过检，不借接续替换')
 engine.require_codex();engine.assert_assets(task)
 if engine.asset(row['image'])[1]!=row['compositionReview']['sha256']:raise ValueError('原失败成图像素已变化')
 directive='';card=copy.deepcopy(row['shot'])
 codes={x.get('code')for x in row.get('compositionReview',{}).get('issues',[])}
 if codes=={'GARMENT_TOO_SMALL'}and card.get('apparelKind')=='ins':
  from image_engine_composition_recovery import correction_directive
  directive='\n'+correction_directive();card['scene']+=directive;card['camera']+=directive
  if card.get('lifestylePresentation'):card['lifestylePresentation']['framing']='Closer head-to-upper-thigh view with the complete prominent cardigan; original full-length framing superseded by the actual unchanged garment-area gate.'
 compiled,policy=correction.compile_correction(row['prompt']+directive,row['review'],max_chars=32000)
 return {**proof,'version':POLICY,'slot':slot,'originalTaskDigest':digest(task),'priorResultsDigest':digest(task['results']),
  'priorAttemptsDigest':digest(task.get('attempts',[])),'priorCorrectionsDigest':digest(task.get('automaticCorrections',[])),
  'failedImageSha256':engine.asset(row['image'])[1],'originalPromptSha256':__import__('hashlib').sha256(row['prompt'].encode()).hexdigest(),
  'correctionCompiledPrompt':compiled,'correctionPolicy':policy,'framingDirective':directive,'correctedShot':card,
  'providerInputContract':contract,'originalFailureAndCountsPreserved':True,'newSourceAnalyses':0,'newSuitePlanningCalls':0}

def resume(data,product,engine):
 import image_provider
 if set(data)!={'productId','continueAutomaticCorrectionFormat'}or data['productId']!=product['id']:raise ValueError('纠正格式接续须绑定原任务')
 task=engine.get(data['continueAutomaticCorrectionFormat'])
 if task.get('productId')!=product['id']:raise ValueError('任务不属于本商品')
 if task.get('localAutomaticCorrectionFormatRecovery'):return task
 slot=task.get('results',[{}])[-1].get('index');key='image-engine-'+task['id']+'-'+str(slot)+'-automatic-quality-correction-1'
 with closing(image_provider.storage())as conn:rows=conn.execute('SELECT id FROM submission_attempts WHERE slot=?',(key,)).fetchall()
 scope=freeze(task,engine,rows);task['localAutomaticCorrectionFormatRecovery']=scope
 task.setdefault('priorExecutionErrors',[]).append({'error':task['error'],'status':task['status'],'at':time.time(),'pending':copy.deepcopy(task.get('pending')),'sameTaskCorrectionFormatOnly':True})
 task.update(status='queued',error=None);engine.save(task);engine.launch(task['id']);return engine.get(task['id'])

def execute_slot(task,shot,engine):
 import image_fidelity,image_correction_prompt as correction,image_input_contract
 scope=task['localAutomaticCorrectionFormatRecovery'];slot=scope['slot']
 if(scope.get('executionStarted')or digest(task['results'])!=scope['priorResultsDigest']
  or digest(task.get('attempts',[]))!=scope['priorAttemptsDigest']or digest(task.get('automaticCorrections',[]))!=scope['priorCorrectionsDigest']):raise ValueError('原纠正已开始或前序结果改变，仅对账')
 row=task['results'][-1]
 if row['index']!=slot or engine.asset(row['image'])[1]!=scope['failedImageSha256']:raise ValueError('原失败图位像素改变')
 prompt=row['prompt']+scope['framingDirective'];compiled,_=correction.compile_correction(prompt,row['review'],max_chars=image_input_contract.current()['maxPromptCharacters'])
 if compiled!=scope['correctionCompiledPrompt']:raise ValueError('纠正完整输入与冻结意图不同')
 source=task['request']['references'][shot['sourceIndex']];fidelity=None
 if task['request'].get('fidelityPolicy'):
  truth,_=engine.asset(source);mask,receipt=image_fidelity.selection(truth,task['request']['fidelityPolicy']['garmentKind']);fidelity=(truth,mask,receipt)
 scope['executionStarted']=True;task['plan']['shots'][slot]=copy.deepcopy(scope['correctedShot']);engine.save(task)
 engine.automatic_image_correction(task,row,prompt,row['references'],source,fidelity_source=fidelity,corrected_shot=scope['correctedShot']);engine.save(task)
