"""Apply the existing byte-bound composition gate during new-tool image review."""
import copy,hashlib
from source_detail_contract import POLICY

def attach(task,result):
    if __import__('commercial_image_review').policy(task):
        return __import__('commercial_image_review').attach(task,result)
    req=task['request'];variant=req.get('generatedColourVariant')or{}
    if req.get('sourceDetailPolicy')!=POLICY and variant.get('version')not in('source-grounded-colour-variant-v3','source-grounded-target-witness-v4','target-primary-colour-variant-v1'):return
    import image_provider,image_composition
    kind=result.get('shot',{}).get('apparelKind')or variant.get('slotKind')
    role='main'if kind=='white'else'size_chart'if kind=='size'else'detail'if kind=='seller'else'supporting'
    raw=image_provider.local_image(result['image'])
    report=image_composition.inspect(raw,role=role,garment_kind=req.get('compositionGarmentKind')or(req.get('fidelityPolicy')or{}).get('garmentKind'),**({'native_input':True}if role=='main'and req.get('nativeMainMeasurementPolicy')=='original-parser-input-v1'else{}))
    if type(report.get('pass'))is not bool or report.get('sha256')!=hashlib.sha256(raw).hexdigest():raise ValueError('构图门禁未绑定实际成图字节')
    result['compositionReview']=copy.deepcopy(report)
    if not report['pass']:
        checked=result['review'];prior=copy.deepcopy(checked)
        checked.update(blocking=True,semanticReview=prior,compositionReview=copy.deepcopy(report))
        checked.setdefault('issues',[]).extend('Technical composition gate: '+e['message']for e in report['issues'])
