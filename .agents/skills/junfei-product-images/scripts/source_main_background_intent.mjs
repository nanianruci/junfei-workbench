export const SOURCE_FOREGROUND_WHITE='source-foreground-to-white-v1';
export function sourceMainBackgroundIntent(input){
 if(input.sourceMainBackgroundPolicy===undefined)return null;
 if(input.sourceMainBackgroundPolicy!==SOURCE_FOREGROUND_WHITE)throw Error('未知原片白底策略');
 const conflict=['maskFile','sourceLayerOverrides','sourceMainRecovery','sourceMainContextRecovery','sourceMainSelectionRecovery','sourceMainPlanContextRecovery','automaticMainFramingRecovery','authorizedExtraCorrection','confirmedSourceAnalysisRetry','reusePlateTaskId','reuseGeneratedTaskId'];
 if((input.mode??'suite')!=='suite'||input.preserveSourcePixels===true||input.apparelSuite?.counts?.white!==1||conflict.some(k=>input[k]!==undefined))throw Error('自动原片白底仅用于新服装白底位，不能混用手工蒙版、旧任务或其他恢复');
 if(input.reusePlanTaskId!==undefined&&!/^[a-f0-9]{32}$/.test(input.reusePlanTaskId))throw Error('原策划编号无效；后端另核实完整尺码格式失败、相同输入及原图分析');
 return SOURCE_FOREGROUND_WHITE;
}
