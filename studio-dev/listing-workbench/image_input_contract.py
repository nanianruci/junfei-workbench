"""Documented image-input limits; no image-quality or account-policy changes."""
POLICY='codex-tools-gpt-image-input-v1'
DOCUMENTATION='https://developers.openai.com/api/reference/python/resources/images/methods/edit'
def limits(selected,model,config):
 own=(selected=='openai'and config.get('baseUrl')=='http://127.0.0.1:8787/v1'
  and isinstance(model,str)and(model.startswith('gpt-image-')or model=='chatgpt-image-latest')
  and model in config.get('models',[])and config.get('protocol','edits')in('edits','generations'))
 return {'policy':POLICY if own else 'legacy-image-input-v1','maxPromptCharacters':32000 if own else 12000,
         'maxReferences':16 if own else 4,'documentation':DOCUMENTATION if own else None}
def current():
 import image_provider,openai_image_provider
 c=openai_image_provider.public();return limits(image_provider.active_provider(),c['model'],c)
