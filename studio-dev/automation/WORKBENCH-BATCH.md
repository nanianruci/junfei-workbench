
2026-12-05 实际父子核验执行入口：`automation/capture_amazon_variation_family.py`通过ziniao-cli仅读当前已打开的Amazon“查看N个变体SKU”专页（`/myinventory/inventory/variations/`），核对真实CLI返回storeId、唯一已选店铺/市场、页面父SKU/父ASIN及页面内逐子SKU/ASIN，与本款已保存的原标识基线比较。工作区根目录命令：`python -B -X utf8 studio-dev/automation/capture_amazon_variation_family.py --cli <已核对的ziniao-cli.exe绝对路径> --target-id <当前真实页面ID> --baseline <本款原SKU-ASIN基线JSON> --report <本款父子关系核验JSON>`。原生回执与报告原子保存并保留上一版；返回0才是本次真实核验通过，返回2为尚未核验齐全。多页必须用真实页面分页选项覆盖全部子体，不能把单页当全量，也不能把前缀搜索或ERP容器冒充父子关系。变体款的对应站点交付完成必须具备本款实际父子核验；受理/发布中但未齐时单独记family_pending，允许独立文案、图片工作，不填已完成或在售。

本次英国外套已实际修复：原父SKU `BJGZT20261201173359`、父ASIN `B0HTY917L9`、25/25原子SKU和原ASIN保持，Amazon父体变体专页实际核验通过；证据为 `artifacts/uk-coat-variation-repair-20261205/amazon-family-final-verification.json`。仅原ERP刊登15072281保存补项并更新一次，没有新ERP刊登或重复子体；原错误90220、旧受理回执和首次核验失败记录均保留。

2026-12-05 英国外套散体根因与防复发：原英国刊登15072281、父SKU BJGZT20261201173359实际返回90220，attributeName=batteries_required，父体未建立；25个原子体在Amazon可售不等于父子成功。ERP COAT/GB schema f1ada230e9a3b427未在顶层required列出该项，旧schema通过不能代替平台回执。已沿原刊登仅保存parent.batteries_required=false并在同ID更新，普通无电池服装值有实物依据；不得泛化为所有商品都填false。新英国COAT发布前由junfei-publisher/ego-parent-publication-check.mjs检查父体该字段的布尔类型及目标marketplace_id，缺项先修复并保存回读，不能只查子体；发布后仍须实际展开Amazon父体核对所有原SKU/ASIN。当前修复是否最终生效以artifacts/uk-coat-variation-repair-20261205检查点为准，不凭受理填通过。变体主题差异尚未被原错误证明为根因，不擅自重建主题。
2026-12-05 父子关系实际生效核验（用户明确追加）：ERP受理/发布中、子SKU在售与Amazon变体家庭成立分别记录。每款目标站点须在真实Amazon后台核对原父SKU及Parent ASIN，并展开同一变体家庭逐一核对全部原子SKU和原ASIN；仅ERP父子字段、SKU前缀、子体数量或抽样在售均不能代替实际关联证据。尚在处理时保留关系待核验；子体独立在售而父体缺失/关联断开时，沿原记录作父体/关系修复，保留原SKU、ASIN、图片、价格和库存，不删除重建子体、不重复刊登整款。修复前冻结原SKU/ASIN基线和原回执，未知请求先对账，修复后重新展开家庭核验完整集合。使用automation/amazon_variation_family.py的assess对实际观察与基线核对；其结果与ERP提交状态分开保存，禁止将等待或缺失记为通过。

2026-12-05 最新用户质检口径：“图片检查 差不多就行。不要这么严格”“质检标准全部改”。当前已授权流程统一使用user-commercial-quality-all-stages-v1，图片用user-commercial-image-review-v1：文案准确、通顺、清楚即可，字数下限、严格单主题、精确关键词位置和轻微重复只作建议，不再凑字返修；原始回执的历史重建仍按当时标准，不改旧失败。图片以实际款式、合理颜色、可识别同一模特、清楚主体、正确文字和真实尺码为商用门槛；轻微边缘/裁切、蒙版误差、模板间距和自然视角差异记提醒，不再以像素门槛卡住。新实际复核按文件SHA与账号/商品/图位绑定，沿原ID接续；真实原片等比保留整幅照片，外侧需要时仅补白，不重绘商品，不伪造供应商像素或模型任务。生成附图保留模型原生像素，由实际商用复核决定，不强制局部色度蒙版调整。当前ERP仍核对真实必填schema、原父子SKU、逐SKU七图、价格币种、库存和真实发布回执；不增加内部可选字段门槛。原N+6文件共用附图、数据来源和所有失败/累计次数保留。用户已要求返修不限次数，文案和已完整返回的生成图可按真实问题逐次修到可用；未知提交、人工验证、身份变化、额度不足仍按原记录处理，不能用换ID或伪造通过推进。定时任务继续关闭。

2026-12-05 文案已返回但擅加包装数量：明确只有原初稿和润色两份回执、尚无审校时，可沿原`POST /api/listing-jobs/continue-format`传`{id,requestId,receipts:{initial:{id,sha256},polish:{id,sha256}},normalizeUnverifiedQuantity:true}`。必须当前原商品数量确实未知且有同源quantityVerified:false记录；仅移除机械可识别的one/1件计数及包装行格式，所有其他文案与原回执保留。先离线核对实际两份SHA与派生差异，不新增初稿、润色或修订调用；后续完整审校、原返修上限和应用事务不变。不能为凑数量编造单件属性，不能将格式修复记为文案已通过。

# 当前批次脚本入口

2026-12-05 当前聊天原档案复查：已启用`current_chat_serial_existing_archives`、且当前商品属于原批清单时，正式`/api/supplier-capture/request`可显式传`{"url":"原1688链接","productionObservation":{"productId":"原商品ID","requestId":"持久唯一请求号","reason":"制作前核实当前逐色规格、库存与报价"}}`。同体调用`/result`只读原采集。旧交接包和档案不修改；实际页面仍由原FIFO打开，90秒和验证码/未知规则不变。该入口不运行选品，不作质检或发布授权。

用户2026-11-17要求把稳定流程固化，后续优先复用这些入口。当前已在真实账号2执行批量状态、追加货源与原双站刷新；任务与文件回执在本批`batch-runs`保留。

`workbench_batch.py`复用本批`spaces.json`中已核验的工作台账号和页面。一次运行集中读取货源队列、多个货源结果与多个原刊登任务，每次保留新的UTF-8 EGO round及完整JSON回执。

```powershell
python -X utf8 studio-dev/automation/workbench_batch.py status --session research-batch3-20261117/spaces.json --supplier https://detail.1688.com/offer/1090760227673.html --job b99a3ee5ddd74995acb19bc585435bc0 --job 5a545c9f526a4a14a4f77ca59cd47efa --output-dir research-batch3-20261117/batch-runs
```

新品按 [单款全流程](README.md#2026-11-19-单款全流程) 执行。运行脚本前先核对当前款的产品 ID 和原任务 ID。追加货源用 `supplier-add --execute`，只提交当前款的货源。详情页面由正式供应商队列打开，保留 90 秒间隔。已采集或已排队的结果直接复用。请求结果未知时沿原意图核对。当前款的美英两站在钧飞 ERP 显示「发布中」就把下一款加入生产。历史批次的查询可集中只读执行。

下一款提交且显示「发布中」后，回查之前的原刊登。两个原站点任务号已存在且后台允许观察时，可用 `observe --execute --job 原任务ID` 读取同账号原刊登；其余情况查 ERP 原刊登页面。回查显示仍在处理时继续流程，显示报错时在 ERP 按原刊登记录修复并记录后继续。一次只调度一个原任务；ERP 有其他 RPA 或后台任务时先等待其释放。该命令通过正式 `observeOnly` 读取原刊登。

空间丢失、用户接管、登录或验证码按实际状态停止，不新建浏览器、不读取登录秘密。脚本不会启动文案/生图/采集交付/新发布；这些阶段继续使用已有正式模块的事实与版本检查。未知原任务、图像缺资料、货源版型不符必须保留阻断，不能靠脚本造数补齐。

`supplier_image_review.py --capture 已采结果.json --output-dir 图片目录`只读队列已经观察到的公开图片，批量保存原图、SHA及核对拼版。不会请求1688详情页或把下载成功当同款通过。每份输入支持正式API的`body.supplier`或` supplier`结构。

`candidate_pricing.py --spec 本款事实.json --config 当前经营配置.json --quote-root 报价目录 --output 核算.json`对服装按有依据的包装实重匹配US/UK服装档位，不要求三维、不计算体积重；已知三维保留作来源资料。非服装按其原计费规则。采购及国内运费分别计入。GBP汇率必须是本次中国执行日可取得的最新中行现汇卖出价，保留来源和发布时间。市场价利润单独计算，不能拿公式自动加价的正利润代替市场判断。

`native_sellersprite_research.mjs`提供正常US页面`collectNativeReverse`和`collectNativeMining`，传实际Page、候选与ASIN/关键词、绝对输出目录。保留来源与ASIN/US75020/模式校验，结果行标记`visibleRows`；完整数据以原生XLSX及SHA为准。有结果但未收到下载时为`export_pending`，禁止自动循环查询。

`ziniao_inventory_observe.py`通过紫鸟原生CLI的Seller Central可见多SKU筛选读取旧刊登状态。先用原input/受理/在线回执核对真正的父子SKU清单，再传`--expected`（`{accountId:2,families:[{parentSku,children:[{sku}]}]}`）、原`--parent-sku`、店铺/target/seller/market及输出路径。实际核唯一可见市场头及精确筛选集合，记录每行ASIN、状态列、原文和列标题，不保存商品、不上传、不重发、不读取隐藏表单。短暂加载只在同页有限读取；`--observe-current`完全不再导航。

出现“正在加载商品”或同类英文加载状态时，即使仍残留上一轮匹配行也返回`pending`，不报告完整状态；同页有限等待后仍未完成会保留回执并以退出码2停止。外层批处理应检查退出码，不能继续导航下批而丢失这次待核对状态。页面完成后的新只读回执单独保存，旧加载回执保留。

本批Nov18已真实核美国原外套3子、荷叶边75子（5批各15）、罗纹30子，共108；英国荷叶边75子与罗纹30子，共105。批次结果必须按原完整集合合并核对：无缺漏、无重复、无多SKU歧义；历史已知ASIN精确匹配，原先未知的ASIN单独记新观测，不能拿US ASIN当UK历史绑定。`coverageVerified`只说明集合齐全，仍要检查实际状态列；不能把“受理”“在售”“完善商品信息”“缺少的信息”与“被禁止搜索”混为一类，也不能据此跳过图片交付合同或称以后永久无错误。完整证据见`research-batch3-20261117/independent-original-US108-native-summary-20261118.json`和`independent-original-UK105-native-summary-20261118.json`；产品状态会变化，后续仍以同原SKU最新观察为准。

`native_supplier_observation.mjs`提供 `observeCurrentSupplier(page, {offerId})`，用于补读正式串行队列当前已经打开的同一货源详情页。调用者从该队列的实际绑定取 Page，并传明确的原 offer ID；模块不寻找或新建工作区。它在读取前、页面内及返回后严格核对 HTTPS、`detail.1688.com` 和原 `/offer/ID.html`，不导航、刷新、选色、滚动、加载图片、调用接口或操作采购。验证提示会报 `SUPPLIER_HUMAN_VERIFICATION_REQUIRED`，调用者按原队列规则停止并交还，不继续另一条路径。

```javascript
const {observeCurrentSupplier} = await import('file:///C:/Users/ExampleUser00/Documents/ChatGPT/%E9%92%A7%E9%A3%9E%E5%B7%A5%E4%BD%9C%E5%8F%B0/studio-dev/automation/native_supplier_observation.mjs');
// page 来自当前正式供应商队列绑定；offerId 必须来自本次已采原记录。
const observation = await observeCurrentSupplier(page, {offerId: '771375926367'});
```

结果保留完整 `fullVisibleText`，避免白名单丢掉普通价、PLUS、首单券、起订量和国内运费语境；同时返回当前 `selectedColourNames/selectedColours`、全部 `colourButtons`、当前真实 `skuRows`、不设字段白名单的属性及原始属性表、`packagingTables` 和当前 DOM 已观察的公开供应商 CDN 图片。属性投影之外保留 `attributeEntries/attributeSections/attributeSummary` 供核对原文。缺失或尚未挂载的内容留空，不自动加载或推断；选色后须由调用者核对原生 UI 已稳定，再以当前选色和报价共同判断适用范围。观察不自动改变采购成本、产品事实、生产颜色或资格状态。

2026-12-05 已验证的接续细节：

- 逐色核验前与每次选色前读共享FIFO状态和原货源URL；已有实际采集执行、暂停或页面已移交时保存已观察行并停止操作该页，不手工导航回去。缺失规格确需再观察时，沿正式`productionObservation`保存具体原因和新观察意图，复用同一原采集ID排队，保留首次结果和90秒间隔。排队及采集完成均不代表规格核验完整。
- 供应商按钮选入数量后，显示名称可能附加数量徽标，例如`粉色\n1`。保留原DOM文本，结合真实颜色图、原按钮身份和唯一非零尺码数量核对报价；不能因此改商品颜色。实际一件已选摘要中的商品金额和另需运费可留作该目的地/数量的未下单报价；没有点击提交订单或付款就不记为采购。
- 上游新增交接档案可能使工作区版本变化。HTTP409拒绝后先回读最新版本并比较原目标商品；仅目标商品逐字段未变时，重新合并这一商品并使用最新版本保存，保留其他商品和工作区字段。目标商品已变或原保存结果未知时先对账，不覆盖整份旧工作区。已返回上传回执按原SHA复用，版本冲突不重复上传。
- 图片技能默认生成合法请求编号；预置描述文件时也须符合正式入口的`[a-f0-9-]{20,64}`，不要以商品说明文字作请求编号。明确被格式验证拒绝且已核实当前商品无任何服务端任务时，先保存完整拒绝描述文件、错误和未创建任务证据，再在同一目录修正本地格式，复用原上传。已受理、有效请求结果未知、已失败的分析或质检都不适用，不能借此改原任务号或清纠正次数。本轮格式拒绝及首次真实受理分别记录在`grey-knit-local-request-format-correction-20261205.json`和原图片任务`265aa64da2214628b7c295382216a41f`。

本轮实例证据保存在`artifacts/remaining-archives-20261203/sequential-production-20261204/grey-knit-*20261205.json`：24个实际逐色规格、原采集ID`a15b5df72a974807bde62e6c1f01c9e7`及未下单报价。它们只证明对应资料与接续操作，不代表Listing、图片、ERP或发布通过。

原前景白底若在第一次实例选区通过后，又因实际背景被计入衣料核心而独立失败，先核对原选区上限和已用次数。仅原上限2、实际用1、商品与原RGB完整且没有图片提交等严格条件满足时，正式`/api/image-engine/start`支持`{productId,resumeForegroundBoundarySelection:{sourceTaskId,confirmed:true,userInstruction}}`。沿原ID使用剩余第2次自动选区，原失败及两轮次数保留，不重新分析源图或策划；新的前景白底和主图检查仍须通过，随后才接原未提交附图。未知或剩余额度为零时不再提交；完整边界见`listing-workbench/MODULES.md`及`foreground_boundary_selection_recovery.py`。本入口不是重新生成同原图或清失败的通用按钮。

2026-11-17已在正式队列22/p1原货源771375926367实际执行只读核对：黑色平口、10色按钮、13条SKU报价、45项属性（含7项顶部参数）、1张件重表、56个已观察图片URL，完整文本3977字。原页面与控制保留；证据为 `research-batch3-20261117/native-supplier-observation-actual-029.json`，DOM选择器依据为 `native-supplier-summary-dom-028.json`。此回执仅证明该次读取，不保证其他货源数据完整，也不把展示价视为结算价。

2026-12-05 本批用户仅批准外套221bff0fa9174317a73047ac0843720c、半拉链af5cd2e373ba405bb9af9e59d99c1be6两个原任务的既定短稿各一次完整审校。保留原三次返修和全部原记录，不增加五点改写；正常未执行格式检查另行留痕。逐款接续母版七图、独立各色主图、正式图库与逐SKU七图/价格/库存核验、示例新店铺US再UK。长帽衫和其他耗尽任务不在本次追加范围；定时任务保持关闭。

2026-12-05 后续最新授权：用户说“反修不限次数 修好为准”。当前外套和半拉链文案允许沿原ID持续针对最新真实失败逐轮返修与全五点审校，直到实际通过；无新增初稿/润色，不重置历史计数，不覆盖失败。每轮有独立意图和回执，未知/运行中只查原ID；新轮只能接已完整返回且有效的上一审校。原指定第3条短稿例外和其余质检门禁保持。调度器继续关闭，当前聊天串行推进。
