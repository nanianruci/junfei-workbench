"""Decode complete source-pixel review points without changing raw receipts.

Plans remain strictly normalized. Only an independent review whose complete
point set is unambiguously integer source pixels can be mechanically decoded.
No points are supplied, moved, clamped or accepted as garment approval here.
"""
import copy
import hashlib,json
from pathlib import Path
VERSION='source-review-pixel-coordinate-adapter-v1'


def decode(review,size):
    if not review:return review,{'version':VERSION,'applied':False}
    rows=[v for key in ('leaks','misses')for v in review.get(key,[])]
    points=[v.get('point')for v in rows]
    if not points:return review,{'version':VERSION,'applied':False}
    def normalized(p):return isinstance(p,list)and len(p)==2 and all(type(v)in(int,float)and 0<=v<=1 for v in p)
    if all(normalized(p)for p in points):return review,{'version':VERSION,'applied':False}
    if any(not isinstance(p,list)or len(p)!=2 or any(type(v)is not int or not 0<=v<size[i]for i,v in enumerate(p))or max(p)<=1 for p in points):
        raise ValueError('独立复核坐标单位混合、含糊或超出原片，不推测修复')
    value=copy.deepcopy(review)
    for key in ('leaks','misses'):
        for row in value.get(key,[]):row['point']=[row['point'][i]/(size[i]-1)for i in range(2)]
    return value,{'version':VERSION,'applied':True,'inputUnits':'integer_original_source_pixels','outputUnits':'normalized_original_source',
        'sourceSize':list(size),'originalPoints':points,'rawReceiptUnchanged':True,'newCoordinatesAdded':0,'certifiesSelection':False}


def known_failure(receipt):
    rows=receipt.get('attempts')or[]
    if not(receipt.get('state')=='rejected'and receipt.get('accepted')is False and receipt.get('verified')is False
        and len(rows)==2 and rows[0].get('quality',{}).get('accepted')is True
        and rows[0].get('independentReview',{}).get('accepted')is False and rows[0].get('plan')
        and rows[1].get('error')=='视觉选点须为0–1归一化坐标'and rows[1].get('plan')
        and not rows[1].get('compiled')and not rows[1].get('quality')and not rows[1].get('independentReview')):return False
    try:return decode(rows[0]['independentReview'],receipt['sourceSize'])[1]['applied']
    except (ValueError,KeyError,TypeError):return False


def path_retry_origin(receipt):
    prior=receipt.get('resumedLocalFailure')or{}
    if (receipt.get('state')!='rejected'or prior.get('reason')!='known_review_pixel_coordinate_format'
        or receipt.get('error')!='本地接续的首次规划意图变化，未重复调用模型'):return None
    path=Path(prior['previousReceiptPath']);raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=prior['previousReceiptSha256']:raise ValueError('原坐标失败备份摘要变化')
    original=json.loads(raw)
    if not known_failure(original):return None
    rows=receipt.get('attempts')or[]
    if len(rows)!=2 or rows[1].get('state')!='planning'or rows[1].get('plan')or rows[0].get('quality')!=original['attempts'][0]['quality']:return None
    if rows[0].get('independentReview',{}).get('accepted')is not False:return None
    return original['runPath']


def path_only_alias(old,new):
    """Only rebind an identical candidate PNG's diagnostic filesystem path."""
    a,b=copy.deepcopy(old),copy.deepcopy(new)
    try:
        ca=a['context']['internalConservation'];cb=b['context']['internalConservation']
        pa,pb=Path(ca.pop('newCandidateMaskPath')),Path(cb.pop('newCandidateMaskPath'))
        if a!=b or pa.name!='new-mask.png'or pb.name!='new-mask.png':return False
        ra,rb=pa.read_bytes(),pb.read_bytes()
        return ra==rb and hashlib.sha256(ra).hexdigest()==ca['newCandidatePngSha256']
    except (KeyError,OSError,TypeError):return False
