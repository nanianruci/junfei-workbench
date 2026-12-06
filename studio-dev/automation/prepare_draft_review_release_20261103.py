from pathlib import Path
root=Path(__file__).resolve().parents[1]
scripts=Path('C:/Users/ExampleUser00/ego/amazon-agent-20261103')
for old,new in [('save-predeploy-state.mjs','draft-review-predeploy.mjs'),
                ('postdeploy-and-erp-readonly.mjs','draft-review-postdeploy.mjs')]:
    text=(scripts/old).read_text(encoding='utf-8').replace('source-default-','agent-draft-review-')
    (scripts/new).write_text(text,encoding='utf-8')
text=(root/'automation/switch_erp_image_size_release_20261103.py').read_text(encoding='utf-8')
text=text.replace('20261103-erp-image-size','20261103-agent-draft-review')
text=text.replace('erp-image-size-','agent-draft-review-')
text=text.replace('20261103-source-default','20261103-erp-image-size')
text=text.replace("'generatedGalleryAgentCenterApi':82", "'reviewGalleryAgentCenterApiLibrary':93")
(root/'automation/switch_agent_draft_review_release_20261103.py').write_text(text,encoding='utf-8')
smoke=(root/'automation/smoke_erp_image_size_release_20261103.py').read_text(encoding='utf-8')
smoke=smoke.replace('20261103-erp-image-size','20261103-agent-draft-review')
(root/'automation/smoke_agent_draft_review_release_20261103.py').write_text(smoke,encoding='utf-8')
