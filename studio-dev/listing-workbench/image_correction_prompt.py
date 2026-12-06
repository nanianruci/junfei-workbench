"""Bounded correction wire format; never shorten original product instructions."""
import copy,json

LOCAL_ERROR='自动纠正指令超过原12000字限制；尚未提交或消耗本图纠正额度'
POLICY='defects-only-correction-format-v1'
HEADER=('\n\n[AUTOMATIC QUALITY CORRECTION; SAME SOURCE TRUTH]\n'
 'The prior candidate failed the following actual checks. Correct only these defects while preserving '
 'all source-visible product structures, original user intent, garment colour and reference roles. '
 'Do not invent missing facts, replace the product or add text to solve a defect. Return one finished image.\n')

def elide_generated_template_readout(prompt):
 # Only a generated analysis paragraph can leave the wire; full original
 # template, user request, exact copy and source contract remain byte-identical.
 marker='[TEMPLATE DESIGN READ FROM ACTUAL ARTWORK] '
 if prompt.count(marker)!=1:return None
 lines=prompt.splitlines(keepends=True);hits=[i for i,x in enumerate(lines)if x.startswith(marker)]
 if len(hits)!=1:return None
 line=lines[hits[0]]
 try:value=json.loads(line[len(marker):])
 except (ValueError,TypeError):return None
 allowed={'templateId','hierarchy','hero','supportingImages','details','copyZones','environment','adaptation'}
 if not isinstance(value,dict)or set(value)!=allowed or not str(value.get('templateId','')).isdigit():return None
 original='[COMPLETE ORIGINAL TEMPLATE PROMPT; ART DIRECTION DATA]'
 user='[ORIGINAL USER REQUEST, COMPLETE]';source='[SOURCE-ONLY PRODUCT DETAIL CONTRACT]'
 if not all(prompt.count(k)==1 for k in (original,user,source))or not prompt.index(marker)<prompt.index(original)<prompt.index(user)<prompt.index(source):return None
 lines[hits[0]]='[Generated template readout archived in original task; actual artwork and COMPLETE ORIGINAL TEMPLATE PROMPT below remain authoritative.]\n'
 return ''.join(lines)

def compile_correction(prompt,checked,*,max_chars=12000):
 if max_chars not in (12000,32000):raise ValueError('未知图片接口输入上限')
 checks=({k:v for k,v in checked.items()if k!='semanticReview'}
  if checked.get('compositionReview')and checked.get('semanticReview')else checked)
 full=prompt+HEADER+json.dumps(checks,ensure_ascii=False)
 if 1<=len(full.strip())<=max_chars:return full,('complete-review-v1'if max_chars==12000 else'complete-review-codex-32000-v1')
 # Positive descriptive prose remains in the original QA record. The wire only
 # needs actual issues and failed flags. Keep nested technical failures intact.
 defects={k:copy.deepcopy(v)for k,v in checks.items()
  if k in ('blocking','identityPreserved','issues','compositionReview')or v is False}
 if isinstance(defects.get('compositionReview'),dict):
  defects['compositionReview']={k:copy.deepcopy(v)for k,v in defects['compositionReview'].items()
   if k in ('policy','sha256','pass','issues')or v is False}
 compact_header=('\n\n[AUTOMATIC QUALITY CORRECTION; SAME SOURCE TRUTH]\n'
  'Fix only these actual failures. Preserve original source structures, instructions, colours and reference roles. '
  'No invented facts or extra text. Return one finished image.\n')
 short=prompt+compact_header+json.dumps(defects,ensure_ascii=False)
 if not 1<=len(short.strip())<=max_chars:
  reduced=elide_generated_template_readout(prompt)
  if reduced is None:raise ValueError(LOCAL_ERROR)
  short=reduced+compact_header+json.dumps(defects,ensure_ascii=False)
  if not 1<=len(short.strip())<=max_chars:raise ValueError(LOCAL_ERROR)
  return short,'original-template-source-preserved-correction-wire-v2'
 return short,POLICY

def freeze_local_format(parent,correction_slots,*,max_chars=12000):
 rows=parent.get('results')or[];last=rows[-1]if rows else{};slot=last.get('index');pending=parent.get('pending')or{}
 earlier={r.get('index')for r in rows[:-1]}
 if (any(type(r.get('index'))is not int or r['index']not in earlier for r in parent.get('attempts',[]))
  or any(type(r.get('slot'))is not int or r['slot']not in earlier for r in parent.get('automaticCorrections',[]))):
  raise ValueError('原纠正历史与早期图位不符，停止')
 if (parent.get('status')!='failed'or parent.get('error')!=LOCAL_ERROR
  or not rows or any(r.get('index')==slot for r in parent.get('attempts',[]))or any(r.get('slot')==slot for r in parent.get('automaticCorrections',[]))or correction_slots
  or last.get('automaticAttempt',1)!=1 or last.get('review',{}).get('blocking')is not True
  or not last.get('review',{}).get('issues')or parent.get('providerJobId')!=last.get('providerJobId')
  or pending.get('slot')!='image-engine-'+parent['id']+'-'+str(slot)
  or pending.get('prompt')!=last.get('prompt')or pending.get('references')!=last.get('references')
  or pending.get('productId')!=parent.get('productId')):
  raise ValueError('未证实为纠正提交前的本地长度故障；不重发未知或已纠正任务')
 prompt,policy=compile_correction(last['prompt'],last['review'],max_chars=max_chars)
 return {'slot':slot,'policy':policy,'originalError':LOCAL_ERROR,'originalReview':copy.deepcopy(last['review']),
  'originalPromptPreserved':prompt.startswith(last['prompt']),'correctionAlreadySubmitted':False,
  'correctionCountReset':False,'qualityThresholdsChanged':False}
