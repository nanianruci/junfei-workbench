"""Apply reviewed text corrections and write the implementation audit."""
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
path=ROOT/'listing-workbench/images.js'
text=path.read_text(encoding='utf-8')
replacements={
 '<option>2:3</option><option>3:2</option>':'<option>4:5</option><option>3:4</option><option>16:9</option>',
 '每位员工的 APIMart、AIGoCode 密钥分别加密保存在自己的账号中，互不共享。':'每位员工的图片服务密钥分别加密保存在自己的账号中；当前服务以页面下方状态为准。',
 '文档目前只说明文生图：gpt-image-2.5-flare / sunburst，经 /v1/images/generations 返回 b64_json。':'模型名称按服务商实际提供的 ID 填写；认证查询不会生成图片。',
 'AIGoCode 公开文档暂未说明传产品参考图的接口，因此目前只提供密钥配置和认证测试，没有接入视觉套图生成。拿到参考图编辑接口说明后即可继续适配。文生图价格和额度以 AIGoCode 平台为准。':'此适配使用 Images edits 上传产品参考图；实际可用性、价格和额度以所填接口为准。生成前需要有效报价，接口报错或超时不会自动改用其他服务。',
 'APIMart · 当前视觉套图服务':'APIMart 图片服务',
 '目前产品参考图、分镜和视觉工作台仍使用 APIMart。下面保留原密钥设置。':'可使用下方按钮选择 APIMart；保存密钥不会自动切换当前服务。',
 "document.getElementById('aigocodeActive').checked=!!d.aigocode?.active":"document.getElementById('aigocodeActive').checked=d.activeProvider==='aigocode'",
}
for old,new in replacements.items():
    if old not in text: raise RuntimeError('Expected UI text missing: '+old[:60])
    text=text.replace(old,new)
path.write_text(text,encoding='utf-8')
