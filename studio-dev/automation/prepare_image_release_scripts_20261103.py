"""Derive reviewed lifecycle scripts with distinct evidence destinations."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
scripts=Path('C:/Users/ExampleUser00/ego/amazon-agent-20261103')
for old,new in [('save-predeploy-state.mjs','image-size-predeploy.mjs'),
                ('postdeploy-and-erp-readonly.mjs','image-size-postdeploy.mjs')]:
    text=(scripts/old).read_text(encoding='utf-8').replace('source-default-','erp-image-size-')
    (scripts/new).write_text(text,encoding='utf-8')
text=(root/'automation/switch_source_default_release_20261103.py').read_text(encoding='utf-8')
text=text.replace('source-default','erp-image-size')
text=text.replace('20261102-library-package-bridge','20261103-source-default')
text=text.replace("'agentCenterApiSourcing':88", "'generatedGalleryAgentCenterApi':82")
(root/'automation/switch_erp_image_size_release_20261103.py').write_text(text,encoding='utf-8')
