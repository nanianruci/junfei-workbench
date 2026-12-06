"""Accept separately photographed colour mains; never recolours or generates."""
import source_detail_contract as details

VERSION='native-colour-source-white-v1'

def verify(task,result,product,colour,groups,engine,source_hash):
    req=task.get('request')or{};suite=req.get('apparelSuite')or{};counts=suite.get('counts')or{}
    refs=req.get('references')or[];hashes=req.get('referenceSha256')or[]
    if (task.get('productId')!=product['id']or task.get('status')!='completed'
        or req.get('mode')!='suite'or req.get('count')!=1 or req.get('generatedColourVariant')
        or req.get('preserveSourcePixels')or req.get('sourceDetailPolicy')!=details.POLICY
        or type(counts.get('white'))is not int or counts.get('white')!=1 or any(value for key,value in counts.items()if key!='white')
        or len(task.get('results')or[])!=1 or result.get('index')!=0
        or result.get('shot',{}).get('apparelKind')!='white'
        or [s.get('apparelKind')for s in (task.get('plan')or{}).get('shots',[])]!=['white']
        or not refs or len(refs)!=len(hashes)):
        raise ValueError('独立颜色主图须为对应真实原片制作的完整原生白底单图任务')
    allowed=source_hash(product,colour,groups)
    if hashes[0]not in allowed or engine.asset(refs[0])[1]!=hashes[0]:
        raise ValueError('独立主图原片不属于当前真实颜色或文件已变更')
    details.assert_contract(task.get('sourceDetailContract'),hashes)
    if any(result.get('review',{}).get(k)is not True for k in details.FLAGS):
        raise ValueError('独立主图的真实颜色、结构或图案检查未通过')
    proof={'version':VERSION,'sourceSha256':hashes[0],'sourceReference':refs[0],
            'colourKey':colour,'sourceDetailContractSha256':task['sourceDetailContract']['digest']}
    if req.get('referenceGeneratedMain'):
        from reference_generated_main import verify
        proof.update(verify(req,result,colour))
    if task.get('userConfirmedNoImageRetry'):
        proof['userNoImageReplacement']=__import__('user_no_image_retry').verify(task,result,product,engine)
    return proof
