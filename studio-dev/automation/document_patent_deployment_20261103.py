from pathlib import Path

root = Path(__file__).resolve().parents[1]
path = root/'listing-workbench/AGENT-CENTER.md'
text = '''2026-11-03 当前已部署：D:/AmazonAgentReleases/20261103-patent-policy/AmazonAgent/AmazonAgent.exe，桌面快捷方式已切换。外观专利规则适用于以后所有产品：选品时实际检索，未发现整体外观明显相似的有效专利就继续；图样不可得不单独阻断，结论记录为“本次检索未发现明显相似专利”，不宣称法律上不存在专利。22项流水线、90项选品/任务中心/API、包内规则及隔离EXE七图导出/定价/账号隔离检查通过。9库备份，资料、任务、生图与刊登回执切换前后一致；部署证据automation/data/patent-policy-deployment-20261103.json与patent-policy-postdeploy-20261103.json。

本次账号1产品IMP-US-B0GY4WTGN1已实际保存产品库147631273和店铺草稿172559444，七图、文案、Black子SKU、$38.47已回读核对。实际发布生成任务14928651，后返回99022：缺容量、包装重量、包装长宽高，schema三组均为required；未在售，不重复提交。当前结果automation/data/woven-delivery-current-20261103.json，原操作与错误woven-publish-operation-20261103.json，工作台保存了erp_publish_failed观察。以下发行路径及“当前”描述为历史记录。

'''
if not path.read_text(encoding='utf-8').startswith(text):
    path.write_text(text+path.read_text(encoding='utf-8'), encoding='utf-8')
print('Current deployment and actual publication outcome documented')
