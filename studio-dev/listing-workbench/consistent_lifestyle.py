"""Selected model identity across distinct original template lifestyle images."""
import itertools
from lifestyle_variety import validate_plan

DIRECTOR_RULE = '''CURRENT SAME-MODEL ORIGINAL-TEMPLATE CONTRACT. Every ins shot uses its assigned officialTemplate. Preserve that actual artwork's distinctive scene, grouping, photo and typography hierarchy. Product truth overrides template merchandise or example claims. The SELECTED modelReference is identity truth for every identifiable person, including supporting panels: keep that adult person's face, hairstyle, hair colour and build throughout. The supplier wearer establishes product construction only. Template example people establish layout only. Return templateDesign and lifestylePresentation for every ins, with six strings settingFamily, modelAppearance, pose, framing, composition, styling. Different images use different setting families and meaningful pose AND framing/composition changes. The actual selected woman stays the same. No second person, no alternate haircut, no collage of different women. Product fills the artwork with credible fine ribs, real placket and narrow sleeve finishes. Preserve each assigned original template design; do not reduce it to a generic source crop.'''


def review_set(task, model):
    shots = validate_plan(task['plan'], same_model=True)
    indices = [s['index'] for s in shots]
    results = {r['index']:r for r in task['results']}
    if any(results[i].get('review',{}).get('blocking') is not False for i in indices):
        return {'blocking':True,'issues':['单图未过检'],'pairs':[]}
    pairs = list(itertools.combinations(indices, 2))
    req = task['request']
    selected = req['apparelSuite']['consistency']['modelReference']['url']
    review = model('Compare the actual finished artworks and selected model portrait. First images are actual garment source photographs, followed by the SELECTED model portrait, then finished artworks. Supplier wearer and template example faces are not the selected identity. Every identifiable wearer in all finished artworks must be the same selected adult person. Independently inspect ALL source-visible identity features: face when actually visible in the selected reference, hairstyle and colour, body build, skin and distinctive markings. If the actual selected reference itself crops out the face, do not demand or invent unseen facial features or fail solely because that same source crop is retained. Still reject any mismatched visible identity or genuinely insufficient visible identity evidence, and explain the actual visible discrepancy. Do not claim an unseen face was verified. For each image pair verify same source-visible model identity, distinct scene family, and meaningfully distinct pose/framing/composition presentation. Different labels cannot prove difference. Keep product fidelity blocking. Return {blocking:bool,issues:[str],warnings:[str],pairs:[{left:int,right:int,modelSame:bool,sceneDistinct:bool,presentationDistinct:bool,evidence:str}]}. Return each required pair exactly once.' + (__import__('commercial_image_review').RULE if __import__('commercial_image_review').policy(task) else ''),
        {'sourceViewCount':len(req['references']),'imageSlots':indices,'pairs':pairs},
        req['references']+[selected]+[results[i]['image'] for i in indices], 'same_model_lifestyle_set_review')
    if type(review.get('blocking')) is not bool or not isinstance(review.get('issues'),list):
        raise ValueError('同模特整组检查没有明确结论')
    actual = review.get('pairs',[])
    if len(actual)!=len(pairs) or {(r.get('left'),r.get('right')) for r in actual}!=set(pairs):
        raise ValueError('同模特检查缺少实际图对')
    for row in actual:
        if any(type(row.get(k)) is not bool for k in ('modelSame','sceneDistinct','presentationDistinct')) or not row.get('evidence'):
            raise ValueError('同模特逐对检查不完整')
        if any(row[k] is not True for k in ('modelSame','sceneDistinct','presentationDistinct')):
            review['issues'].append(row['evidence'])
    review['blocking'] = review['blocking'] or bool(review['issues'])
    review.update(policy='same-model-distinct-scenes-v1',humanReviewed=False)
    return review
