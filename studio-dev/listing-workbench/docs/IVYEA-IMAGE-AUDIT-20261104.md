# IvyeaOps 图片接口及提示词审计

审计日期：2026-11-04。参考源码：本项目 `reference-ivyeaops`，Git 提交 `51f5141b475e64b67638f396451d887531caa761`。本地已安装 IvyeaOps 的 VERSION 为 v1.13.10；未声称安装包与该提交完全一致，未读取或迁移其私有密钥和数据库。

## 原项目机制

- `server/app/routers/listing/common.py`：读取配置中的 APIMart Base URL 和密钥。
- `server/app/routers/listing/images.py`：将本地参考图转为 data URI；向 `/images/generations` 提交 `model/prompt/size/image_urls`。`data[0].task_id` 经 `/tasks/{id}` 查询，生成结果缓存至本地。
- `server/app/routers/assistant.py`：支持独立的 `image_model/image_api_key/image_base_url`。有参考图时用 multipart `/images/edits`，无参考图时用 JSON generations；兼容同步 `b64_json/url` 和异步 `task_id`。
- `server/app/routers/listing/visuals.py`：先策划，再由 `_compile_render_prompt` 编译最终提示词。`agents/codex_driver.py` 是另一个聊天工具入口，不能等同于 Images API。

## 提示词及本项目采用方式

原编译器依次包含 SHOT DESIGN、PRODUCT PRESENCE / IDENTITY LOCK、SET COLOR SYSTEM、USER CREATIVE DIRECTION、FINAL ARTWORK COPY、OUTPUT SAFETY。关键约束为：参考图锁定实物外观；风格颜色不改变产品；仅输出已确认文字；主图纯白且不添加宣传文字；不编造配件、规格或证据；安全边距及整套视觉保持一致。

本项目已经迁入 `ivyea_render_core.py` 的上述编译器，并通过 `ivyea_pipeline.py` 接入资料、原图分析和分镜。因此本次继续使用现有编译结果和产品事实约束，没有再造另一套无参考图提示词。供应商图片保留原始来源；竞品图不能替代本店生产素材。缺失的规格、成分和尺码表不补写。

## 本次实现

新增 `openai_image_provider.py`：按账号保存 Base URL、模型、质量与协议，密钥使用现有 Windows DPAPI 存储。两种参考图协议必须明确选择：multipart Images edits，或供应商特定的 JSON generations + image_urls。后者不是 OpenAI 官方协议。

同步结果验证真实图片、尺寸及 SHA256 后缓存；异步结果保存独立本地 ID 和上游 ID，后续查询固定使用提交时的地址。原响应先落盘，落图失败可以从原响应恢复，不需要重新生成。图片可被视觉工作台及导出模块读取。

所有调用进入原提交台账和预算预留。报价必须匹配服务商、地址、模型、比例、分辨率、协议和质量。超时与未知结果保留待核对，不自动重试、不自动切换服务。没有照搬参考项目中的付费重试或重启后直接允许重提。

提交前检查本账号密钥，缺失时不预留费用。凭据只在内存中用于请求，持久记录仅保留指纹。切换地址或密钥后查询旧任务会要求恢复原配置，避免把新服务的密钥发到旧服务地址；切换当前生图服务不影响配置未改变的原任务查询。

质量 low/medium/high/auto 与像素尺寸分别传递。gpt-image-2 不发送 input_fidelity；4K 仅保留可满足像素上限的 16:9。多个参考文件使用 image[]。这些参数依据官方图片指南核对：
https://developers.openai.com/api/docs/guides/image-generation

设置页新增独立配置、明确激活、查询模型及清除本账号密钥入口；更新旧页面中“未接入”和固定当前 APIMart 的过时文字。员工进程不继承管理员 OPENAI_API_KEY/OPENAI_BASE_URL。

## 验证及实际限制

### 2026-11-04 Codex Tools 本机反代接入

用户明确指定使用本机 Codex Tools 反代，已核对运行进程、8787监听端口及其已安装源码 `gen/remote-build/src/proxy_service/image_transport.rs`。反代提供 `/v1/images/edits` multipart、同步 `data[].b64_json`，ChatGPT账号使用原生 `backend-api/codex/images/edits`。本项目沿用 IvyeaOps 提示词编译及原响应缓存，无需图片控制器文本模型。

仅为 OpenAI兼容图片适配器增加固定地址 `http://127.0.0.1:8787/v1`；其他端口、localhost别名、内网HTTP和带凭据/参数的地址不能借此放行。该本机连接禁用系统代理和重定向；远程图片下载仍使用原严格验证。

按用户本次指令启用 `automation/config.json` 的 Codex Tools 订阅额度模式。每次提交前检查本机账号池必须全部为参与反代的 ChatGPT订阅账号；混入其他来源即停止，不能沿用订阅模式绕过现金报价。订阅请求进入独立 `image_quota_requests` 台账，现金成本保留未知，不能记成零元或免费；其他服务仍沿用原人民币预算。提交未知状态与同产品同图位防重发继续有效。

账号1已保存本机反代地址及DPAPI加密的本机密钥；真实GET模型认证返回200，包含gpt-image-2。11库备份后重载，原有数据库表哈希不变；真实EGO工作区5回读核对设置和订阅模式。190项工作台检查、27项流水线检查及JS语法通过。

实际用Burgundy供应商原图，经原提示词编译器提交一张2048×2048白底候选。工作台收到反代HTTP502，未收到图片或上游任务号；原记录 `submission-0865bc83f8d8475da919efb79401f275` 保留 `submission_unknown`，没有重提。接口接入不等于实际图片已生成或产品已刊登。电脑操作读取最近错误时窗口抓取连续超时，正在等待反代错误详情。证据见 `outputs/codex-tools-image-live-result-20261104.json` 和 `outputs/codex-tools-image-integration-20261104.json`。

新增测试覆盖真实像素缓存、同步与异步返回、多图文件协议、报价匹配、超时防重发、原响应恢复、切换服务后原任务查询、界面结果及导出读取。测试使用临时账号目录和模拟上游响应，不产生实际图片费用。

历史检查曾将现有密钥用于官方 `/v1/models`，返回401；后已确认该密钥属于本机反代，并按用户指令改用本机8787地址，认证200。不再要求补充官方平台密钥。本机订阅调用与其他付费接口预算分别记录，最终产品图片仍需外观和图中文字检查。

2026-11-05：新增脱敏、限长、仅取JSON错误说明的持久记录；不保存请求体或原响应。反代HTTP错误关联submission_unknown并保持防重复提交，其他公网服务错误正文仍不读取。原11库备份后重载，既有表哈希一致。绿色菱格连帽开衫使用已核对的供应商原图首次提交2048×2048主图，反代502，具体说明为1个账号被上游拒绝、权限不足，上游片段为HTML。错误397554308a5744a08050446f116befb7保留；该分类也可能涉及网络防护，不能直接断定账号无生图权限。CLI登录和用量查询正常，用户尚未试过该账号网页生图。未生成图片或新增刊登。当前套图界面显示可展开错误记录，未知提交不显示为生成中、不自动轮询或重发。

许可及来源遵循本项目 AGPL-3.0-only；详见根目录 SOURCE-NOTICE.md。
