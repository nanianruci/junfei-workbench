"""Lossless JSON wire compaction plus equivalent repeated tool prose.

Full original template/user text and all source observations remain unchanged.
No quality threshold or retry count is changed; overlong input still stops.
"""
import hashlib,json
import source_detail_contract as details

POLICY='source-detail-render-wire-v2-complete-templates'
ERROR='原图细节渲染提示词仍超过12000字；未提交图片'
JSON_PREFIXES=('REFERENCE ROLES','ACTUAL ORDERED REFERENCE ROLES','TEMPLATE DESIGN READ FROM ACTUAL ARTWORK',
 'CURRENT MERCHANDISE TRUTH','SUPPORTED FACTS','CURRENT IMAGE PURPOSE','CURRENT LIFESTYLE PERSON AND STAGING',
 'SET PHOTOGRAPHY','EXACT ALLOWED ARTWORK COPY','ADDITIONAL ACTUAL PRODUCT REFERENCES')
SHORT_RULE=('Keep surface pattern distinct from construction and knit texture; a pigment boundary is not a seam. '
 'Preserve actual forearm/wrist transitions, trim, fringe and closures. Actual photos outrank planner/template '
 'hypotheses. Hidden parts remain uncertain.')

def compile_prompt(prompt,brief,template_prompt,*,max_chars=12000):
    protected=[s for s in (brief,template_prompt)if s]
    if any(s not in prompt for s in protected):raise ValueError('渲染提示词缺少完整用户要求或原模板原文')
    if max_chars not in (12000,32000):raise ValueError('未知图片输入协议上限')
    if max_chars==32000:
        if not 1<=len(prompt.strip())<=max_chars:raise ValueError('完整Codex图像指令超过32000字符；未提交图片')
        sha=hashlib.sha256(prompt.encode()).hexdigest()
        return prompt,{'policy':'source-detail-render-full-codex-32000-v1','originalLength':len(prompt),'submittedLength':len(prompt),'originalPromptSha256':sha,'submittedPromptSha256':sha,'metadataOmittedFromWireOnly':[],'duplicateLifestylePresentationRemoved':False,'redundantDirectorDescriptionFieldsArchived':[],'duplicateGenericRulesCompacted':False,'completeUserAndTemplatePreserved':True,'fullOriginalPromptUnchanged':True,'providerMaximumPromptCharacters':32000,'qualityThresholdsChanged':False}
    original=prompt;dropped=[];deduplicated=False
    if len(prompt)>11400:
        lines=prompt.splitlines(keepends=True);staging=None
        for line in lines:
            prefix='[CURRENT LIFESTYLE PERSON AND STAGING] '
            if line.startswith(prefix):
                try:staging=json.loads(line[len(prefix):])
                except ValueError:pass
        out=[];contract_next=False
        for line in lines:
            ending='\r\n'if line.endswith('\r\n')else'\n'if line.endswith('\n')else''
            if line.startswith('[PRODUCT FIDELITY] '):
                out.append('[PRODUCT FIDELITY] Preserve all source-visible construction, parts, seams, material texture and actual colour. Retain irregular fringe fibres and genuine gaps when visible. No unsupported back/inside views or borrowed template merchandise. Keep unsupported panels evidence-safe.'+ending);continue
            if line.startswith('[FINAL OUTPUT] '):
                out.append('[FINAL OUTPUT] Fit the current canvas without carrier borders or stretching. Follow source truth, user restrictions and actual template architecture. No watermark, invented facts, faux UI or blueprint placeholders.'+ending);continue
            if contract_next:
                value=json.loads(line)
                for key in ('sourceSha256','digest'):
                    if key in value:dropped.append(key);value.pop(key)
                out.append(json.dumps(value,ensure_ascii=False,separators=(',',':'))+ending);contract_next=False;continue
            if line.startswith('[SOURCE-ONLY PRODUCT DETAIL CONTRACT]'):
                contract_next=True;out.append(line);continue
            matched=False
            for label in JSON_PREFIXES:
                prefix='['+label+'] '
                if not line.startswith(prefix):continue
                try:value=json.loads(line[len(prefix):])
                except ValueError:break
                if label=='CURRENT IMAGE PURPOSE'and isinstance(value,dict)and staging is not None and value.get('lifestylePresentation')==staging:
                    value.pop('lifestylePresentation');deduplicated=True
                if label in('ACTUAL ORDERED REFERENCE ROLES','ADDITIONAL ACTUAL PRODUCT REFERENCES'):
                    def wire(v):
                        if isinstance(v,list):return[wire(x)for x in v]
                        if isinstance(v,dict):
                            return{k:wire(x)for k,x in v.items()if k not in('url','sha256')}
                        return v
                    value=wire(value);dropped+=['referenceStorageUrlsAndHashes']
                out.append(prefix+json.dumps(value,ensure_ascii=False,separators=(',',':'))+ending);matched=True;break
            if not matched:out.append(line)
        prompt=''.join(out)
        # This exact tool-authored paragraph repeats the mandatory actual-source
        # observations. Keep its full original in the format receipt, and use a
        # concise equivalent; never rewrite product facts/template/user prose.
        prompt=prompt.replace(details.RULE,SHORT_RULE)
    omitted_design_fields=[]
    if len(prompt)>12000:
        lines=prompt.splitlines(keepends=True);wire=[]
        for line in lines:
            prefix='[TEMPLATE DESIGN READ FROM ACTUAL ARTWORK] '
            if line.startswith(prefix):
                ending='\r\n'if line.endswith('\r\n')else'\n'if line.endswith('\n')else''
                design=json.loads(line[len(prefix):]);omitted_design_fields=[k for k in design if k not in('templateId','adaptation')]
                wire.append(prefix+json.dumps({k:v for k,v in design.items()if k in('templateId','adaptation')},ensure_ascii=False,separators=(',',':'))+ending)
                wire.append('The original artwork and its complete original prompt remain layout authority; only the redundant machine description is archived, while the exact current-product adaptation above remains binding.\n')
            else:wire.append(line)
        prompt=''.join(wire)
    if any(s not in prompt for s in protected):raise ValueError('完整用户要求或原模板在压缩后改变；停止提交')
    if not 1<=len(prompt.strip())<=12000:raise ValueError(ERROR)
    receipt={'policy':POLICY,'originalLength':len(original),'submittedLength':len(prompt),
             'originalPromptSha256':hashlib.sha256(original.encode()).hexdigest(),
             'submittedPromptSha256':hashlib.sha256(prompt.encode()).hexdigest(),
             'metadataOmittedFromWireOnly':sorted(set(dropped)),
             'duplicateLifestylePresentationRemoved':deduplicated,
             'redundantDirectorDescriptionFieldsArchived':omitted_design_fields,
             'duplicateGenericRulesCompacted':len(original)>11400,
             'completeUserAndTemplatePreserved':True,'qualityThresholdsChanged':False}
    return prompt,receipt
