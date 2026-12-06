"""Explicit, artifact-bound user release; original model verdicts stay intact."""
import copy,hashlib,json,re

VERSION='user-directed-image-quality-release-v1'


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def enforce_account(selection,account_id):
    if not isinstance(selection,dict):return
    value=selection.get('qualityAcceptance')
    if value is None:return
    if not isinstance(value,dict)or not isinstance(value.get('authorization'),dict)or value['authorization'].get('accountId')!=account_id:
        raise ValueError('图片放行指令与当前登录账号不匹配')


class Acceptance:
    def __init__(self,value,product_id):
        self.value=copy.deepcopy(value);self.rows={};self.used=set()
        if value is None:return
        if (not isinstance(value,dict)or set(value)!={'version','productId','authorization','artifacts'}
            or value['version']!=VERSION or value['productId']!=product_id):raise ValueError('图片放宽验收须绑定当前商品及明确版本')
        a=value['authorization']
        if (not isinstance(a,dict)or set(a)!={'source','statement','date','accountId','acceptKnownImageDefects'}
            or a['source']!='user_message' or not isinstance(a['statement'],str)or not 5<=len(a['statement'])<=2000
            or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',str(a['date']))
            or type(a['accountId'])is not int or a['accountId']<=0 or a['acceptKnownImageDefects']is not True):
            raise ValueError('缺少用户对已知图片缺陷的明确放行指令')
        if not isinstance(value['artifacts'],list)or not 1<=len(value['artifacts'])<=42:raise ValueError('图片放行缺少具体图位')
        for row in value['artifacts']:
            if (not isinstance(row,dict)or set(row)!={'taskId','resultIndex','imageSha256','reviewDigest','acknowledgedIssues'}
                or not isinstance(row['taskId'],str)or type(row['resultIndex'])is not int
                or any(not re.fullmatch('[a-f0-9]{64}',str(row[k]))for k in('imageSha256','reviewDigest'))
                or not isinstance(row['acknowledgedIssues'],list)
                or any(not isinstance(s,str)for s in row['acknowledgedIssues'])):raise ValueError('图片放行记录必须包含真实文件、质检摘要及已知问题')
            key=(row['taskId'],row['resultIndex'])
            if key in self.rows:raise ValueError('图片放行图位重复')
            self.rows[key]=row

    def verify(self,task,result,image_sha):
        key=(task['id'],result['index']);row=self.rows.get(key)
        if row is None:return None
        # A quality exception is not a recovery of a missing/unknown submission.
        if task.get('status')not in('completed','needs_revision')or task.get('pending'):
            raise ValueError('未知或未完成任务不能通过放宽图片验收交付')
        review=result.get('review')or{}
        if (result.get('aspectValid')is not True or type(review.get('blocking'))is not bool
            or not isinstance(review.get('issues'),list)):
            raise ValueError('原图比例或质检记录不完整，不能放行')
        if row['imageSha256']!=image_sha or row['reviewDigest']!=digest(review)or row['acknowledgedIssues']!=review['issues']:
            raise ValueError('成图或原质检已变化，原放行指令不再适用')
        self.used.add(key)
        return {'mode':VERSION,'authority':'user_message','originalReviewDigest':row['reviewDigest'],
            'imageSha256':image_sha,'acknowledgedIssues':copy.deepcopy(row['acknowledgedIssues']),
            'modelVerdictOverwritten':False,'humanReviewed':False}

    def complete(self):
        if set(self.rows)!=self.used:raise ValueError('图片放行包含未采用或不匹配的图位')
