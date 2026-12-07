# 钧飞工作台 · Junfei Workbench

商品档案、Listing 文案、商品配图、钧飞 ERP 草稿与已授权发布的本地工作台。图片分析、规划和生成接使用者自己的 Codex Tools；浏览器与店铺在目标机器独立配置。

## 源码快照：2026-12-06

- 工作台从当前账号已交接的商品档案接续生产，按真实货源补齐实际可供规格；不把抽样颜色尺码当作完整商品。
- 默认七图：白底主图1、细节2、种草3、尺码1。按商品选择原模板；同一商品出镜人物保持同一模特，三张种草图用场景、姿势、景别或构图区分。
- 每色使用对应真实颜色主图，共用母版六张附图，默认不执行逐色换色；本地GPU换色及智能修图保留独立入口。
- 原片主图保留商品像素；原始模型输出、实际商用复核、文件哈希、原任务与失败历史分别保存。用户当前已授权的纠正沿原ID接续，不重置记录。
- ERP采集、草稿、发布受理、Amazon在售与实际父子变体家庭成立分别记实。目标店铺、全部原SKU、逐SKU七图、价格币种及真实回执仍需核验。
- 工作流由当前Codex聊天编排；任务中心保存任务、配置和接续记录。仓库示例关闭定时任务、生图和自动发布；新机器必须自行配置并授权。

本次是源码同步，不启动模型、采集、ERP上传或发布，也不改变原电脑的运行数据。

## 完整离线配套下载

[下载完整配套（2026-12-07）](https://github.com/nanianruci/junfei-workbench/releases/tag/v2026.12.07-support)。包括已构建工作台、完整模板资源、本地模型权重、离线依赖、工具和安装器。下载五个 `Junfei-*.zip`、`SHA256SUMS.txt` 及 `Verify-Downloads.ps1`，校验后解压到同一新目录，运行 `Setup.cmd`、`Check-Tools.cmd`、`Start-Workbench.cmd`。

[安装与账号配置说明](support/20261207/README-Complete-Package.md) · [包清单及校验值](support/20261207/assets.json)。配套固定对应源码提交 `281d48f`；不含真实密钥、账号数据库或历史任务，目标笔记本须自行登录、配置模型和店铺后试跑。

## 目录

- `studio-dev/listing-workbench/`：Python后端、账号隔离、商品与原生图片/文案/ERP任务。
- `studio-dev/listing-workbench/visual-ui/`：React、TypeScript、Vite前端。
- `studio-dev/junfei-publisher/`：ERP采集、原草稿接续、必填schema、发布及回读适配器。
- `studio-dev/automation/`：工作流、总控与浏览器入口。
- `.agents/skills/`：项目总控与钧飞商品作图技能。
- `studio-dev/listing-workbench/models/`：模型运行代码、安装说明、依赖和来源许可，不含权重和本机runtime。

## 本地源码启动

需要Python3.12、Node.js22+。在仓库根目录执行：

```powershell
Copy-Item studio-dev/automation/config.example.json studio-dev/automation/config.json
python -m venv .venv
.venv/Scripts/python -m pip install -r studio-dev/listing-workbench/cloud_requirements.txt
Push-Location studio-dev/listing-workbench/visual-ui
npm ci
npm run build
Pop-Location
Push-Location studio-dev/junfei-publisher
npm ci
Pop-Location
$env:JUNFEI_PROJECT_ROOT = (Resolve-Path studio-dev).Path
$env:JUNFEI_ACCOUNT_DATA = Join-Path $env:LOCALAPPDATA 'JunfeiWorkbenchSource'
$env:JUNFEI_PORT = '18769'
$env:NUMBA_CACHE_DIR = Join-Path $env:LOCALAPPDATA 'JFRun/numba'
.venv/Scripts/python -B -X utf8 studio-dev/listing-workbench/desktop_launcher.py
```

已有`config.json`时保留原文件。服务地址为`http://127.0.0.1:18769`；Codex Tools常用本地代理为`http://127.0.0.1:8787/v1`，仍以使用者真实服务为准。浏览器、模型账号、预算和实际店铺均在目标机器重新配置；文档中的示例店铺与路径不构成真实登录或发布授权。

## 图片资源与运行环境

仓库提供源码、测试、固定模型依赖/来源说明和工作流。第三方模板原配图及原始资产包、模型权重、离线安装器、虚拟环境和前端构建产物不在源码仓库内。按各模块说明另行安装所需资源；缺少模板或模型资源时保留明确状态，不能把源码检出当作完整离线安装。

真实配置、密钥、浏览器会话、业务数据库、任务回执、商品原图和生成图片不随源码上传。`.gitignore`保留相关排除规则；模型的公开架构配置与本机运行配置分开管理。

## 工作流与维护

先读[完整发布流程](studio-dev/automation/完整发布流程.md)、[模块地图](studio-dev/listing-workbench/MODULES.md)及各目录AGENTS.md。日期较新的用户规则优先于历史技能和旧版本说明。

本快照的静态、构建及隔离检查记录见[SOURCE-SNAPSHOT.json](SOURCE-SNAPSHOT.json)。这些检查不代表新电脑GPU、真实模型生成、ERP写入或Amazon在售/家庭关系已验收。

## 许可与来源

保留仓库既有AGPL-3.0-only许可、[来源声明](studio-dev/listing-workbench/SOURCE-NOTICE.md)和各组件许可。第三方模板、模型与依赖按各自来源和许可管理。
