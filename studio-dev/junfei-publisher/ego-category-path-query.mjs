// One native lookup for a verified taxonomy leaf. Exact full-path selection remains mandatory.
export async function queryVerifiedCategoryPath({path,draftId,record,candidates,lookup,persist,samePath,restoreView=false}){
 if(!path||!path.includes('>')||!draftId)throw Error('已核实分类完整路径缺失');
 const leaf=path.split('>').at(-1).trim();if(!leaf||leaf.length>75)throw Error('已核实分类叶节点无法安全查询');
 if(candidates.filter(c=>samePath(c.text,path)).length===1)return candidates;
 const key=JSON.stringify({version:1,draftId:String(draftId),path,query:leaf});
 let saved=record.categoryPathQuery;
 if(saved){
  if(saved.key!==key||saved.status!=='completed'||!Array.isArray(saved.candidates))throw Error('原分类叶节点查询待对账或输入已变化，不能重发');
  if(!restoreView)return structuredClone(saved.candidates);
  if(saved.viewRestorations?.at(-1)?.status==='lookup_unknown')throw Error('原分类视图恢复待核对，不重发');
  const view={status:'lookup_unknown',at:new Date().toISOString()};(saved.viewRestorations??=[]).push(view);await persist();
  const current=await lookup(leaf);
  if(!Array.isArray(current)||current.some(c=>typeof c?.text!=='string'||!Number.isInteger(c.index)))throw Error('ERP分类视图候选无效');
  view.status='completed';view.candidates=structuredClone(current);view.finishedAt=new Date().toISOString();await persist();return current;
 }
 saved=record.categoryPathQuery={key,status:'lookup_unknown',path,query:leaf,draftId:String(draftId),startedAt:new Date().toISOString()};await persist();
 const result=await lookup(leaf);
 if(!Array.isArray(result)||result.some(c=>typeof c?.text!=='string'||!Number.isInteger(c.index)))throw Error('ERP分类查询未返回完整候选');
 saved.candidates=structuredClone(result);saved.status='completed';saved.finishedAt=new Date().toISOString();await persist();
 return result;
}
