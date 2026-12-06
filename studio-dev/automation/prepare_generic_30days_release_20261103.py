from pathlib import Path
root=Path(__file__).resolve().parents[1]
text=(root/'automation/switch_patent_policy_release_20261103.py').read_text(encoding='utf-8')
text=text.replace('20261103-patent-policy','20261103-generic-30days').replace('20261103-dimension-match','20261103-patent-policy').replace('patent-policy-deployment','generic-30days-deployment')
text=text.replace("'selectionAgentCenterApi':90,'pipeline':22,'bundledGlobalPatentDecision':'passed'", "'selectionAgentCenterApi':92,'pipeline':24,'bundledGenericThirtyDayDecision':'passed'")
(root/'automation/switch_generic_30days_release_20261103.py').write_text(text,encoding='utf-8')
