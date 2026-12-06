import crypto from 'node:crypto';
const VERSIONS={sourceMainRecovery:'verified-source-pixel-main-v1',sourceMainContextRecovery:'original-source-main-context-v1',sourceMainSelectionRecovery:'original-source-main-one-selection-correction-v1',sourceMainPlanContextRecovery:'source-main-shot-context-recovery-v1'};
export function sourceMainIntent(input,parent,sourceSha){
 const keys=Object.keys(VERSIONS).filter(k=>input[k]!==undefined);if(!keys.length)return null;
 if(keys.length!==1||['authorizedExtraCorrection','automaticMainFramingRecovery','confirmedSourceAnalysisRetry','reusePlateTaskId','reusePlanTaskId','reuseGeneratedTaskId','maskFile'].some(k=>input[k]!==undefined))throw Error('原片主图接续不能混用生图、其他恢复或手绘蒙版参数');
 const key=keys[0],scope=input[key];
 if(!scope||typeof scope!=='object'||Array.isArray(scope)||Object.keys(scope).length!==1||typeof scope.sourceTaskId!=='string'||scope.sourceTaskId!==parent.id)throw Error('原片主图原任务参数无效');
 if(parent.productId!==input.productId||!/^[a-f0-9]{64}$/.test(sourceSha)||parent.request?.referenceSha256?.[0]!==sourceSha)throw Error('原片主图原商品、原图SHA与父任务不符');
 const anchor=key==='sourceMainRecovery'?sourceSha:parent.id;
 return {payload:{productId:input.productId,[key]:scope},requestId:crypto.createHash('sha256').update(VERSIONS[key]+':'+input.productId+':'+anchor).digest('hex')};
}
