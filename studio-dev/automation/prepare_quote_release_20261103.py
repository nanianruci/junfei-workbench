from pathlib import Path
root=Path(__file__).resolve().parents[1]
scripts=Path('C:/Users/ExampleUser00/ego/amazon-agent-20261103')
for old,new in [('save-predeploy-state.mjs','quote-pricing-predeploy.mjs'),('postdeploy-and-erp-readonly.mjs','quote-pricing-postdeploy.mjs')]:
    text=(scripts/old).read_text(encoding='utf-8').replace('source-default-','quote-pricing-')
    if 'postdeploy' in new:
        text=text.replace('const checks={','const checks={uiQuotePanel:(await p.fetch("/agent-center.js")).body.includes("function agentPricingPanel"),')
    (scripts/new).write_text(text,encoding='utf-8')
text=(root/'automation/switch_source_default_release_20261103.py').read_text(encoding='utf-8')
text=text.replace('source-default','quote-pricing').replace('20261102-library-package-bridge','20261103-agent-draft-review-owner')
text=text.replace("'agentCenterApiSourcing':88", "'quoteReviewAgentCenterApiLibrary':100,'nodePricing':6")
(root/'automation/switch_quote_pricing_release_20261103.py').write_text(text,encoding='utf-8')
