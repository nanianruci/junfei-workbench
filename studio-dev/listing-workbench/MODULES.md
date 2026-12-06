2026-12-06 原美国外套父体修复：15072059唯一父体90220 batteries_required缺失已沿原记录仅补false，26条原schema通过，source-preserving保存回读后原ID更新一次，保留25原SKU/ASIN及所有图价库存。actual家庭待Amazon处理时只查原ID及父体专页，不重发。ego-publication-required-attributes的原记录读取器新增独立严格US/en_US schema观察；GB观察继续只接GB。保存护栏仅额外允许本来源US seller/brand/type精确匹配的Clothing豁免check只读POST，申请和其他写入仍拒绝。22项直接检查通过。来源、旧错误、零写入读取超时和全部回执在status-recheck-20261206保留。

2026-12-06 斗篷阔腿裤套装目录：publication_poncho_outfit_facts通过原publication/continue的usPonchoOutfitFacts:true，仅对原US COORDINATED_OUTFIT保存前43条真实schema缺closure/included_components/sleeve/style/DG失败补同货源冻结依据。绑定原URL/型号/完整属性SHA、真实2件部件和无袖/休闲原文；隐蔽裤腰闭合未知写实际schema允许的Not specified，不猜Pull On或拉链。ego-poncho-outfit-attributes映射真实上衣+裤子、Sleeveless、Casual，普通未加热合成纤维衣物的非危险品/无电池明确记推断、非供货认证；GB仅在真实女士Trouser & Top Sets路径补Clothing Set、原制造商和Synthetic分类，保留原95/5面料描述，不冒称单独外层比例。全部原SKU、七图、售价库存、旧失败和已发意图保留，重新完整raw schema校验、原草稿保存回读后才发布。

2026-12-06 原美国外套15072059只读回查同样返回父体90220 batteries_required缺失、25子体waiting；原错误与回执保留，尚未提交修复。ego-parent-publication-check据该真实证据将COAT父体电池布尔检查同时覆盖US/GB，各自核对真实marketplace_id，保留英国规则兼容，不自动填值；实际修复仍沿原记录，不能重复建父子或迁移刊登。

2026-12-06 图片批次自动停点接续：automation/resume_image_batch_after_repair.py仅在nonpassing_native_task指向的同一个原ID已真实completed、原请求与账号/商品不变、原图实际QA通过且控制记录启用时，保留原stopped至stopHistory后恢复原SDK未提交图位。显式batch-control停止、用户暂停、未知提交或真实QA失败均拒绝；不改变任何商品阶段或质检结果，定时任务仍关闭。

2026-12-06 商用原片前景接续：commercial_foreground_photo经原reviewImagesForCommercialUse入口，仅处理同ID单色主图零成图、两次已完整返回的计量选区数值检查均通过且唯一泄漏为裤脚鞋面的已知失败。保留两次选区拒绝和完整快照，不使用或伪称选区已通过；复用真实来源分析和计划，固定本地BirefNet只清背景、保留原RGB及整幅照片并等比补白。新独立实际商品/颜色/可见模特/整套完整性、纯白和无文字水印复核通过后才交付。按原图、固定模型、alpha和回执SHA逐像素重放验证，未知、额外缺衣料或其他失败不适用；不重复付费分析、换任务或重置次数。定时任务关闭。

2026-12-05 ego-publication-workflow对完整schema已过检的英国原草稿跳过重复copy/prepare，发布仍实时回读原草稿及核对唯一历史记录；ego-publish-native先等Vue原SKU/品牌/模板实际值，再读取豁免文字，避免80SKU编辑器加载时反复强制布局超时。原任务ID、业务快照、失败及发布请求数保留。89项直接发布/UK检查通过；真实Amazon家庭和在售另核验。

2026-12-05 同货源立领quarter-zip卫衣：publication_quarter_zip_sweatshirt与ego-quarter-zip-sweatshirt绑定原货源URL/属性SHA/型号/真实版型，沿原usSweatshirtFacts补实际US目录必填；GB由ego-uk-draft消费相同冻结证据，补Sweatshirt、原制造商与Synthetic材料分类，不推断精确比例。缺织法沿原ukSweatshirtWeave写逐品schema绑定的卖家经营默认、supplierVerified:false，配置日期保留实际日期。schema不支持的电池字段不注入；全部原失败、同ID输入修订与逐父子保存回读保留。36项Python和38项直接JS检查通过；双站实际Amazon父子关系另行核验。

2026-12-05 最新用户质检口径：“图片检查 差不多就行。不要这么严格”“质检标准全部改”。当前已授权流程统一使用user-commercial-quality-all-stages-v1，图片用user-commercial-image-review-v1：文案准确、通顺、清楚即可，字数下限、严格单主题、精确关键词位置和轻微重复只作建议，不再凑字返修；原始回执的历史重建仍按当时标准，不改旧失败。图片以实际款式、合理颜色、可识别同一模特、清楚主体、正确文字和真实尺码为商用门槛；轻微边缘/裁切、蒙版误差、模板间距和自然视角差异记提醒，不再以像素门槛卡住。新实际复核按文件SHA与账号/商品/图位绑定，沿原ID接续；真实原片等比保留整幅照片，外侧需要时仅补白，不重绘商品，不伪造供应商像素或模型任务。生成附图保留模型原生像素，由实际商用复核决定，不强制局部色度蒙版调整。当前ERP仍核对真实必填schema、原父子SKU、逐SKU七图、价格币种、库存和真实发布回执；不增加内部可选字段门槛。原N+6文件共用附图、数据来源和所有失败/累计次数保留。用户已要求返修不限次数，文案和已完整返回的生成图可按真实问题逐次修到可用；未知提交、人工验证、身份变化、额度不足仍按原记录处理，不能用换ID或伪造通过推进。定时任务继续关闭。

2026-12-05 白底外套跨类别计量：`source_main_class_disagreement.py`的resumeWhiteSourceClassDisagreement仅接续同ID、零成图、尚无独立主图选区复核且报“服装主体证据不足”的中性白底外套。原upper选区不足5%而固定衣料解析full类别与独立人体upper一致≥80%、面积≥20%时，只提出原像素GrabCut候选；不改服装类型或原照片，不把候选当通过。绑定原请求/计划/来源SHA/完整失败并保留已开始标记，首次未执行的独立选区及完整主图QA仍须通过，再沿原六图接续。新证书可从原照片及固定模型重放；未知不重试，无重选品、重策划、换任务或放宽阈值。38项主图/套图直接检查与180项automation检查通过；真实原任务另记。

2026-12-05 最新用户授权“反修不限次数 修好为准”：`listing_authorized_repairs.py`经原continue-exhausted-review的repairUntilPassed入口接续当前两款原Listing。原短稿单次审校范围及全部旧记录保持；新增authorizedRepairRounds逐轮保存，累计真实返修/审校次数，不设用户授权轮数上限。每轮严格绑定上一真实审校/全部原SHA和输入/模型，只修最新有效问题五点一次再完整复审一次。未知请求、资料变化、身份/额度/验证问题不能刷请求；完成稿仍过原格式/关键词/事实/语言检查。第3条既定短稿例外不扩展其他条目。90项文案检查通过，真实验收另记。

2026-12-05 未知包装数量格式接续：`listing_unknown_quantity_format.py`经原`/api/listing-jobs/continue-format`的`normalizeUnverifiedQuantity:true`处理仅有两份完整初稿/润色回执、唯一失败为未知包装数量的任务。核对原SHA/账号/模型/不变商品摘要及同货源明确quantityVerified:false记录，仅机械移除英文包装句的one、包装行1 Pcs x及对应中文一件计数，改为Product包装行；不补造件数、不改其他文字或原模型回执。原ID和初稿/润色保留，零新增初稿/润色/修订调用，接续原尚未开始的完整语义审校及既有有界纠正。原资料变化、额外回执、其他计数或非美英格式拒绝。86项文案/格式/身份链检查和180项automation检查通过；真实审校及发布另记。

2026-12-04 原US SKIRT面料/电池修复：publication_skirt_attributes和ego-skirt-fabric-plan新增bound_supplier_declared_composition，严格绑定原刊登sourceFactsSha256、URL/型号/时间、货源成分原字段和原尺码图SHA，真实读取证据文件核验，保留供应商声明与用户/厂家确认的区别。仅原父子90004200面料+父体90220电池完整失败时，将原描述复合面料值拆成100% Polyester目录值，PU仿皮外观及未单列涂层/基布比例仍保留原文。仅修改fabric_type/batteries_required；原ID保存、十条完整schema、原图库SHA、逐项回读后才一次重试原刊登；UK原未保存副本沿相同冻结依据，outer仅Synthetic，不把100%Polyester推断为单独外层比例。旧user_confirmed_source_composition路径不变，旧失败和原始请求保留。

2026-12-04 GB SKIRT目录补齐：ego-uk-faux-midi-skirt-attributes消费已冻结bound-skirt-catalogue-v3及实际GB SKIRT schema；仅缺字段时补原Generic制造商、Skirt类别、真实PU/聚酯仿皮的Synthetic材料分类。未单独提供里布、织法时仅在实际schema允许自由文字且没有已有事实时写Not specified，元数据明确不声明里布存在/成分或实际织法；闭合未知仍不猜。未知文字不被schema接受则保留原阻塞。完整父子schema检查、原草稿保存回读、豁免和发布门禁保留，原失败receipt另存；无重新上传或复制。

2026-12-04 SKIRT目录补充：原usSkirtFacts入口支持bound-skirt-catalogue-v3，按同款供货流行元素纯色/优雅风和原冻结High-waist A-line midi文案作目录映射，后者明确不是供应商单独核实的腰型参数；闭合未提供仅在实际schema允许自由文字时写Not specified，不猜套穿、拉链或纽扣。普通服装危险品not_applicable记卖家目录声明，不作厂家认证。仅原本地schema失败且尚未保存/发布时重编译，原失败派生属性及输入另存amendment；不重传图片、不改父子SKU或请求归属。

2026-12-04 原计量细线纠正：foreground_measurement_core仅接续零成图、原实例选区一次且细线误计背景的独立失败；原同ID保留完整快照、请求和已用次数，以一次固定3×3保守核心收紧计量mask，最多排除2%计量面积，不改原前景alpha和白底照片。新独立mask核实加原首次主图完整QA均须通过。source_main_cutout把原alpha保护mask与当前计量mask分别重放验证，不允许改照片、前景、源图或原失败。

2026-12-04 原七图后续：size_measurement_notes读取原sourceEvidence.note中的中文手工测量误差及显式tolerance范围，冲突拒绝；continueSizeMeasurementNotes沿原一次排版纠正额度补足说明并独立复核。lifestyle_pair_correction仅对真实整组3/4场景与3/5展示冲突，消耗3、4两个图位尚未使用的原一次纠正，各累计两次，不追加已耗尽图位。保留原单图通过、整组失败和全部旧尝试，沿同ID用原automatic-quality-correction-1提交。consistent_lifestyle只核对实际参考可见身份；原参考不露脸时不能要求或捏造不可见脸部，所有可见身份差异与场景/展示差异仍须通过。

2026-12-04 新原片白底可显式设置apparelSuite.sourceMainFramingPolicy=verified-foreground-native-frame-v1；source_main_cutout冻结该字段后才在首次独立复核前使用已核实mask与3%安全边距的原生比例排版。未设字段沿原方图方法；不能改旧冻结请求或重做同原图已存在主图任务。前景、原RGB、几何证书、完整衣料和原全部QA不变。

2026-12-04 原片主图造型上下文核对：main_styling_context.py仅处理完整衣料、结构、颜色、构图均已通过且唯一失败是代理额外要求每图展示头发和靴子的既定回执。保持原任务、请求、像素、失败及原一次取景复核上限；按用户“商品突出、自然裁切、同一可见模特”要求作一次独立完整上下文审校，不重绘，不更改阈值，未通过不交付，不重复核查。

2026-12-04 本地原片技术接续：`foreground_main_recovery.py`的`resumeForegroundMainFraming`只接续同一原任务中已独立核实完整衣料、唯一构图失败为SUBJECT_TOO_SMALL且下一模板图位零提交时的OpenCV空取色统计故障。原任务ID、原请求、分镜、失败全快照、分析及纠正次数保留；复用已核实原mask/alpha/白底，`foreground_native_frame.py`按原独立范围与3%安全边距作一次精确整数等比竖幅排版，经新独立主图QA后才制作原未提交六图。一次排版和一次新增主图复核，不重画主图、不重做来源分析或策划。`source_main_measurement.py`逐像素重放该白底来源几何；旧证书仍按原方法验证。`source_template_fidelity.py`优先复用同源且已过检主图的真实衣料选区用于可选色度调整；多分区模板无法取得局部统计时保留原生成像素和具体错误，完整颜色/结构/模板/构图/同模特QA及一次纠正上限仍须真实通过。

2026-12-04 服装实重报价：`quote_pricing.py`在真实服装分类及本机显式`apparel_billing_basis=actual_weight`时，以真实包装重量匹配配置的服装渠道，不读取必填三维或计算体积重；保留原来源/重量一致性、变体、档位及费用校验。`automation/candidate_pricing.py`的服装美英核价同样支持无三维实重，保留执行日GBP、原报价Hash和经营口径。非服装及未启用本机授权的安装仍沿原体积计费；历史冻结发布不改。对应检查为`test_quote_pricing`和`test_candidate_pricing`。

2026-11-26 最新配图规则（用户要求，取代旧“逐色整套换色”）：默认 variant_image_policy=colour-main-shared-secondary-v1、automatic_recolour=false。先制作并完整过检一套母版七图：白底主图1、细节2、不同人物/场景/展示的原模板种草3、有真实数据的尺码1。各颜色第1张须为对应真实颜色且独立过检；第2–7张共用母版相同文件、相同顺序与SHA，附图保留母版实际颜色，不冒称已换色。无需制作、修复或等待其余颜色的附图。已有合格各色主图直接复用，缺主图按真实同款色图单独制作白底图；默认不再调用GPU换色或生成式换色。原图/模板执行/结构/袖口/材质/文字/构图/尺码与主图颜色质检全部保留，失败旧图及次数不改为通过。仅同款颜色变体共享，非同款/结构/图案或尺寸证据不适用时仍阻断。正式 image_engine_gallery 显式提交 variantImagePolicy，非母版每色slots仅1个主图handle；服务端复核原母版及各色主图后共享6图，逐SKU仍明确回读完整7图。导出与ERP仅上传唯一文件，所有SKU的附图都显式指向同一组图片；N色需要N+6个唯一文件。该配图规则不等于自动发布授权，也不启用已暂停或无限循环；未知原提交仍先对账。

# 工作台模块维护索引

2026-12-05 七图规划明确502同ID接续：`image_engine_planner_transport_recovery.py`的`resumePlannerAfter502`只接受已完整返回并验证sourceDetailContract、原七图规划尚无任何输出、原图片提交意图为零且有原Codex Tools502诊断的同一任务。复核原主图仍属当前同款颜色、所有冻结资产SHA和原分析摘要，保留完整失败快照与原请求号。仅一次新增规划请求，先持久保存意图；再次502、未知或已有意图不重发。原分析不重复，旧失败/次数不重置，不声称上游失败未计费；后续全部原图、模板、同模特、构图、颜色、尺码及图片纠正上限照常。已返回的新增规划可按SHA只读复用，不能换任务或改配方绕过。

2026-12-05 原交接档案货源复查：`production_supplier_observation.py`通过原`/api/supplier-capture/request`与`/result`的显式`productionObservation`范围，核对当前账号、启用的串行控制记录、当前商品、原97款清单、原父SKU和货源URL。先冻结原采集ID/版本与请求号，沿原FIFO的`explicit_cached_offer_refresh`事件复查；未知或运行中只加入原记录，暂停时不新增。原交接包、商品事实、SKU、90秒间隔、全局浏览器、验证暂停、失败及次数保持不变。新观察单独留存并原子保留上一版，不代表规格、Listing、图片或刊登通过。未显式要求生产复查的旧交接复用入口保持零远程采集。

2026-12-04 `publication_long_hooded_coat.py` extends the existing `usCoatFacts` pre-save continuation to the source-bound men's long hooded faux suede coat. The immutable supplier-facts digest, full frozen description, adult men's audience and complete S–XXL garment measurements must agree. Closure and long garment length retain supplier provenance; long-sleeve and nonhazardous catalogue classifications explicitly remain inferences, without a supplier declaration. `ego-long-hooded-coat-attributes.mjs` maps these values against the original COAT schema and the complete parent/child preview must pass again. Original failed previews, original draft and publication IDs remain intact; no new collection, images or publishing retry is authorized by this mapping.

The corresponding `ego-uk-long-hooded-coat-attributes.mjs` fills only missing GB item type, frozen manufacturer and Synthetic outer-material fields for the actual men's Coats leaf. Plain weave requires the separately persisted existing `ukCoatWeave` seller-default continuation, with the real GB schema hash and `supplierVerified:false`. Complete parent/child GB schema validation, original SKU/price/seven-image readback and real exemption/template checks still precede Save and publication.

2026-12-04 `source_truth_refresh.py` reconciles a frozen generated master only when its exact original full product hash can be reconstructed from unchanged garment/SKU/size facts, immutable original references and a recorded earlier supplier coverage. Row changes are limited to positive stock and observation timestamps; prices, weights and every other row fact must match. Added non-master originals require completed same-product source-pixel tasks with full independent ownership, colour, structure and final QA. No old request/hash is rewritten, no QA exemption or extra generation is granted; the original-to-current proof is retained in gallery provenance. Other fact changes remain blocking.

2026-12-04 `source_main_native_aspect.py` implements the documented native portrait canvas for a narrow, fully owned original white-background garment. The existing `sourceMainContextRecovery` entry accepts only an original completed-mask / semantically-passed candidate whose sole failure is square-canvas `SUBJECT_TOO_SMALL`, after the preserved complete-framing record. One source-bound local layout uses the same mask, 3% safety margin, unchanged source RGB and one exact integer scale; it neither changes QA thresholds nor resets prior corrections. A fresh independent mask check and complete final QA are mandatory. `source_main_measurement.verify` reconstructs the native-aspect geometry and JPEG encoding from the original; changed geometry, nonuniform scale and repeat recovery are blocked. This is a source-renderer capability fix, not a new image-generation allowance. Tests: `test_source_main_native_aspect` and source/gallery regressions.

2026-12-04 `user_no_image_retry.py` 仅在用户明确确认原请求未生成并要求重做后，沿有完整原意图、无可恢复图片或任务号的原单色任务补交一次。原提供方未知台账及预留逐字节保留，不冒充提供方“未受理”或退款；新请求独立记账，复用原提示词、参考图、已返回分析与分镜。原首次图尚未返回时保留原未用的一次正常自动纠正；原纠正图未返回则没有剩余正常纠正，不另开自动次数。图库额外核对全部用户指令、原未知记录及新增回执；重复接续仅查询。

2026-12-04 `unsubmitted_main_source_evidence.py` 仅接续原单色主图的来源结构冲突且零图片提交的分析失败。在原商品原任务内补入有采集索引、实际文件SHA和原生原片输入回执的两张同色正面图；保留原请求和失败分析回执，仅增加一次来源分析，原两次图片生成上限不变。已提交、未知、已有策划或再次分析均拒绝；新增原片不能直接授予同款或质检通过，后续仍执行完整来源、图片和图库门禁。

2026-12-03 `ego-collection-prepare.mjs` 在实际类目的条件尺码池内共同确定尺码类别、体系和标签映射。总枚举中其他体系的 `2x_l` 不得抢先覆盖美国 Alpha 的 `xx_l`；2XL/XXL 同义标签仅在目标条件池内唯一对应时解析。缺体系、混合类别或同类别多种映射仍阻断。原草稿和采集回执沿正式入口接续，测试覆盖跨体系干扰与错误映射拒绝。



`publication_coat_facts.py` 的独立 `usCoatFacts:true` 接续只用于原美国COAT真实schema预检失败、尚未发送保存或发布的同账号原任务。核对当前产品已登记完整货源观察的链接、时间、原图、文件Hash和冻结文案，从实际“拉链／灯笼袖／长袖／普通款”派生属性；普通纯涤纶服装的危险品目录分类单独记推断、非供货认证。原输入和失败预检完整归档，不清空保存意图或重建任务。`ego-coat-attributes.mjs` 按真实嵌套schema映射并复跑全部父子校验；无明确来源不产生隐式默认。



ERP原生采集及英国接续的产品类型推荐采用已匹配真实路径的完整 `label.el-radio` 进行可信点击，不点击装饰性的内部span。2026-11-21实际Fleece弹窗的内span被同一对话框拦截，完整标签成功；英国仍额外核对原节点value和完整文字。保留原草稿/采集ID、来源路径与匹配分数，仍按实际schema校验，不更换类别或绕过保存检查。



`publication_inputs.publication_facts` 优先保留同货源实际货号。货号缺失时，普通服装可读取逐产品明确授权的 `publicationAttributeDefaults.modelName`，值必须精确等于该产品实际父SKU，并保留 `user_configured_defaults`、`supplierVerified:false` 和时间、授权范围。此值只赋为卖家命名的 `modelName`，不生成供应商货号或条码，不修改已冻结任务；其他产品和新电脑不能自动继承授权。隔离检查见 `test_seller_model_name.py`。



`../junfei-publisher/ego-collection-prepare.mjs` 解析实际 SKIRT schema 的 `skirt_size.0.size`，美英分别按真实枚举和条件约束核实尺码类别及体系。与既有 shirt/bottoms 维度共用后续草稿、发布和回读，不将裙装尺寸套入上衣字段，也不跳过未知或混合尺码阻断。



短裙原美国任务可通过 `POST /api/publication/continue` 的独立 `usSkirtFacts:true`，由 `publication_skirt_facts.py` 核对当前账号同一1688货源、真实型号、原始标题中唯一腰型及“图案：纯色”，追加有历史快照的保存前修订。不得修改已冻结保存或已发布记录；Mini来自冻结Style明确mini skirt，Regular仅在真实schema明确对应标准尺码时使用。原货源标题的其他营销词不随该修订进入刊登。



`prepared_colour_gallery.py` 将当前账号已完成的同色来源排版及原生修图候选，按当前母版/真实变体照片/实际文件哈希幂等接入颜色图库。只保留原生 `validating`/`reviewing` 起点，由 `colour_sets.py` 的既有同款与逐图质检继续处理，不继承独立候选的SKU权限或伪造审核通过。需要逐图真实来源、技术构图检查及完整图位；既有同色任务只沿原记录修复。



2026-11-21 图片引擎重做：`image_engine.py` 管理账号独立候选任务，`image_engine_prompts.py` 编译原创分镜/修图指令，`colour_transfer.py` 提供彩色、黑白灰、参考照片三分支换色。`visual-ui/ImageEngine.tsx` 是图片步骤正式入口。`POST /api/image-engine/start` 校验当前产品与requestId；`GET /api/image-engine/tasks`、`/task` 仅读取/对账，不重发生图。任务保存源Hash、蓝图、模型回执、原始输出及交付图，不自动绑定SKU或覆盖正式母版。



付费调用通过 `image_provider.submit` 的服务端 `image_engine_task_id`，核对已持久化pending意图，沿用预算、提交台账和未知查询。分析、策划、生图与质检显式使用同账号Codex Tools。服装可自动识别部件；其他商品须明确选区。可选模型换色修整合成回选区，原始模型输出另存。



正式套图新策划 `layout-director-v3` 取消3C模板的hero上限及强制远景/无商品图；没有版式时附原创构图蓝图。旧原版策划函数及历史方案保留，正式七图与真实尺码依据合同保留。自由套图逐张指令只传当前图位，真实无文字细节优先原像素裁切，避免把整套需求画成拼图或重画缝线。



更新：2026-11-13。按当前代码入口划分维护范围，供定位、修改和验收使用。这里规定维护边界，不表示所有模块已经拆成独立目录或独立服务。业务规则继续以用户指令和上级 AGENTS.md 为准。



2026-11-15：工作台取消独立产品库、共享和认领。统一入口为 `/products` 产品档案，旧 `/library` 重定向；`product-library.js` 仅保留旧链接兼容。循环选品通过 `discovery_intake.py` / `product_archive.py` 直接在当前账号建档及排重，不再经过共享库。



同日取消独立质检中心和人工审核待办，旧 `/quality` 返回产品档案。`publication-tasks.js` 的 `productCompletionRecord` / `productDisplayStatus` 根据当前账号真实ERP发布回执派生“已完成”，仅草稿、失败或未知不完成；列表、筛选、统计和编辑器复用该口径。不重写原产品状态或人工审核历史，自动图片和接口检查仍保留。



产品档案的“需要处理”同时读取 `product_progress.py` / `/api/products/progress` 的当前账号只读摘要：当前各交付物分镜的最新逐图结果、当前母版换色集及文案/ERP原任务异常。旧分镜、旧图位失败及另一账号任务不计入；`awaiting_manual` 不创建人工待办，真实发布受理仍优先显示“已完成”。摘要不恢复任务、不重发、不回写独立CLI台账。



`listing_format_recovery.py` 处理原初稿及润色已完整返回、尚未进入语义审校的包装格式失败。`POST /api/listing-jobs/continue-format` 核对同账号、原任务、两份原回执哈希和同货源证据。原清单分别列明两件商品时，可依据原供货记录补总件数，两份已返回的英文包装行须与该总数一致。仅允许更新 `packageContents` 和 `packageContentsEvidence`。已有后续响应或其他事实变更阻断。冻结旧输入后接续尚未提交的审校，原任务及历史响应保留，同请求幂等。



AI 分镜卡 `production_method=blocked` 由 `ivyea_pipeline.shot_source` 与 `visual_studio.slot_references` 共同拦截。预检须显示对应 `SOURCE_EVIDENCE` 错误；有可用主图也不能替代卡片缺失的依据，不因 `product_presence=absent` 或历史缺图读取选项绕过制作限制。



`ivyea_pipeline.project_size_chart` 优先读取当前档案明确选择的供应商或同款竞品尺寸依据。已有旧项目的供应商表不能覆盖当前选择的竞品表；当前明确提交的表无效时不恢复旧表。仅没有当前表字段的旧档案保留历史表兼容读取。



ERP图片交接共用 `../junfei-publisher/ego-explicit-galleries.mjs`：父体封面、逐子SKU独立七图、旧继承图库的图片字段迁移和断点回读。采集流程与发布前检查共同调用；空子图库不能放行。原生复制及英国保存遵守同一图库合同。



服装第7图由 `ivyea_pipeline.required_size_chart` 校验来源、刊登尺码覆盖和成图校对记录。`studio_bridge` 绑定当前分镜的尺码证据，`erp_collection` 绑定母版文件及逐色第7图来源，`delivery_export` 在审阅备份清单标记尺码缺口。



原英国标识纠正由 `publication_identifiers.py` 与 `../junfei-publisher/ego-publication-identifiers.mjs` 负责，沿同一个正式 `repairIdentifiers` 入口创建独立修订并使用专用 `uk_identifiers` 阶段，不重放旧属性/媒体修复。SHIRT30 的三项编码错误与 SWEATSHIRT75 的100980/13013分别校验；后者还需当前原任务的正常只读豁免检查，不能只凭属性中的豁免true清除顶层条码。仅在原US逐SKU明确为空、引入码和错误逐条对应时恢复原ID/type；真实GTIN、SKU、图片、价格和其他属性不替换。保存/重试各自只有一个持久意图，未知只回读。源码与隔离测试通过不代表原商品已经保存或恢复。



1688 串行采集的显式丢失工作区恢复合同见 [SUPPLIER-CAPTURE.md](SUPPLIER-CAPTURE.md)。仅原暂停回执确认 `task space not found`、runtime 再确认原 ID 不存在时可通过 `reconnectMissingBrowser:true` 创建原任务的新连接；验证、登录和未知结果不适用。



2026-11-21：图片构图自动门禁由 image_composition.py 提供，image_quality/visual_studio/product_artwork/colour_sets 消费生成期结果，delivery_export 与 erp_collection.finished_snapshot 对实际文件重新检查。报告绑定策略版本及SHA256，ERP资产 compositionCheck 保留测量依据；publication_flow.start 在新发布前通过 finished_snapshot 再校验，不改已受理或未知任务。中性底像素分析与包内SCHP服装分割互补，尺码表单独处理；无模型或无法完成检查不放行，不新增付费请求。



## 模块与代码入口

2026-12-04 `source_main_complete_framing.py` 处理单张原片白底候选的完整取景失败。仅原任务独立核实全部归属与白底标记为真、完整性为假且没有图像提交/既有纠正时，沿 `sourceMainSelectionRecovery` 接续一次。自动检测白边内相连商品轮廓，要求覆盖至少95%的原已核实衣料，重新执行原3%安全边距取景及等比缩放，保留原照片RGB。候选仍须新独立选区/完整性核实和全部正常质检，未知、再次纠正、改变来源或原失败字节拒绝。图片生成、源分析与新策划均不因此增加。检查入口为 `test_source_main_complete_framing` 和现有 `test_source*.py`。

2026-12-04 本机持续生产通过当前聊天的「钧飞工作台持续生产」周期任务接续，控制记录位于实际数据目录的 `continuous-production-controller.json`。每轮核对实际服务、账号、目标与原任务，服务离线时沿原启动器恢复。`desktop_power.prevent_idle_sleep` 在 Windows 服务主线程维持 SYSTEM 电源请求，服务退出释放，支持屏幕自动关闭。该模块由 `desktop_launcher.py` 调用，检查入口为 `python -X utf8 -B -m unittest test_desktop_power`。当前安装、备份及运行回读见工作区 `backups/continuous-workflow-deployment-20261204/`。用户暂停时关闭本聊天周期任务，并把控制记录 enabled 保存为 false，保留原产品和回执。

2026-12-04 规格与制作接续由 `supplier_variants.production_readiness` 提供逐规格检查，`product_production.overview` 通过 `supplierChecks` 返回当前档案的缺项、遗漏规格和排除原因。`enhancements.js` 的「编辑资料与变体」支持保存实际库存、采购报价、规格总数及原始依据，保存时保留同源同规格的原标签和历史。新制作、ERP 新草稿、新发布消费该检查，已有 ERP 或发布记录仍沿原任务号对账。`product-production.js` 提供产品档案状态和刊登跟踪，批量跳过规格不齐的新档案，已有队首阻塞任务需明确接续。相关检查为 `test_supplier_variants`、`test_product_production`、`test_erp_collection`、`test_publication_flow` 及 `node --test test_supplier_variant_form.mjs test_archive_publication.cjs`。



以下文件路径相对于本目录，`../` 指向 studio-dev。



| 模块 | 负责内容 | 主要代码入口 | 数据及边界 |

|---|---|---|---|

| 工作台框架 | 导航、页面挂载、保存同步、公共组件、关于说明 | [index.html](index.html)、[enhancements.js](enhancements.js)、[product-editor.js](product-editor.js)、[visual-ui/ProductEditor.tsx](visual-ui/ProductEditor.tsx)、[visual-ui/AboutOpenSource.tsx](visual-ui/AboutOpenSource.tsx) | 共享界面和版本同步；业务判定调用相应模块 |

| 产品档案 | 父产品、SKU、资料、归档、选品直接建档 | [product_sku.py](product_sku.py)、[product_archive.py](product_archive.py)、[discovery_intake.py](discovery_intake.py)、[import.js](import.js) | 当前账号 workspace 的 products；不共享、不认领；product_library.py仅保留历史兼容 |

| 资料采集 | ASIN 原始资料、实际子体、1688 串行采集、素材来源 | [asin_reference.py](asin_reference.py)、[supplier_capture.py](supplier_capture.py)、[supplier_capture_runtime.mjs](supplier_capture_runtime.mjs)、[importer.py](importer.py)、[supplier_facts.py](supplier_facts.py)、extension/ | 原始采集及缓存；供应商观察不等于库存保证；采集与 AI 洞察分开 |

| 研究与洞察 | 复用产品档案的选品关键词、评论和 ASIN 资料 | [selection_handoff.py](selection_handoff.py)、[competitors.js](competitors.js)、[review_insights.py](review_insights.py)、[product_insights.py](product_insights.py)、[ivyea_asin_insights.py](ivyea_asin_insights.py) | 卖家精灵 MCP 在选品阶段调用。工作台可勾选已存关键词，按需对已存评论做文本分析。 |

| Listing 文案 | 生成、去 AI 味、校验返修、持久任务恢复、锁定、历史及关键词标注 | [listing_jobs.py](listing_jobs.py)、[listing-jobs.js](listing-jobs.js)、[provider.py](provider.py)、[listing_skills.py](listing_skills.py)、[listing_locks.py](listing_locks.py)、[ivyea_copy_core.py](ivyea_copy_core.py)、[visual-ui/KeywordTextarea.tsx](visual-ui/KeywordTextarea.tsx)、[visual-ui/keyword-marks.ts](visual-ui/keyword-marks.ts) | copy 按产品/站点保存；默认生成由服务端任务替换并备份历史，浏览器仅读回；冲突保留稿，未知请求不重发 |

| 母版套图 | 分镜、原图选择、图位、生成结果及套图质检 | [visual_studio.py](visual_studio.py)、[studio_bridge.py](studio_bridge.py)、[ivyea_pipeline.py](ivyea_pipeline.py)、[ivyea_render_core.py](ivyea_render_core.py)、[storyboard_variety.py](storyboard_variety.py)、[visual-ui/VisualStep.tsx](visual-ui/VisualStep.tsx) | 项目、分镜和逐图位任务；不得把 AI 通过写成人工确认 |

| 变体换色 | 母版颜色、同色图、子 SKU 关联、恢复变体、本地换色与颜色质检 | [variant_colours.py](variant_colours.py)、[colour_sets.py](colour_sets.py)、[colour-sets.js](colour-sets.js)、[local_colour_tasks.py](local_colour_tasks.py)、[pixel_recolour.py](pixel_recolour.py)、[colour_quality.py](colour_quality.py) | 可见颜色与可制作颜色分开；恢复保留 excludedVariants 和 variantEligibilityHistory，不改原 SKU |

| 交付导出 | 成图顺序、逐色图位覆盖、备份包、文件及清单 | [generated_gallery.py](generated_gallery.py)、[colour_master.py](colour_master.py)、[delivery_export.py](delivery_export.py)、[product_table_export.py](product_table_export.py) | 读取原成图及哈希；正式CSV按listingEligibleVariants沿用原SKU，排除事实另留manifest；主色与草稿映射共用完整母版图序，自动关联不伪造人工审核；reviewRequired按实际缺口计算；导出不得触发生图或补齐虚构规格 |

| ERP 一键采集 | 目标账号/店铺/站点、快照、查重、上传、转草稿及回读 | [erp_collection.py](erp_collection.py)、[erp_collection_inputs.py](erp_collection_inputs.py)、[visual-ui/ErpCollection.tsx](visual-ui/ErpCollection.tsx)、[../junfei-publisher/ego-collection-workflow.mjs](../junfei-publisher/ego-collection-workflow.mjs) | 持久检查点及原文件哈希；未知提交先对账；转草稿不等于发布授权 |

| 美国→英国发布 | 原美国草稿提交、发布中复制、英国资料/SKU校正与发布、后续状态复核及原任务媒体恢复 | [publication_flow.py](publication_flow.py)、[publication_inputs.py](publication_inputs.py)、[visual-ui/PublicationFlow.tsx](visual-ui/PublicationFlow.tsx)、[publication-tasks.js](publication-tasks.js)、[../junfei-publisher/ego-publication-workflow.mjs](../junfei-publisher/ego-publication-workflow.mjs)、[../junfei-publisher/ego-publication-recovery.mjs](../junfei-publisher/ego-publication-recovery.mjs) | 原父子SKU和图片URL复用；最新失败阻断旧受理完成；两站原ID可显式只读复核；媒体恢复需单独冻结原任务范围，核图片并持久意图后仅点原生入口一次，未知只按原ID对账 |

| 任务与流程 | 任务中心、阶段核验、研究交接、选品证据、断点恢复 | [agent_center.py](agent_center.py)、[agent_erp_collection.py](agent_erp_collection.py)、[agent_handoff.py](agent_handoff.py)、[discovery_intake.py](discovery_intake.py)、[cyclic_discovery.py](cyclic_discovery.py)、[../automation/README.md](../automation/README.md) | 正式ERP草稿交付复用erp_collection目标、任务与回执；原历史链保留，不另建上传捷径 |

| 账号与模型服务 | 身份、权限、账号运行空间、密钥、模型传输、预算 | [accounts.py](accounts.py)、[account_spaces.py](account_spaces.py)、[app_paths.py](app_paths.py)、[secrets_store.py](secrets_store.py)、[image_provider.py](image_provider.py)、[openai_image_provider.py](openai_image_provider.py)、[image_budget.py](image_budget.py) | 账号隔离、密钥保护、预算和外部请求回执；被多个业务模块共用 |



## 常用检查入口



变体换色的实际文件分层、兼容入口及加载顺序详见 [变体换色模块维护](COLOUR-MODULE.md)。



Python 命令在本目录运行。下表是定位检查的起点，按改动选择，不能替代逐文件确认测试的隔离方式。测试成功不代表生产数据已经更新或外部任务已完成。



| 修改范围 | 针对性检查 |

|---|---|

| 产品档案 | `py -3 -X utf8 -m unittest test_product_table_export test_product_insights`；涉及删除时加 `node --test test_product_deletion.cjs` |

| 资料采集 | `py -3 -X utf8 -m unittest test_asin_reference test_supplier_capture test_importer test_supplier_facts test_supplier_variants`；`node --test test_supplier_capture_runtime.cjs` |

| 研究与洞察 | `py -3 -X utf8 -m unittest test_competitors test_review_insights test_product_insights test_server` |

| Listing 文案 | `py -3 -X utf8 -m unittest test_ivyea_listing_trial test_listing_format test_listing_locks test_listing_brand_policy`；标注改动加 `node --test test_keyword_marks.cjs` |

| 母版套图 | `py -3 -X utf8 -m unittest test_visual_studio test_studio_bridge test_worn_image_prompt` |

| 变体换色 | `py -3 -X utf8 -m unittest test_colour_associations test_colour_sets test_colour_master test_local_colour_tasks test_local_colour_api test_colour_quality`；`node --check colour-sets.js` |

| 交付导出 | `py -3 -X utf8 -m unittest test_delivery_export test_generated_gallery test_product_table_export` |

| ERP 一键采集 | `py -3 -X utf8 -m unittest test_erp_collection test_erp_collection_inputs`；外部浏览器适配按 ../junfei-publisher 对应测试核对，保持隔离数据 |

| 美国→英国发布 | `py -3 -X utf8 -m unittest test_publication_flow test_publication_inputs test_publication_api test_publication_policy`；发布/复制/英国准备与编排Node测试使用模拟页面，不操作真实ERP |

| 任务与流程 | `py -3 -X utf8 -m unittest test_agent_center test_agent_api test_agent_handoff`；全流程规则改动在 studio-dev 运行 `py -3 -X utf8 -m unittest discover -s automation -p "test_*.py"` |

| 账号与模型服务 | 按涉及能力选 `test_accounts`、`test_secrets`、`test_image_budget`、`test_openai_image_provider`；账号检查使用隔离环境，不在并行生产维护中停止其他账号的真实任务 |

| 共用前端 | TS/TSX 改动在 visual-ui 运行 `npm run build`；普通 JS 对实际改动文件运行 `node --check`；验收具体受影响页面 |



## 模块间的接口约定



1. 采集模块保留原始颜色、尺码、ASIN 和图片来源；洞察模块引用这些资料，不改写为未经核实的事实。

2. 研究模块提供勾选词和真实指标；文案模块保存实际入模词。关键词展示不改变生成时选词结果。

3. 母版模块提供已保存分镜和完成图位；换色模块引用母版及同色资料。目标颜色展示不得绕开货源、SKU 和参考图校验。

4. 换色模块的 `display_catalog` 供展示，`catalog` 供制作及导出校验。`/api/colours/master` 与 `/api/colours/reinstate` 校验产品版本，分别保存母版变化和变体恢复历史。

5. 交付与 ERP 模块只消费完成的图片、真实变体和明确经营资料，保留已有草稿和未知请求记录。

6. 账号与模型服务模块提供共用基础能力；不得通过跨账号读取数据库、复制密钥或另开付费路径来修复单个产品。

7. 默认文案走 `/api/listing-jobs/start`。完成稿、字段锁合并、替换前copyHistory与任务状态由 `listing_jobs.py` 同库事务保存；前端不得再次POST生成结果制造双历史。关页只停止浏览器轮询，不取消服务端任务。进程中断仅核对原持久结果，没有完成回执时保留待核对，不自动重发模型。

8. 任务中心正式ERP交付选择账号已配置的destination，止于原生草稿回读。已有完成回执需与当前成品核对，运行中/未知任务复用原ID；新任务不能绕过旧SKU提交或未知结果限制。

9. 新美国任务通过 `publication_policy.py` 保存publicationFollowup。交付页“发布美国并接续英国”调用`/api/publication/start`，原美国ERP采集回执需与当前成品匹配，英国目标与本款GBP资料齐全才排队。`publication-flow/jobs.sqlite3`持久记录原intent及美英回执；关页不取消服务端任务，未知状态只允许同ID对账。现有草稿任务、历史记录和发布授权不自动扩展。



## 每次维护的交付内容



- 写清本次主模块、问题触发方式和预期行为。

- 对照本表定位文件；需要跨模块时列出接口与受影响页面，再修改直接相关代码。

- 字段变化兼容既有产品和历史回执；需要迁移时先做隔离验证，保留可回退记录。

- 检查通过后按影响范围加载服务；报告代码、构建、服务和真实验收各自的完成状态。

- 留下必要证据，说明尚待补充的资料；不因维护完成就把生产任务标记完成。



## 历史资料与共享文件



`server.py`、`index.html`、`enhancements.js`、`visual-ui/ProductEditor.tsx` 当前仍跨模块共用。修改时按路由、函数或组件范围定位；新增复杂能力逐步抽到业务文件，避免把所有需求继续集中到共享入口。



一次性试跑、修复、生产脚本及历史说明保留为追溯资料，不能替代正式模块入口。产品数据库、已生成图片、原始提示词、许可及历史记录继续按既有规则保存。



2026-11-21 构图 v2：完整穿着图结合 SCHP 与 U2Net 的目标服装区域，避免仿麂皮长裤被人体模型误作上衣。细节图不按完整人体分割面积判定，仍保留空图、套小图和留白检查，并由原生单图/整套语义复核核实具体结构；导出与 ERP 快照沿当前分镜传递 detail 图位，不能用旧审核标记覆盖文件检查。自然长条产品通过真实裁切减少留白，不拉伸商品凑满方图。



构图 v3 对已识别的下装，仅在完整衣物域中从真实下装语义种子向下恢复相连、同衣料色系的区域，排除种子上方外套及分离背景，不降低原占比要求。报告保留真实种子数、恢复范围和文件 SHA256；失败记录不改写，按新策略对原文件重检。



英国COAT保存前实际schema失败时，`ukCoatWeave` 独立正式接续把逐品经营默认冻结到原任务；校验同账号、原复制草稿、美国原受理和真实英国schema，归档旧输入及失败预检。织法Plain记user_configured_defaults和supplierVerified:false；同款100%polyester、制造商及Jackets分类分别来自冻结事实，不生成内衬或认证。X-Small/XX-Small仅在真实枚举唯一匹配XS/XXS时映射，歧义及数字尺码仍停止。英国schema在尺码解析前持久保存，以便普通必填问题沿原回执定位。





2026-11-22 官方原始模板接入：`official_image_templates.py` 按不可变ID校验240张真实配图及原始提示词、24项完整修图配置与配图，`official-image-templates/manifest.json`保存来源与逐文件SHA256。新自由套图与正式AI分镜均引用原配图和完整原文，不回退简化蓝图。`visual-ui/OfficialColour.ts`执行原始配置11级GLSL滤镜；`official_colour_result.py`核对资源哈希、执行顺序、选区外原像素及alpha。原始供应商字段仅作来源元数据，分析/生成仍走当前账号Codex Tools、预算及原生回执。原件、失败图和未知提交保留；候选图不自动绑定SKU或替换已发布图库。私有服务端提示词和原生曲线助手未取得，不声称完整私有实现复原。



原片锁定模式（可选）由 `image_source_layers.py` 执行：按原配图/完整原文编排，AI只制作背景及许可文字，真实商品/细节由同款原片图层合成；保存来源哈希、裁切与输出坐标、蒙版及模型背景原件。该模式保留原拍摄姿态，不声称AI生成了新商品角度。换色先由后端将原件解码为无损RGBA PNG，避免浏览器/JPEG解码舍入差异；原JPG及其哈希保留，选区外像素和透明度检查不降低。





### 2026-11-22 服装编排、修图扩写与原生GPU链



独立图片引擎通过apparel_suite冻结图种数量、参考角色/哈希、模特/场景一致性与逐图原模板；正式服装策划复用同一身份/中性光/流苏约束，原七图尺码事实门禁保留。repair_prompt_pipeline保存原配置及typed nodes，needOptimize默认false，显式开启时只经当前账号Codex Tools扩写。garment_colour_mask结合衣物/人体语义与原片细边，保护肤色、靴子和流苏间隙。OfficialColour为原生11pass WebGL2链，交付明确启用选区外原RGBA恢复；official_colour_result验证源码、逐级顺序及实际像素SHA。原片锁定模式保留商品姿态和纤维，不作为新角度生成。仅新任务应用，不改历史记录或发布状态。





实测迭代：sku_colour_recipe（measured-sku-native-controls-v1）提供账号/商品校验后的POST /api/image-templates/colour-recipe，按实际选区取源衣料锚点，编译原GLSL参数；深色用光影混合加乘性曲线，避免直接减亮导致暗部截断。ImageEngine和Skill显式matchTargetSample选项保存校准审计。source layers v3修复浅色针织内部透明孔洞，摄影场景门禁拒绝模板示意圈/空卡片。修图显式原片锁定仅调整背景，保留原姿态和商品。无文字细节优先真实方形子裁切，记录实际坐标及等比缩放，保留请求原坐标。





2026-11-22 其他商品复测：浅色绗缝外套暴露袖片被ATR误作手臂、粗蒙版局部校色产生色斑、原片上装修图中裤装被误抠的问题。garment_colour_mask v2要求衣物语义和原片Lab共同支持才恢复误标袖片，显式保护优先；腰部硬件启发式不套用上装。image_fidelity对已接近原色的浅中性色保留原始模型像素，继续独立复核；source_layer按upper保留非目标裤装不透明内部，缓存分品类和新版。sku_colour_recipe v2支持一次实测GPU预览反馈，通过原生R/G/B曲线校准中间调，保留初始预览、参数和反馈审计；不覆盖已有自定义曲线、不接受选区外已变的预览、不盲目重复。全部三项测试保存为独立候选，不覆盖旧图、不绑定SKU或发布。



### 2026-11-22 工具自动选区、独立验收与有限纠错

主模块为独立作图引擎。`image_tools.py`提供账号内持久`POST /api/image-tools/start`和`GET /api/image-tools/task`，任务类型selection/colour_check，冻结productId、输入文件SHA和当前Codex Tools路线；requestId重放只读原意图，运行中断不自动重复付费分析。`image_tool_vision.py`复用现有视觉协议与原始回执。`automatic_garment_selection.py`由当前账号视觉分析自动产生衣料/保护约束，本地联合SAM解码，仅明确点矛盾时回退原像素GrabCut，然后matting、数字门禁及独立视觉复核；最多一次内部自动修正。已返回计划的纯本地错误可核对签名后接续，历史图片、计划与失败回执保留；未知调用仍停止。

`automatic_image_quality.py`联合实际源图/蒙版/成图/目标参考图、选区外RGBA不变、中间调及独立视觉检查，检测漏衣料、肩带/皮肤溢色、材质与结构变化。选区外零变化不再直接证明identityPreserved。qualityCheckId绑定服务端真实文件SHA、产品及目标RGB，客户端不能自报通过。ImageTools.ts和“钧飞商品作图”Skill从原图自动识别与取色，保存GPU初始预览和一次曲线反馈；成图明确选区缺陷可触发一次自动选区修正，再检查。仍有阻断则保留失败候选，不替换母版、不自动绑定SKU或发布。

套图与自由修图在原参考图和用户要求不变的条件下，可根据实际阻断复核自动重试一次；保留初次模型输出与回执。原片锁定任务和原片裁切不得偷偷重画商品。人工/代理手工标点、裁样或修图不能计为工具自动通过；统计分开记录首次通过、自动纠正通过、阻断及人工干预。模型通过不等于人工审核，小样本通过不保证任意商品零返修。


### 2026-11-22 自动取色与高质量原片前景

`automatic_reference_sample.py`把目标参考取色与完整源选区分开：reference_sample任务只验证同款衣料中间调样本，保存真实RGB像素、坐标、样区NPZ及SHA，sampleVerified=true不代表完整衣物选区，eligibleAsSourceSelection=false。源图仍由selection完整覆盖和独立成图检查负责；selected_receipt同时核对产品、上/下装类别、原图/蒙版与source_garment用途，不能用目标小样代替源蒙版。当前账户Codex Tools负责样本规划与独立复核，不按颜色名猜RGB。

原片锁定的整人物前景使用`foreground_matting.py`调用固定revision和SHA的BiRefNet-matting离线worker，保存float alpha和原RGB，不再默认用SCHP类别及猜测背景颜色强删手机、帽子或衣物。`image_fidelity.source_layer(...,backend='legacy')`仅保留旧策略重现；缺模型不暗中降级。模型资产、MIT许可、原代码及环境清单在models/foreground-matting。当前本机为隔离CPU环境（实测约17秒推理），它只读依赖既有HQ-SAM CPU site-packages，生产Python不升级；未安装或宣称CUDA推理，其他电脑须按依赖合同重新安装。模型推理不等于视觉通过，仍需检查手/手机、帽檐/发丝、空隙、边缘和背景残留。

背景修图交付按原片自然比例合成到方形画布，不将竖图拉伸为方形。工具修复后可用reusePlateTaskId核对同商品、同原片、同要求和同模板的已完成空背景及完整扩写回执，重新合成并复核，避免重复生成背景；原失败任务保持不变。光影修整仅在初始换色已通过时提交，最终合成图必须重新走目标色专用检查，不能沿用初始qualityCheckId或通用“贴近源色”检查。

工具在网络调用前保存modelIntents pending，收到完整回执后completed，异常留unknown；同源未决任务不因新requestId或算法升级再次付费。/api/image-tools/retry只为已明确rejected且工具版本变化的旧选区失败派生确定性任务，保存parentTaskId；unknown/interrupted继续先对账。小样本通过不能据此承诺所有商品零返修。


### 2026-11-22 自动补漏保留、来源复核与细节门禁

`automatic_mask_revision.py`作为独立作图工具的选区纠正模块，由image_tools消费服务端真实qualityCheckId和previousSelectionTask。先核账号隔离后的商品/品类/用途、原片和原选区及成图SHA；客户端issues/locations不作为纠正授权。仅纯漏选且保护物、结构、材质和目标色均保真的成图复核可合并旧选区与新选区，原片证据支持的保护区优先归零。候选canonical回执、源像素、蒙版PNG、原保护区/标签/domain均重新核对；新蒙版继续执行原数字门禁和一次新独立源图/选区复核，不继承旧通过标记。mixed/leak不直接合并。未知或pending调用先对账，不换requestId付费重试；失败保留新旧证据，不覆盖旧母版。

selection内部最多3次有界分析（初次加2次自动修正）；成图明确选区缺陷最多触发一次外层纠正。automatic_image_quality v3增加最多6个来源绑定的细节放大区域，包含保护路径、真实边缘及下装流苏区域，保存原像素bbox和对应哈希；原独立视觉与颜色/选区外RGBA门槛不降低。目标取色reference_sample仍只证明真实衣料色样，不能充当完整源蒙版。零返修是优化目标，单元测试或少量样图通过不构成任意商品零返修保证。

selection v7对受光差异的背景开口增加真实gap样本：要求当前自动计划与前轮独立复核共指、原局部分割背景标签及稳定源像素、远离真实衣料且与外界背景色度一致，再沿原像素边界恢复保护区。保留原Lab/色度距离和边界、前景冲突门槛，不按白色/颜色名删除。新增sourceBackgroundPaletteLab和localGapExemplars审计；纯本地回放通过只证明该修复路径，真实选区与最终成图仍须独立验收。


### 2026-11-22 自动衣料候选与矛盾约束校验

`garment_component_proposals.py`为现有selection规划提供最多6个非primary衣料小区域的原图/假设对照，保存真实源像素、组件与裁图SHA、原图bbox、真实内部点及显示坐标映射。它只提议，不认证同款、不修改蒙版、不调用模型；规划仍须根据当前商品和原图选点或拒绝。候选沿用当前衣物语义、源衣料Lab与保护证据；不按产品专用坐标、颜色名或手工裁图补洞。后立领等本地证据不足的区域不因真实其他部位通过而自动认证。

selection内部纯漏选守恒只使用同一不可变原片run中的实际候选、已通过数字检查及明确misses非空/leaks为空的前轮独立复核；合并后保护与原alpha优先，重新执行原数字门禁及当前独立视觉检查，不继承旧pass、不增加轮数。primary标签与human背景、源颜色明显冲突的FG点不能无条件作为衣料锚点，须保存实际源RGB/类别与拒绝诊断，避免误点背景污染背景开口判断。该策略不宣称已解决任何未实测部件，也不将未通过的选区交付为成图。


### 2026-11-22 局部归属核实与离线实例纠正

`automatic_local_selection.py`消费服务端核对的源图、旧选区、实际成图、canonical源回执及QC。报告坐标仅为机器假设；先由当前账号Codex Tools在绑定原图的局部对照中核实目标衣料归属，uncertain停止。真实miss才用局部模型形成候选，ROI外旧alpha保持不变；解剖、显式、已证背景和真实负点等硬保护不可释放。模型宽ribbon只在衣料/遮挡物双实例证据齐备时局部释放，不能因颜色接近或模型正提示响应就染配件。源模型语义与颜色冲突的孤立点仍需来源佐证。之后原数字门禁、新独立源图复核及最终完整换色QC全部保留。

`sam2_local_backend.py`经models/local-instance固定worker调用本地SAM2.1-Hiera-Large，revision665f8e2ad61cf5f53d65644ff27c8ee525124610，权重SHA dc407dce21301fd94abb395c5099b4f2c455fdc8a8f261ac3d0ea6d4cd197230，Apache-2.0。CPU隔离环境固定Transformers5.0.0并只读复用既有torch2.6+cpu，不升级全局包、不使用CUDA；原片/点/角色/模型/环境/worker/输出哈希均校验，模型响应不自证通过，负点矛盾和损坏缓存不默默兜底。源码与运行副本模型许可、资产和环境有独立安装清单；新电脑须按合同安装，不继承本机绝对路径或密钥。

QA v4只把source-bound localGrounding的最多两个实际原图区域优先纳入细节复查；下装仍保留两处实际下摆，总细节数不超过6。局部记录明确为未认证证据，不覆盖QA flags、数值阈值或原失败记录。auditOnly/maskChangedPixels=0也须新源图复核及一次有新局部证据的完整成图检查；无可信证据不循环重评刷通过。Skill区分首次通过、实际像素修正、证据澄清及未通过，不把接口成功等同零返修。


### 2026-11-22 局部纠错v2与历史失败回归

局部核实允许检查服务端漏选报告及疑似溢色提醒，但当前local v2只增加已证实的漏衣料；实际非目标染色、归属不明或缺完整证据仍停止，不降级为全局重规划。256像素原图ROI、独立衣料实例和必要遮挡物实例、原硬保护、新源图复核及最终成图检查均保留。质检报告的原坐标不是前景标签，不把auditOnly或mask URL变化计作真实像素纠正。

历史v3-details失败报告仅可在原片、旧蒙版、实际旧成图、账号/商品和canonical选区回执完整绑定时作为纠错研究假设，旧通过不授权新交付。verified_colour要求当前v4-grounded-details策略及当前源图/蒙版/目标/成图字节绑定；历史报告和失败状态不回写。未知/pending调用先对账，不换requestId重复付费。

真实历史失败回归已在普通工作台selection→原GPU链→colour_check→image-engine入口完成：外套头发环内漏衣料由模型核实，局部自动补入1368像素；ROI外选区、成图选区外RGBA及原alpha变化均为0，新源图与完整换色复核通过，手工标点/蒙版干预0。裤子腰边疑似误选仍被归属不确定阻断，不统计为通过。回归通过不保证任意商品零返修，候选不自动覆盖正式母版或发布图库。


### 2026-11-23 自动去误选与原片排版边界

主模块仍为独立图片引擎。automatic_local_selection v3在源图、旧mask、实际旧成图、原QC及canonical回执完整绑定后支持true_leak：Codex核实原片非目标和实际染色点，离线衣料/非目标双实例共同验证；只删除ROI内有界弱alpha连通区域，原不透明衣料、真实衣料锚点和ROI外选区不变。未知归属、实例冲突、过大/截断区域和不透明误选继续停止。纯漏选路径及原硬保护保留，不把删除误选换名为补漏选。QA v5仅接受新证据类型以引导实际局部复查；数值验收政策不变，新完整成图复核仍必需。历史v3/v4失败只能作有绑定的研究假设，不能授权新交付。

image_source_layers v7使用原alpha的可靠边缘覆盖识别真实摄影截断，半透明白底/JPEG噪点不得触发左右锚定；保留策划水平位置，原片上下均截断时以等比缩放贯穿画布上下，避免悬浮的牛仔裤或躯干平切。不能无损容纳时拒绝，不拉伸、不补画缺失身体。完整覆盖画布的模型detail图层按原自动策划的真实裁切及位置拼接，不再替换成单幅通用裁切；不凭代理指定坐标凑验收。

套图/修图本地工具修复后，通过新版本任务的reusePlateTaskId复用原任务已明确完成并通过emptyPlateCheck的最终空背景、同一原片/要求/模板及原扩写回执；保留原失败图、付费背景及任务号，重新合成和独立验收。未知提交不重发，已经失败的旧状态不改为通过。候选不替换正式母版或发布图库。


### 2026-11-23 发丝连续alpha与同一物体覆盖

automatic_local_selection v6可让实际protectedPartsPreserved=false、其余身份/材质/目标色保真且源/输出绑定完整的selection泄漏报告进入纠错研究；这不授权交付或提升旧flag。local_hair_matte以当前账号视觉核实的原图衣料/发丝点、原生衣料与非目标双实例、独立人体发丝标签建立trimap，再以原RGB的colour-line闭式matting求解连续alpha。NumPy/SciPy向量化Laplacian与已安装独立实现的小样本矩阵对照一致，避免包级JIT初始化；线性残差只证明求解，不是视觉通过。原RGB不处理，原生目标衣料实例、强衣料色度证据、真实衣料锚点和ROI外选区保留；允许降低被错选发丝的选区alpha，不把错误的opaque选区当成真实衣料。只修改与本轮确认的染色点相连区域，边缘渐变与面积预算有界，冲突仍拒绝。

单个质检点不代表发丝物体完整范围。工具可从同一个独立发丝连通物体的旧选区自动提出覆盖ROI；最多6个256像素原图区域，总面积仍不超过35%，不同人物/其他连通物体不纳入。新增ROI只是假设，每个仍由同一次当前账号视觉核实；原图/旧alpha/实际旧成图逐区域分图给模型，避免长拼图缩小。随后逐区离线分割/连续alpha、一次新全源图复核、一次完整成图检查；不增加QA循环来刷通过，不使用代理手填坐标或蒙版。旧失败保留，不扩大数值验收门槛。


### 2026-11-23 同视角参考发丝证据与精确候选编号

主模块为独立图片引擎选区。image_tools.py在原账号/商品/QC/图像字节核对后，向automatic_local_selection.py传入服务器原QC绑定的真实reference；reference_pose_evidence.py提供严格同视角变体对齐、源/参考哈希、重投影误差、非目标稳定比例及衣料实际变色证据。分析仍使用当前账号Codex Tools。参考RGB不复制到成图，不用发丝亮度代替被遮挡衣料亮度推断颜色。

local v10保留原POLICY，在付费核实前自动规划不同的256像素原图上下文窗口，完整覆盖同一发丝物体的选中候选，包括混合边缘；最多6处、联合面积35%、单区修改上限0.5%源像素/15%区域及8像素边缘渐变均未扩大。每区最大可能改动量先检查，不能满足原预算即停止。候选按实际染色可见度和空间分布排列，仅单独展示列加编号；Codex必须独立核实源图、旧alpha和旧成图并返回evidenceWitnessId，后端解析精确源像素，避免模型自由坐标漂移。编号本身不证明归属。

降低发丝选区alpha仍需实际变色的真实衣料正点、原生衣料/非目标双实例、独立人体发丝标签及严格配对未变化证据。每区候选的原生衣料实例须保持；原真实衣料锚点、硬保护和ROI外选区保持；新源图复核及完整换色检查不可省略。缺参考、对齐失败或证据不足不启用该额外证据；原有有界matting路径和拒绝行为保留。自动候选不是代理手工标点或蒙版。

SAM2后端v3保留固定模型及环境，同时保留原生单候选及多候选的3个结果，形成4个原生候选，先核对全部原前景/背景点，再在有效候选中按模型分数排序。保存全部原生logits/分数/选中编号并与实际选区字节交叉验证，maskPixelsForced=0；没有合法候选仍停止。真实失败输入按原始机器点重放后，最高分但违反保护的候选被排除，其余合法原生候选自然满足全部点约束。该结果不证明商品质量，完整源图与成图检查仍必需。

local_hair_matte v3以严格未变发丝提供确定背景种子，原生衣料提供前景种子，在源图与配对参考的6维RGB特征上求闭式连续alpha，减少压缩差异/物理混合像素残留成灰点。未变像素RGB容差仍为3，没有将混合像素改称未变；只降低有双实例/语义支持的同一源发丝物体选区，不处理源RGB或复制参考RGB。3维既有求解与独立实现矩阵一致，新增压缩噪点和已知物理混合比例用例验证连续边缘，模型全图检查仍必需。

QA v6在原完整图/缩略图/6处细节之外，增加源图绑定的手部保护对照：原图、实际alpha、实际输出、RGBA绝对差值显示。已有语义标签只是候选，不能用数字零差异覆盖独立复核的false旗标；所有原POLICY、错误阻断、未知调用保护和一次纠正上限不变。原v5把未变化指甲误报染色的失败保留，v6只以新的原像素对照证据完整复核一次；复核前后成图文件SHA完全一致，没有重画或修改图片。

针织斗篷IMP-US-B0HQP1PXM3原图实测：套图3张、原116扩写背景修图1张、新换色1张完成并独立验收。套图/修图复用此前已经验证的空背景，重新合成与检查，不声称新生成了背景。换色为历史自动失败的工具升级恢复，选区任务4b6a7e69f36d4fa887addd883288d417，完整检查fa7ab74ad4584c3fa8b95cc97ada96f6，交付b6db1df7200c40c289d8b31908f765fb；实际降低16380个误选像素，增加选区/ROI外变化/成图选区外RGBA变化/原alpha变化均为0。手工标点、蒙版和修图为0；原QA与局部修改POLICY逐项相同，322项自动检查通过。v7残留发丝与v8漂移坐标失败、v9带灰点提醒的通过均保留，不冒称首次通过或任意商品零返修。证据：C:\Users\ExampleUser00\Documents\ChatGPT\逆向Linkfox\analysis\tool-regression-20261123\hair-regression-report.json。


### 2026-11-23 官方模板实际生成与策划格式接续

独立图片引擎套图新请求冻结templateExecutionPolicy=official-artwork-v1。image_engine.py不再因服装detail/copy=[]自动改走原图裁切；默认逐图将真实原模板配图和完整原文送入Codex Tools，result.templateExecution记录实际提交证据。显式preserveSourcePixels仍保留原片合成用途，不冒称完整模板生图。apparel_suite.py的策划说明与此模式一致。

新模板生成的独立检查同时看真实模板配图并返回templateFollowed；泛化单张裁切丢弃指定版式不能通过，缺明确结论也不放行。事实/商品颜色/构造仍优先，不要求复制示例商品、宣称或品牌。自动纠正仍至多一次，旧成图和回执保留。

normalize_shots支持明确的scene.composition、detailCrops和x/y/width/height原坐标结构，不改坐标或商品事实，仍核对范围、来源、文本和图数。reusePlanTaskId只复用已完整返回且在图片提交前因已知字段格式失败的同款同意图策划；核对源Hash、模板、角色和完整brief，冻结父任务与原始策划Hash。未知/有pending/providerJobId/已有成图不适用，不能用此入口重复付费。test_template_execution.py包含真实失败策划、默认模板细节生成和不执行模板的阻断回归。


模板多分区本地校色的已知衣料边界冲突只停止该自动像素变换，原生图保留并执行相同的颜色/构造/模板独立检查；不是把冲突蒙版应用到图文卡片，也不授予质量通过。原独立换色功能及其门禁不变。reuseGeneratedTaskId限这一已知后处理失败，核对同一冻结意图、原提供方completed状态、原生图SHA、逐图原提示词及完整参考顺序后接续；已检查前缀保留，未检查原生图继续完整QA，剩余图位才新提交。原失败与提供方任务号均保留，不重发已完成的图片。已校验的原策划不重新解释默认textBox，接续仍由冻结服装合同核对图位、来源、模板和数据。


### 2026-11-23 按原生图种调用卖点排版

REA原服装type69的pointStyles仅绑定卖点图，选择N项同步N张；实测ins无layoutImageUrl，point匹配所选C63。前端仅提交id/style/imageUrl/materialSource/tabType，完整最终模型载荷属于服务端未知。工作台使用已核验原配图和完整公开模板提示词送入自己的Codex，是独立适配。

image_engine.py的新服装图种请求默认point-only-v1，apparel_suite.py按pointTemplateIds将真实模板逐个只绑定seller，不再轮转分给ins/model/white/size。选中模板数与seller数量必须一致；自然图种单独生成，无卖点图时不加载无关广告模板。所选人物与场景作为独立生图及复核参考，指定一致性失败继续阻断。旧冻结任务不回写；显式layoutTemplateIds保留自由模板创作扩展。A+为独立语义，未混入卖点计数或绕过正式七图合同。

ImageEngine/ApparelSettings/OfficialTemplates同步实际选中数量并锁定卖点数，其他图种独立，结果可查看真实对应模板、配图/完整原文提交状态和原QC提醒。默认允许模板图文；无文字仍由用户控制。源图锁定的自然场景允许无广告模板，不冒称完整模板重绘。test_point_template_routing覆盖图种隔离、数量/ID核验、自然摄影无模板、旧自由创作兼容及一致性复核；隔离检查和实际UI控件验证不代表新成图质量验收。


2026-11-24：服装候选新增显式 `apparelSuite.artDirection="template-led-v1"`，由 `apparel_art_direction.py` 提供原模板画面分析契约和模板优先渲染编译，实际入口 `image_engine.process` 调用 `image_engine_prompts.director_for`。逐图templateDesign必须绑定原模板ID并描述主体、配图、细节栏、文字层级和画幅适配；缺失或冲突先停止。无字只改文字层，原商品事实、颜色、流苏及独立质检不变。原片锁定与重新摄影策略分开，旧冻结请求默认原策略。当前账号模型、预算和方图配置不变；旧七图的尺码、关联及发布合同不变。界面“保留原模板整体版式（试用）”显式启用，不默认替换旧流程。风格字符串可无损放入style.photography；原样例保留。仅此已知未提交图片的格式失败可按冻结输入恢复，不重做策划，不恢复未知模型提交。实测与限制见逆向Linkfox/analysis/learn-linkfox-20261124。


2026-11-24 新商品回归后默认模板编排：独立图片引擎新建生成式服装候选套图默认 template-led-v1；界面按服装图种制作时默认勾选“保留原模板整体版式”，可显式关闭。原 requestId、策划/生成恢复继承冻结策略；未知提交不重发，原片锁定仍保留原策略。正式七图、尺码、SKU、换色、修图、模型、账号与预算合同不变。另一款真实浅粉立领绗缝外套 IMP-US-B0HQP3HWHK 的白底/场景/C63/C50 共4张一次完成，无自动纠正和手工修图；逐张原尺寸及300像素对照未见重大结构或颜色问题。轻微偏粉、头发遮挡与配图渐隐提醒保留，不宣称任意商品零返修。55项隔离检查、TypeScript/Vite通过。原图、实际原生输出、成图、来源Hash、回执与门槛见逆向Linkfox/analysis/new-product-gate-20261124。


2026-11-24 用户七图默认与尺码共用：图片创作台默认白底主图1、细节2、种草3、尺码1，图序白底→细节→种草→第7张尺码。新正式服装七图同样验证此组合；历史方案保持原规则。尺码使用当前档案有来源且覆盖全部拟售尺码的原始数值，本地确定性排版并独立复核，不让图片模型重抄数字。新候选以sizeRenderingPolicy=verified-typeset-v1冻结该路径，旧requestId/恢复任务不追改。整套本地换色在母版尺码位冻结sharedSizeChart源字节SHA，跳过分割/滤镜，复用同一文件和URL供全部颜色/尺码；选区编辑及独立像素换色禁止改该尺码位。来源、表格、构图、可读性及独立QA仍须通过，换色其他图位和SKU/发布规则不变。202项隔离检查和TypeScript/Vite通过；实际补图和回执见逆向Linkfox/analysis/seven-image-settings-20261124。


2026-11-24 用户要求种草也用原模板且展示不重复：新服装默认useLifestyleTemplates=true，可在图片创作台分别选细节/种草模板。lifestyleTemplateIds按不可变ID绑定每张ins的真实原配图和完整原文，默认C15/C17/C30等不同版式；白底和尺码仍独立。此为用户要求的Codex独立扩展，原生LinkFox type69 ins实测无layoutImageUrl，不能冒称取得其私有最终载荷。新请求lifestyleVarietyPolicy=distinct-template-presentation-v1要求逐图声明场景/成人形象/姿态/景别/构图/搭配，原商品图片只锁商品不锁原穿着者；不同模板ID不代替实际差异。单图原QA/一次纠正上限不变，整组实际成图还须逐对检查场景、人物和展示，任一false或漏图对均阻断，不循环整组重生。旧冻结任务不自动加此策略；原非模板ins保持原自然摄影行为。新正式七图方向与旧任意数量方向分开，避免相互冲突。209项隔离检查与TypeScript/Vite通过。原任务及新模板实测见逆向Linkfox/analysis/lifestyle-template-variety-20261124；旧相似场景留在seven-image-settings-20261124。


2026-11-24 种草实际整组失败后的编译修复：apparel_art_direction将完整lifestylePresentation送入真正的render prompt，并明确当前人物/搭配优先于模板示例人物。新任务冻结lifestylePromptPolicy=explicit-presentation-v1；旧requestId维持原策略签名。对已完成、单图通过但整组因人物重复失败且实际prompt可证明漏了该字段的旧版任务，apparelSuite.reuseLifestyleTaskId只复用同商品/源Hash/完整brief/模板/事实/参考角色的原策划和已完成提供方字节；由原失败图对自动选仍有一次额度的图位。保留其他原图及SHA，只重绘选中的图位；累计一次纠正额度跨父子任务，原失败和整组QA均保留；不重做策划，不接未知提交，修复后任务不得递归再用此入口。新图后仍执行完整单图及三图逐对独立检查，不按不同模板ID或文字策划自动通过。212项隔离检查通过。


2026-11-24 尺码图换版：核对240个已抓取原模板提示词及配图后，未找到专用服装尺码表；L61/A25是其他商品尺寸展示，不冒称官方服装尺码模板。新增我们自己的editorial-split-v1，参考服装杂志式标题/照片分区，大商品预览+清晰原数值表；classic-v1旧版可选。新候选默认新版，旧冻结chart无style仍沿旧版。支持sizePreviewTaskId绑定当前商品已完成、白底、独立QA通过的真实候选及SHA，仅作视觉预览，不作为尺寸事实。shared_size_chart继续从当前真实供应商表逐字排版，保留全部行列、单位和跨变体同一文件；不调用生图模型重抄数字。新样式经60项检查、TypeScript/Vite构建；同款实际成图与替换清单见逆向Linkfox/analysis/size-chart-redesign-20261124。

2026-11-24 尺码版式实际检查失败后的修复：editorial renderer v2执行左半大商品、右半暖白底标题与原表；sizeLayoutCompiler=layout-contract-v2将同一明确几何合同用于策划/渲染/检查。纯数据尺码任务直接建立确定性版式计划，不伪称AI分镜，也不重复调用策划模型；其他套图仍正常AI策划，尺码位保存原策划描述后绑定真实排版合同。原失败及相同数值保留，独立图像/数值检查不放宽。62项检查通过。


2026-11-24 用户明确允许生成式颜色变体：独立图片引擎repair可显式带generatedColourVariant。generated_colour_variant.py核对同账号/商品、已完成且独立过检的母版任务/结果SHA、真实目标照片和原模板配图/完整原文；不能从未知、失败母版或尺码图派生。实际入模为母版、目标实图、原模板（若有），准确颜色词由原copy记录替换。此路线是Codex生成式编辑，明确不保证选区外像素逐字节保持，不能冒充原GPU换色；默认旧流程及全部旧请求不变。独立QA同时对照实际输出、母版、目标实图及原模板，身份、同款、目标色、材质、全部重复衣料、保护内容、构图、文字、模板等必需flag逐项为true且无issues才可通过。仍最多一次自动纠正；未知不重发、原失败/原生输出/回执保留，不自动替换正式图库或发布。共用尺码图继续同一文件。实测与隔离检查见逆向Linkfox/analysis/all-colours-gallery-20261124。


### 2026-11-24 商品作图流程整理
- 主入口 `visual-ui/ImageWorkflow.tsx`、`ImageEngine.tsx`：首色套图 → 颜色变体 → 检查保存；智能修图独立标签。保留默认白底1/细节2/种草3/共用尺码1，细节与种草按原模板配图及原文制作。
- `GeneratedColourVariant.tsx` 复用已有生成式颜色变体后端：已过检母版、同款真实色样、原模板和原质检；原请求持久保存在当前页面会话，未知状态不改请求ID、不重新创建。刷新只查询。
- `image_workflow_sources.py` 为 GET `/api/image-engine/sources` 提供当前账号、同产品已完成并过检的母版列表，核对当前文件哈希、模板提交凭证，排除尺码图和失败任务。不触发生成、不写产品记录。
- 旧商品分镜改为折叠历史，只读保留成图；旧母版换色/SKU关联、精确像素工具均可显式展开。A+保留独立兼容编辑器 `LegacyVisualStep.tsx`。未删除任务、原图、提示词、回执、正式图库、SKU关联或后端兼容API，未修改质检门槛及发布权限。


### 2026-11-24 自动化入口与接续整理
- 当前总览位于 `../automation/工作台自动化入口与接续.txt`；以原生任务为准，旧CLI台账、网页任务中心及Codex循环不是同一个调度服务。新版图片候选到正式图库/SKU的通用交接尚待实现，不以候选completed自动放行导出或ERP。
- `agent_image_preparation.inventory` 纳入同账号同产品 `image_engine.sqlite3/tasks` 与 `image_tools.sqlite3/tasks` 的只读历史；后者无product_id列，逐条按productId过滤。进行中、未知、中断以及failed但含未知模型意图/unverified结果均阻断；不导入执行器、不轮询模型、不写数据库。完成历史不授权正式图、预算或发布。
- 检查：`python -X utf8 -m unittest test_agent_image_preparation test_agent_handoff test_agent_center test_agent_api`，以及上级automation流程回归。维护保留原循环暂停、任务状态、图片、预算和权限。


### 2026-11-24 店铺轮转任务配置弹窗
- `store-rotation-setup.js` 在任务中心提供“启动任务 · 配置店铺”：有序多店、紫鸟名称、ERP登录名称、美国/英国ERP店铺名称，默认每店每轮3款新商品；支持仅美国、增删及调整顺序。
- `store_rotation_setup.py` 及 GET/POST `/api/agent/rotation-setup` 保存当前账号的名称映射及不可变版本，支持requestId幂等、配置版本冲突检查和按setupId读取旧版本。只保存待核对名称，不写正式ERP目标/production-loop，不创建模型、浏览器、Codex或发布任务。
- 保存后生成可复制/下载的Codex接续说明；publishAuthorized/codexStarted保持false。前端请求固定账号Header，晚到响应不跨账号或导航显示；未知保存沿原requestId核对。配置不是已登录、已绑定、预算或发布授权。
- 入口由index.html加载独立JS，server.py仅路由和鉴权。检查：test_store_rotation_setup、任务中心/API回归、现有JS回归及实际弹窗核对。


### 2026-11-24 原图入口关联颜色变体
- `visual-ui/SourceColourPicker.tsx` 在图片引擎原图上传前列出本商品已记录颜色，直接选择已有同色图，可切换已关联参考图；上传新图时清除旧颜色关联，选图/上传均清除旧选区。被排除或无图颜色不可直接使用。
- `image_source_variants.py` 提供 GET `/api/image-engine/variants`（只读）和 POST `/api/image-engine/prepare-variant-source`（仅验证关联并缓存参考原图，不生图）。优先同款变体主图；远程图复用已有CDN白名单下载器，缓存原始来源SHA与本地实际文件SHA。
- 新请求 `sourceVariant:{receiptId}` 经当前账号、产品、颜色、原参考和子SKU集合及文件哈希校验，冻结进原任务request，套图规划接收本次来源颜色。记录仅为作图来源，不改变母版、供货、SKU配图、质检或发布权限；旧请求字段缺省保持兼容。
- 原请求与历史任务不修改；lossless转换仅在实际像素相同时保留关联。组件在产品切换/卸载后忽略旧请求返回。检查：test_image_source_variants、test_image_engine、test_image_engine_integration及visual-ui构建。


### 2026-11-24 卖家精灵迁移提示兼容
`sellersprite.decode_tool_text` 兼容已观察到的 v1 JSON 字符串：仅接受完整、精确匹配的服务迁移提醒后接一份完整 JSON 信封；不从任意文本搜索 JSON。原字典响应、错误码、工具身份、输入 schema、权限及缓存保持原规则。未知字符串、空数据、尾随内容仍拒绝。未更改服务地址、账号密钥或业务记录。新增迁移测试及研究模块共39项通过，并回放真实原响应；服务提示 v1 将于2026-12-08下线，v2迁移尚未实施。


### 2026-11-24 原生策划像素坐标单位适配

planner_geometry.py在已冻结实际源图尺寸存在时，将模型返回的完整整数像素xywh无损换算为0–1；保留原坐标、尺寸和换算审计。不会选新区域、夹紧越界、填补缺失依据或授予画面通过。原比例坐标保持不变；负数、混合单位、小于16像素的歧义值、非有限值及越界继续阻断。image_engine调用后仍走原通用、服装、模板、整组和独立成图质检。29项隔离检查及当前真实策划回放通过；已失败原任务保留，接续沿reusePlanTaskId复用，不重新规划或重发未知图片。


### 2026-11-24 新款实测发现的本地后处理与文案接续修复

生成式套图改为测量原生颜色而不通过分类硬蒙版强制Lab调色；原颜色与结构独立QA及每图最多一次生成纠正保持不变，精确像素换色链不改。image_engine_recovery只接续完整返回、明确needs_revision的七图本地校色故障，保留原任务/原始提供方输出/失败和全部重试计数，用原生输出重新独立复核；不得递归接续。尺码排版采用已有过检白底预览并自然居中，编译期准确文字与实际确定性排版同步，来源数值不变。原种草组发现的问题回到当前图重新独立核对，仍按原剩余一次纠正限额和原引用提交，整组实际检查保留。40项隔离检查通过。

listing_jobs.exhausted_stage_identity补齐包装格式接续后的真实双段输入摘要链：前两份严格绑定originalInputDigest与初稿/润色回执；其余七份绑定当前inputDigest与formatRecoveryId。原九份SHA、时序、模型、逐句引用和一次局部修订/一次新审校限额不变。55项检查及实际九份回执只读重建通过，未伪造初稿或改原回执。


### 2026-11-24 新模板图库正式交接与通用颜色变体

image_engine_gallery验证同账号商品的完整七图、原始模型回执与字节、每张独立QA、五张原模板的配图与完整原文执行凭证、三张种草逐对检查、当前真实供应商色样SHA及全部原子SKU。所有颜色6图+同一尺码字节；事实/原图/任务/质检/子SKU变化即旧签名失效。POST /api/image-engine/gallery在工作空间版本事务内明确保存，保留旧版本；GET为只读完整预检。delivery_export和erp_collection消费同一解析器，旧记录保留旧路径；未完成、未知、失败、缺色、混图位、变体证明不足不交付，不创建人工通过或发布授权。NativeGalleryReadiness只呈现后端当前验签结果，ERP提交仍执行完整原生快照和身份检查。70项隔离检查通过，实际商品未整套通过前不得启用。

generated_colour_variant新请求generic-product-colour-variant-v2冻结实际母版身份与图位，改用通用商品结构约束，避免将夹克绗缝/立领/拉链误施到针织开衫；真实色样和全部原必需QA标志不变。仅在原图SHA能匹配档案母版色时替换确证的颜色文字。已保存requestId沿原策略版本，旧v1实际提示词及历史不重写。32项隔离检查通过，尚未作为本款整套颜色通过证据。


### 2026-11-25 明确新模板方案的单图替换组合

image_engine_suite_revision由既有image-engine/start鉴权入口接收suiteRevision。只接受当前商品完整七图中唯一失败的种草图位，替换必须是已按完整原模板执行并独立过检的新单图，原模板ID须实际改变且有明确新方案指令。同款原片SHA、事实、真实母版色、原提供方回执、模板原文与资产、六张过检图和尺码证据全部核对；保存父任务与新图来源，六图字节不改，不重置旧纠正记录、不改失败父任务。组合不生图不修像素，只执行实际三张种草逐对检查；失败继续阻断，不能派生颜色或正式图库。新建单张种草也要求六项人物场景字段并送入真实生成提示词；旧requestId保持原策略。74项图片模块隔离检查及159项自动化检查通过，真实商品是否通过另按回执记录。


### 2026-11-25 原构图门禁的一次剩余额度纠正

image_engine_composition_recovery由image-engine/start接收compositionRecovery.sourceTaskId，只接当前商品完整内容过检七图，在服务端用原image_composition对实际字节重新核对。仅上装种草图真实GARMENT_TOO_SMALL且尚有原一次纠正额度时可收紧景别，模板和原参考顺序不变。旧失败、语义检查、实际构图报告及尝试分别保留，不改旧图、不降阈值、不重置重试；其他失败、未知、递归或已耗尽均阻断。使用正常paid_image原生生成，随后原独立语义/模板QA、同一构图门禁和整组三对复核必须全过，不能因新文件或接口完成放行。纠正后的分镜单独记录，原失败尝试仍保留旧分镜。63项图片模块隔离检查及159项自动化检查通过；真实回执另留。


### 2026-11-25 构图纠正指令本地格式接续

构图纠正的实际失败报告与旧语义通过全文分别保留；模型纠正指令不再重复内嵌旧通过全文，原提示词、原模板全文、真实失败及验收要求保持。指令长度在删除原结果和记录纠正额度前按原12000字限制校验。已落入submission_unknown但实际明确为此长度校验的原任务，continueCompositionFormat只在原错误/完整pending/超长/同一图位/同一参考顺序/一次纠正记录及当前账号提供方提交台账零记录全部核对后沿同一任务号接续，原pending和错误完整另存；任何提供方记录、任务号、其他错误或重复接续均不自动再提交。原次数不重置，仍执行原完整语义、模板、构图及种草整组检查。67项隔离检查通过，未知真实提交不适用此入口。


### 2026-11-25 笔记本完整发布执行约定

automation/完整发布流程.md与amazon-full-pipeline技能参考同版同步，统一本机身份、实际市场优先级、七图与正式交接、原生ERP草稿/美英发布、轮转及有界接续。已有授权步骤自主执行，首次真正缺项集中询问；未放宽质量、预算、安全或未知提交处理。纯规则和打包更新不启动生产、不重载运行服务。


### 2026-11-25 紧凑配件边界与真实外框识别

compact_accessory_protection.py只处理有当前模型独立负点、源像素与衣料色差、局部闭合紧凑物体及外围衣料证据的配件保护带。以源Lab色度追踪同一配件明暗，只释放原10单位内确证衣料；混合边界、不确定像素、原硬保护和所有负点保留。发丝、皮肤、长带状物及证据不足仍走原保守路径。算法版本v9使已核实失败可经原image-tools/retry产生一次版本绑定接续，原失败和未知请求不改；仍最多三次规划及独立选区/成图检查。image_composition v5按至少触及画布三边的连通平底框计算外框占比，避免把针织内部散亮区加总成外框；原占比、主体与尺码门槛不变，真实底框/留白负例继续阻断。212项图片及选区检查、159项自动化检查通过，真实商品验收另留，不因单元检查放行。


### 2026-11-25 同源活动检查的被动复用

image_tools.start在当前进程已知活动、queued/running、完全相同签名/源文件SHA/账号商品/名称/部件/模型路线/处理器版本且无升级父任务时，返回原任务号并查询，不新建工作线程或模型调用。先扫描其余同源未知记录，不能借活动任务绕过未知调用阻断；失联工作进程、其他商品/目标/角色/路线、多个活动意图或升级仍停止。原requestId、调用与回执不改。76项图片任务检查及159项自动化检查通过。


### 2026-11-25 规范化色样同字节地址复用

canonical_colour_sources.py在同一账号工作进程内按实际RGBA像素、尺寸和账号目录复用lossless PNG地址，先核对缓存文件原字节与解码像素；不同原上传URL/原始字节SHA仍各自保存。解决同色参考照片多次规范化产生不同URL、无法匹配同一活动分析的问题。缓存限96项，原图不改、不写旧模型意图、不跨账号；缓存损坏继续阻断。99项直接图片/模板检查和159项自动化检查通过。


### 2026-11-25 原生分割阴影衣料的概率域保留

source_shadow_cloth.py向原有有界规划调用补充衣料/脸部或背景解析冲突的原像素放大诊断，仅作待核假设，保存源SHA、图块坐标及实际输入图。经模型当前前景点绑定的128像素内、原衣料实例、源Lab色度及已通过所有机器点的原生联合SAM同时支持时，保留被后续GrabCut误删的可见阴影概率域，再由原始RGB闭式matting估计连续alpha；不把诊断图或质检坐标变成前景，不新增确定前景点，不覆盖任何硬保护或背景点，发丝/四肢/配件排除。源候选最多2048像素，与现有约束预算共用；源选区仍最多三次分析、原数值和全图独立复核全过才交付。算法v10与助手模块SHA绑定新缓存；旧失败、未知和原重试记录保留。211项图片检查及159项自动化检查通过，真实城市图是否过检单独记录，不能凭本地数值宣布通过。


### 2026-11-25 用户明确放宽本款图片验收并继续发布

用户最新指令“放宽验收  继续发布”覆盖本款既有成图的质量放行。image_quality_acceptance.py把明确用户指令、当前账号/商品、具体任务/图位、实际文件SHA、完整原质检摘要及已知问题绑定到selection.qualityAcceptance；不改原任务状态、模型false旗标、失败记录或人工审核字段，默认严格规则保持。原提交或提供方未知、文件/商品/质检变化、图位缺失、真实色样/原模板/尺码来源或SKU不匹配继续拒绝。image_engine_gpu_gallery.py将实际过检原GLSL结果核对到当前母版、原11级滤镜、选区/完整独立QA和真实目标源图，记录GPU来源而不虚构新模型生成。正式图库/导出保留13处原缺陷和用户放行记录；前端明确显示“按用户指令放行”，不称模型全过。119项直接交接/发布检查、159项自动化检查、TypeScript/Vite与真实8色56图暂存预检通过，真正ERP状态以原生回执为准。


### 2026-11-25 普通腈纶针织开衫属性映射

ego-knit-cardigan-attributes.mjs仅对SWEATER、冻结Style/Material明确连帽单排扣腈纶针织开衫、同货源型号证据及既有ordinary_apparel分类共同匹配时生成style和not_applicable危险品目录分类。记录derivedAttributeEvidence，区分普通纺织品推断与供应商认证，不新增材质百分比；特殊防护/加热/电池等描述、来源不符、未知schema阻止该推断。原schema门禁和未知提交保护保留。64项直接回归及本款真实schema的父体+56子体57项预检通过；沿尚未发送保存的原发布任务继续，不重传、不重建。


### 2026-11-25 英国开衫子体必填属性映射

ego-uk-knit-cardigan-attributes.mjs把已冻结的连帽单排扣Acrylic knit、同货源真实型号及“工艺：针织”映射为Cardigan Sweater、原制造商字段、原材质文本outer.material和Knit。防水等级仅消费已有明确普通服装经营默认，不新增百分比、供应商认证或无依据默认；来源/真实GB schema及枚举仍须匹配。逐父子保留requiredAttributeEvidence，原始schema校验和保存前未知提交门禁保留。71项直接消费者回归和本款57份真实英国schema暂存预检通过，不代表外部已保存或刊登；从原美国发布15029025、英国复制草稿172780056继续，原失败完整归档。


### 2026-11-26 纠正指令长度接续

image_correction_prompt.py 保留完整原提示词、模板与失败QA；仅在纠正请求超12000字时，省略重复的正向质检说明，保留实际issues、失败布尔旗标和技术构图结果；仍超长则停止，不截断原指令或提高上限。image_engine的reuseGeneratedTaskId仅对明确提交前的本地长度故障、原提供方成图completed且字节一致、原参考顺序匹配、未消耗纠正机会且无纠正提交台账的任务，接受由原任务ID派生的唯一请求ID。保留已过检图，不重新策划或重评未变失败图；失败图仅用原一次自动纠正并新完整验收。unknown、已纠正、改事实/模板/参考图均拒绝；原失败任务不改写。隔离12项检查通过不等于商品成图通过。

构图接续的同类长度错误亦须先证明原生纠正尚未进入提交台账、该图位额度未用且原图/原QA/原任务摘要一致，才沿同一任务continueCompositionFormat接续；与其他图位已用额度分开，既有纠正记录不重置。超长请求只压缩重复的正向描述、技术统计上下文与纠正包装语，完整原提示词、实际失败项目/代码及false旗标保留，完整旧报告仍存台账。原12000上限、数字门禁及一次纠正不变。


2026-11-26 用户更新型号经营设置：以后所有新产品的刊登型号名称/型号编号统一采用该产品真实父SKU，不再优先采用厂家货号，记录user_configured_defaults、seller_parent_sku和supplierVerified:false。厂家货号保留原始来源元数据及同款证据，不冒充厂家型号；不修改已冻结任务、已提交刊登或历史回执。该条取代同日此前仅对本批缺厂家型号适用的有限设置。publication_inputs冻结新输入，ego-us-draft按实际schema写model_name/model_number，英国沿原美国草稿精确保留。


2026-11-26 原图细节和目标色策略：source_detail_contract在sourceDetailPolicy=source-grounded-details-v1的新套图中，先仅看同款原片，分别识别部件结构、花纹覆盖、边缘收口及底色/图案色；冻结原图SHA、完整回执与不确定项，再进入策划和实际生成。新复核必需sourceStructureMatched、patternPlacementMatched、sourceColourMatched均明确true；旧任务原策略和失败记录保留。generated_colour_variant显式policy=source-grounded-colour-variant-v3仅接受具有原片契约且全过检的母版，去掉旧母版锁色描述；按实际目标图独立识别底色与图案色，并在完整原质检外对照母版实际商品原图。正式图库验证新增标志，不能用旧通过签名替代。新版本仍每图最多一次自动纠正，未知先对账；不改像素、不人工蒙版、不放宽验收。实测需按真实回执另记，隔离通过不是商品通过。


2026-11-26 source-checked-detail-template-revision-v1 允许用真正不同的原模板配图及原文的新单图替换完整七图中唯一或两个失败细节位。源照片/商品/事实相同，原提供方、完整模板和新旧全部原图QA校验；五张不变图、原失败与次数保留。组合不重画像素、不付费重生成，复用字节不变的三张种草原逐对通过报告；其他失败/未知/递归组合拒绝。构图接续保留sourceDetailContract且去除组合派发，仍只用当前失败种草原剩余一次纠正。新版source-detail/v3颜色在单图检查时提前执行同一image_composition门禁，按真实图种判定，防止已被技术门禁拦住的图进入批量；旧请求语义不改。


2026-11-26 原图细节修复接入正常图片入口：新UI服装生成式套图显式提交source-grounded-details-v1，原片锁定和旧sessionStorage请求不追改；可用母版列表拒绝非空issues，对新版母版校验原图契约和三项独立flag并返回colourVariantPolicy，颜色UI按所选来源选择v3，旧来源保持原协议。正式图库支持显式deliveryProfile=jpeg95-no-resize-v1，固定JPEG95/4:4:4、不缩放，保留源PNG与双SHA、原全部质检和模板凭证；旧签名无该字段仍输出原交付字节。编码不证明语义通过，不授权发布，也不删除尚未在线商品的图片。


2026-11-26 source-grounded-target-witness-v4 为明确v3颜色失败新增真实衣料像素证据：Codex自动选原目标图内至少64px的双色衣料区域，原像素无缩放裁出；确定性Lab双色中位统计并以另一独立调用验证衣料归属/底色与纹样/中间调，再作为额外原像素模型参考。失败证据停止生图。只从同款、同母版、同图位、同目标SHA且结构/模板/技术构图完整、原一次纠正已用的v3 needs_revision派生一次新工具任务；原台账、失败和原纠正原样继承，新增参考机制仅允许一张图且不再自动纠正，v4不能继续派生v4；原失败已有后继时须查询原后继。原全部颜色/原图/模板/保护区质检及正式图库原像素验签保留，不是手工修图或像素换色交付。


2026-11-26 source-target-pattern-curves-v1 增加不重画的双色衣料GPU路径。image_tools material_witness只保存目标原图内经独立复核的真实衣料块和双色Lab统计，不可作源蒙版；同账号商品/原SHA/模型路线/完整策略一致时复用已完成样本，未知调用优先阻断。pattern_colour_recipe仅接受原自动过检源选区和原目标像素，通过源选区核心与目标衣料块计算RGB单调曲线，自动配置原GLSL的colorCurves，其余滤镜中性且全链执行；不传代理坐标/颜色、不改原数值门槛，不生成AI图像。其后原完整colour_check、选区外RGBA和alpha保护及正式GPU图库校验照常执行。脚本patternPalette:true自动获取目标真实样本；patternWitnessTaskId可复用同款v4已过检目标衣料证据，不继承其失败成图为通过。


2026-11-26 selection v11-subtype-consensus修复真实近景图中U2Net将上衣认作full、SCHP同一像素认作upper且旧upper种子不足的分型冲突：仅在原5x5核心不足时用两模型full/upper交集补原primary，并要求补后仍满足原核心门槛。人体/背景/裤子/发丝/配件/透明像素不构成桥接依据；原硬保护、3次规划上限、数字门禁及独立整图检查保留。真实C11离线前置不再因分型冲突停止，是否选区/成图过检仍由真实任务决定。


2026-11-26 刊登资料不依赖厂家型号：publication_apparel_source冻结同源真实供货元数据SHA与时间；当前实际拟售S–XXL的普通女士开衫系列可推断Standard，保留供应商完整更大码原文、实际拟售集合和inferred来源，遇特殊尺码声明/扩展拟售/来源冲突不推断。ego-knit-cardigan-attributes仅在冻结Material=Acrylic knit、Front=Open,no buttons、Hood=None和同源供货证明/普通服装分类完整时映射Open-front knit cardigan与not_applicable，不编造比例或供应商认证，原厂家号路径保持。新型号仍按父SKU全局设置。96Python+21Node及159自动化隔离检查通过，未作为真实刊登通过。

交付可显式选择jpeg85-no-resize-v1，与既有大图压缩最低85相同的JPEG85/4:4:4编码，保持原1600像素、不补白/裁切/修图。保存原模型PNG和源/交付双SHA，不覆盖原文件或历史签名；原全部像素处理/选区/颜色/模板/构图QA保留。此为有损交付副本编码，不能宣称字节或逐像素一致。无profile仍按旧交付字节，jpeg95仍固定95。38交付隔离检查通过；容量以完整实际文件和ERP当前可用空间核算，不以估算放行。


2026-11-26 native-instance-last-plan-replay-v1 接续明确耗尽3次全局分析的上衣选区：保留原3份付费计划与失败，复用最后计划作为假设，不调用第四次全局计划。使用已有固定SAM2的原生物体候选（仅原已核实FG和独立BG种子、不手填点）；对冲突BG用实际原图局部独立核实，只剔除被证实落在本商品衣料上的旧错误点，uncertain保留。原生同一物体+原Lab24范围+原衣料连接性可提供最多12%源像素的新增domain证据，不改原模型标签和硬保护。最终仍用独立MobileSAM/原RGB细化及matting，完整原数字门禁(.02域外/.88核心等)与带原像素局部对照的独立复核不变；仅一次本地重算和复核，失败不继续本地派生。新requestId也不能重置已耗尽同账号商品原图的全局计划；未知调用优先阻断。209Python与7JS隔离检查通过不证明本款真实选区已过检。


2026-11-26 target-primary-colour-variant-v1 是参考分工/实际提交顺序改版：真实目标照片为生成输入1，已过检母版为输入2控制版式和人物，原模板配图与完整原文继续提交。生成顺序不声明私有模型权重数值。独立QA仍单独比较母版、实际输出、真实目标和原始商品，保留所有原flag与技术门禁。对当前同图位既有v3/v4明确仅颜色失败，可绑定叶节点原失败，原已用纠正和全部失败原样继承，新机制最多1图不再纠正；不能从该新策略继续派生自己。已有过检、进行中/未知或未绑定原失败的同图位不能另开请求。正式图库核验实际参考顺序和原失败/次数签名。115隔离检查通过，真实效果另行验收。


2026-11-26 source-detail-render-wire-v2-complete-templates保持完整原模板原文/实际配图、完整要求、全部真实来源观察及导演adaptation；超长时只把可由原配图/原文直接读取的重复机器版式描述归档到原计划与格式回执，仍不放宽12000字提供方上限。对单图完整计划后在formatter提交前明确失败、无结果/次数/pending且提供方journal为空的任务，沿原continueSourcePromptFormat同ID重建未提交的渲染输入；明确记录originalPendingWasAbsent/reconstructedFromSavedPlan，不冒称原有请求已发送。复用原计划与原纹理像素，不重付策划、不重置纠正次数。75项检查及实际C5原计划13496→10653字验证，原文/要求/全部source观测逐项保留。


2026-11-26 colour-feasibility-detail-template-v1：当前完整七图已过检但某细节模板有明确仅颜色迁移失败时，可绑定实际原颜色失败、源图SHA和原任务摘要，仅把该图位改成实际原配图与原文均不同且同商品原片/事实/原质检独立通过的新官方模板。组合不提交新图片、不重评旧失败、不重置次数，保留其余六张和原场景差异检查。旧已过检颜色只在正式改版祖先链中该图位未替换、母版/原输出实际字节、模型/模板/质检回执及商品原片事实全部相同才复用；变更图位不能继承。完成改版后旧失败模板字节仅从可选母版隐藏，任务/文件/失败历史保留。隔离检查通过不等于新模板颜色实测通过。


2026-11-26 source-point-subtype-disambiguation-v1修复“内搭/模板文字属于upper而真实长开衫属于full”的类别与商品实例混淆。至少4个原模型目标点、80%目标full子型票、2个原other_garment负点及两解析器局部一致才选择实际子型原标签范围；不改模型标签、不改原硬保护。当前计划+同源独立漏选报告+双解析器同一组件共同确认内搭时保守增加保护，不能含任何目标前景点。原数值门禁(.88核心/.02域外/全部FG与保护)、原独立完整复核函数和3次全局计划上限保持。普通新流程在原计划后执行；已耗尽原图不能换ID重新规划。仅对native v1在完整4个原生候选都不满足旧点且尚未进行任何新视觉调用/终检时的已证实失败，可经grounded-target-subtype-saved-plan-replay-v1复用原最后一个有独立类别证据的已付费计划与同源旧复核，最多一次本地重算和一次完整新复核，新增全局计划0。原语义失败、未知、改变源图/账号商品/自有模型及已做过本修复的任务拒绝；原父子历史与纠正不改。离线门禁通过不是独立商品验收。


2026-11-26 真实色料新参考可接续已验证的v3→target-primary颜色失败链：只接受同商品/同母版/同图位/同目标SHA、目标优先父任务确实继承原v3一次纠正且原全部结构/模板/构图通过的仅颜色失败；原祖先若已经使用v4真实色料则拒绝，未知/进行中/已过检拒绝。真实目标原像素衣料块是新增模型参考，最多1张新图，不再纠正，原2层失败及原次数不改。原每个QA旗标和门禁保持；现有每父失败唯一后继SQL不变，不能并行派生或从v4再派生。38项隔离检查通过，真实颜色效果另记。


2026-11-26 unworn-upper-composition-measurement-v1：针对完整七图中无模特白底上衣的衣物模型不可用，使用固定ATR upper/dress标签的原生像素作为候选，不把dress标签当商品类别。候选须经自有Codex对真实源图、未变主图和实际二值掩码独立复核：只有一件无人物上衣、白底无字、每个计数像素属于商品且排除背景；不确定即失败且不换候选重评。统计最大连通真实衣料像素的保守占比，原主图.25、边框及尺寸门槛不改，源/掩码/模型SHA与原始回执绑定。正式图库/导出继续同一字节门禁，不伪造语义通过。只可对当前同款完整七图中的检测器COMPOSITION_UNAVAILABLE、原语义/结构/颜色均通过的主图派生一次测量接续；原图/失败/图像纠正次数原样保留，未明提交拒绝。主图新测量通过后重新做一次完整原QA；原尺码图若因未通过主图而用了原片预览，可仅用新过检主图确定排版一次、数值SHA不变并全检。图像模型新提交0，主图像素变动0；像素掩码只是占比测量证据，禁止作为编辑选区。68项隔离检查通过不是本款真实验收。


2026-11-26 实际无模特主图复测未通过：新增完整QA发现领口非源图支持的后衬；ATR候选另有白底误计，不能使用v1测量回执作占比依据。v2在任何视觉调用前剔除原RGB可证实的边界连通浅色平坦背景，仍须原.25主图占比；本图剩余最大连通占比.2069低于原门槛，保留失败，不启用新一轮测量。版本变化不授予同父任务新的视觉次数。原领口失真主图不采用。source-worn-main-new-design-v1仅接同款完整原七图、其实际源结构失败复核和另一个已通过全部原QA的穿着白底新设计；独立确认改为源图已有的模特正面展示。五张原模板细节/种草文件不变，原失败/次数完整保留；确定排版仅更新第7图预览、数值SHA相同并完整QA。每原母版只有唯一组合后继；组合新图片模型提交0，不支持任意换图、重复组合或重置旧纠正。83项隔离检查通过不等于本款真实过检。


2026-11-26 product-composition-v7-clothing-bound-envelope修复浅色袖片与白底导致最大纹理连通区断裂、主体宽度低估：仅原主图包围框未过.85/.65且原衣物模型真实最大连通占比已满足原.25时，以同一个既有双模型衣料组件的实际bbox扩展原纹理框，再执行原.85/.65与.25门槛。小衣物、文字、皮肤及单纯元数据不能扩框；无有效衣料证据继续阻断。native-garment-envelope-recheck-v1仅接旧v6唯一SUBJECT_TOO_SMALL且原完整语义/结构/颜色均通过的单白底任务，新门禁须对相同SHA以真实衣料扩框通过后才做一次全新原QA；旧失败和纠正数不变、新图片生成0、像素改动0。新服装请求冻结supported-source-view-v1：仅有模特穿着正面真值时保留穿着展示，不移除身体去补造内领/后衬；有实际裸衣真值才可裸衣。老请求无此policy，原协议不追改。102项隔离检查通过，真实商品验收另行记录。


2026-11-26 measurement-table-v1新增真正不同的真实尺码数据排版：整张清晰尺码表，不放原片预览、不凭空绘衣服或补袖口。仅使用原columns/rows/units/source/sourceEvidence，所有真实拟售尺码仍覆盖、原件SHA不变。source-data-size-table-new-layout-v1只接完整七图中前六张均独立过检而旧editorial预览尺码图失败的同款；每父任务唯一组合后继，表数据摘要前后相同，旧图片和失败、全部图片纠正次数保留。六张过检照片字节不变，新排版只确定绘制并做一次原完整QA，图片模型提交0。尺码绘制不宣称是官方LinkFox模板。109项隔离检查通过；同步修正原editorial已部署rendererVersion3对应的陈旧测试期待2，原像素/原表完整性断言不变。真实商品结果另记。


2026-11-26 size-table-context-wire-v1修复新尺寸表质检仍读取旧editorial要求：仅对现有确定排版像素可按原source列/行/单位完整重放一致、唯一失败为旧editorial布局要求的新表任务，派生一次原图不变的上下文接续。旧brief与planner描述保存到归档和父回执；当前第7图明确采用新整表版式，其他六图不变。修复source-worn组合遗漏sourceDetailContract的传递，依据同账号同商品同源SHA的原6c母版链原样继承并验digest；缺失或hash变化拒绝，不能用生成输出补事实。新接续执行一次完整原QA（含三项原图flag），不回写旧失败、像素0改动、图片生成0，不重置次数。110项隔离检查通过不等于真实商品通过。


2026-11-26 bound_ordinary_womens_tops_selected_standard_alpha_v2补齐普通女士上衣S–XL/S–XXL组合的Standard目录分类推断。须同源真实supplier绑定、普通款衣长、明确女士上衣/衬衫/T恤、实际拟售子SKU完整且S/M/L等常规连续尺码被真实供货覆盖；原供货全部尺码保留并限制在已有S–3XL普通字母系列内。特殊尺码/孕妇/Plus/Petite/Big&Tall、来源冲突、原字段已有声明、未覆盖或单独大号均不推断。明确标记inferred_workbench_classification，不冒称供应商Standard声明，不用成衣胸围推断人体体型；原开衫规则不变。91项隔离检查及本款真实源资料预检通过；原ERP草稿不重建，原发布预检失败保留，无新刊登号时沿原目标正常启动。


2026-11-26 source-description-shirt-construction-v1：美国SHIRT按冻结描述唯一Neckline行的Square neck或Wide rounded-corner square neck with narrow binding映射Square Neck；袖行明确Fitted long sleeves可映射Long Sleeve及long_sleeve，不补造Cuff Sleeve。须实际schema支持，重复/未知行不猜测，不从标题补事实。29项原美国草稿及新增歧义/枚举回归通过；沿已冻结原任务继续，原预检失败保留，未生成新草稿、未改图或放宽验收。


2026-11-26 square-neck-UK-source-classification-v1：仅真实GB SHIRT和准确T-Shirts节点、唯一冻结Square neck描述且无翻折/立领冲突时，按实际T-shirt条件规则分类Collarless；明确Fine vertical ribs; plain solid fabric纹理只映射Ribbed，不推断Knit/Woven。10项含重复源行、冲突及缺真实schema条件的回归通过。原文件备份，原稿原任务不重建，分类推断保留原文证据；实际业务验收另记。


2026-11-27 MCP-content-blocks-v1：真实卖家精灵返回独立业务JSON块与独立迁移notice块，原拼接JSON会误拒合法商品。按块严格解码，仅接受唯一业务信封和精确已观察通知；通知仅元数据，不执行其中指令。不接受任意文字、多业务信封或未知通知；错误码、数据类型、原工具参数、账号和缓存规则保持。43项研究/关键词/评论及新增歧义测试通过，真实已保存响应离线重放保留ASIN/父体/排名；未更改端点或密钥，旧失败回执保留。


2026-11-27 correction-wire-v2：纠正指令保留完整原模板原文、原用户请求、准确文字、真实源结构契约及全部实际失败；仅在原12000限制仍超长时，删除可唯一识别的AI模板口述分析副本（原分析完整留在原任务，实际模板配图和原文仍参与）。未知格式不裁剪、上限不变。仅明确本地提交前长度故障可唯一接续未用纠正额度；已用完两次的早期失败图原字节/QA/次数原样继承且不重评不重画，整套仍needs_revision，不能用于图库。原其余未生成图位按原策划继续，已通过图片复用；同槽旧纠正或未知提供方结果均拒绝。42项原纠正/套图/尺码和新增原任务回放、失败保留/反例检查通过；脚本用原父任务派生唯一requestId，原源码/回执保留，不放宽质量或重置任何次数。


2026-11-27 explicit-one-extra-main-correction-v1：仅用户明确追加一次主图额度时，经原image-engine/start鉴权入口提交authorizedExtraCorrection。只接受原完整七图唯一主图失败、初次加一次纠正真实回执齐全、其余六图及三对种草完整过检；真实供应商色样/尺码/模板/提供方SHA继续核实。唯一请求编号绑定当前商品和实际失败提供方输出，重复请求返回原任务，不能换父任务重复提交；派生任务不能递归申请。仅新增一次原生生图，累计次数3，保留原两次失败和旧纠正台账；六张附图及原差异检查字节不变。新主图仍执行原sourceDetailContract独立结构/颜色/纹样和技术构图检查，失败停止，不自动补第四次、不手工修图、不放宽验收。完整原首次提示词及全部实际缺陷进入12000字原限制内，重复QA文字和统计仅留原回执，不删商品事实或用户要求。47项隔离和原模块检查通过；用户本次具体授权及真实结果另存，功能安装不代表实际商品通过。


2026-11-27 native-output-garment-framing-v1：新增服装生成主图的显式nativeMainFraming策略，原requestId与历史策略不变。只针对原构图门禁唯一SUBJECT_TOO_SMALL，从已完成的真实原生输出自动识别衣料，以细边选区和独立服装范围的并集外加4%边距取方形画面，再等比Lanczos交付；不绘制/替换商品、不手填坐标、不拉伸、不新增生图。完整衣料或边距不能保留、证据不足或新图仍不过原构图门禁时保留原结果与失败，不能用取景推定保真。新文件仍按原sourceDetailContract完整独立原图和技术构图质检，原图/原输出/范围/几何/哈希均留存。existing-native-main-framing-v1仅接续已明确授权且累计三次的完整七图唯一主图纯构图失败，原语义结构/纹样/颜色须全部通过，六张附图和三对差异报告保持；只新增一次本地取景与一次新图质检，无新生图、无计数重置，原第三次失败单独保留。唯一请求绑定当前账号商品与原提供方输出，不递归重试。53项新旧模块检查及当前1254方原生输出的自动范围/原门禁本地测试通过；真实独立检查和发布另记。


2026-11-27 explicit-source-analysis-service-retry-v1：仅用户明确确认后，通过原image-engine/start的confirmedSourceAnalysisRetry绑定同账号、商品、原失败任务和源SHA；原任务须为有本地502诊断回执的单色白底原图观察失败，尚无原图契约、策划、成图、提供方号或任何生图提交意图。保留原502与首次分析，唯一后继最多开始一次额外原图观察；不递归、不重置图片纠正、不用新ID重复消费未知提交。原模型接口/预算/结构、颜色、构图及完整独立质检不变。43项原模块和新增已提交/未知/无授权/重复进入/原错误证明反例检查通过。安装不等于用户已确认或已调用；真实调用须单独记录当前明确回复。

2026-11-27 bound_womens_aline_midi_skirt_selected_s_to_xxl_v1：publication_apparel_source按同款绑定货源、女士半身裙标题、源裙型A型/中长裙、真实拟售且有原SKU的S–XXL及源完整尺码一致性推断Standard目录分类。明确记录inferred_workbench_classification和原证据；特殊尺码声明、其他系列、异源、未知尺码或已有明确分类不覆盖，不以成衣腰臀围推定体型，不捏造供应商Standard声明。39项原发布输入/必填属性/裙装和新增实际商品反例检查通过；旧冻结发布任务不修改。


2026-11-27 explicit-source-analysis-service-retry-total-three-v2：仅在用户看到前两次分析均失败的回执后再次明确继续，使用confirmedSourceAnalysisRetry.maximumTotalAnalysisAttempts=3追加一次原图观察。第二次须为v1唯一后继、真实Connect类502且未返回原图观察/策划、无任何生图或提交意图；回溯原首次错误、完整源SHA与完全相同输入、旧授权及全部历史，唯一请求由最初任务和累计3次绑定。原两个任务不变，新记录延续1/2/3次数，不把第二次网络失败抹成未调用；第三次不得递归续至第四次，已有任务只对账。所有图片纠正上限、账号、预算、模板和质检保持。48项原模块及实际两次故障谱系/无授权/超限/未知/祖先改变/重复执行反例通过；当前用户“继续”的原文与仅再追加一次的解释另有明确记录，不授予未来无限重试。


2026-11-27 original-parser-input-v1：针对实际1254px格纹裙图在预缩256后误分连衣裙的已复现问题，新请求可显式nativeParserInput=true，冻结nativeMainMeasurementPolicy。相同固定人体/衣料模型直接读取原尺寸图片，分类、连通域及主体占比/留白全部阈值不变；采用独立v8主图测量策略，旧未启用请求仍沿v7，原黑色七图回归不变。自动取景在完整自动衣料和独立范围并集外保留3%摄影边距，旧协议保留4%；仅收紧实际画面并等比缩放，不减衣料、不改验收门槛。字段在正式图库签名中绑定并传入ERP逐文件原构图复核，不能只在制作步骤临时放行。existing-single-main-first-output-framing-v1只复用单色任务真实首次输出：其原保真/结构/图案/颜色须全部通过，唯一失败为已复现的低分辨率衣料识别；第二次生成及失败、原一次纠正、原图分析三次记录均完整保留。选择首次输出须原提供方completed与字节SHA核实，唯一后继仅新增一次本地取景和一次新文件完整独立质检，不再生图、不重评未改变旧图刷通过、不得递归；失败仍阻断。当前真实样本原构图门禁通过，120项图片/图库/ERP/导出及162项自动化检查通过；实际新文件独立质检另记。

2026-11-27 existing-framing-qc-connect-recovery-v1：已完成自动取景但独立质检尚无结论时，仅对原诊断证实单候选上游Connect连接前失败的任务提供一次质检传输接续。核实原错误ID/接口/消息、原提供方完成、商品及真实颜色来源、原构图门禁和实际字节SHA；同一图只新增一次完整独立质检请求，不做取景/原图分析/生成，不重置原失败及次数。任何已返回结论、读响应失败、多候选失败、未知提交或再次恢复均拒绝；确定性requestId沿原失败任务对账。58项图片恢复、旧取景、纠正、正式图库、ERP和导出检查通过，真实质检结果另记。

2026-11-27 explicit-one-extra-single-colour-main-v1：在明确用户授权下，对已完成首次加一次纠正的真实单色主图提供唯一第三次生成；沿用原图分析合同，不请求新分析，绑定同款色样和原失败提供方ID。复用原正式额外纠正接口及确定性ID，新模块独立验证单图/原两次记录/一次纠正/原提供方完成；第四次、未知和取景后继不能作为新父任务。完整原独立质检与自动原尺寸取景，保留全部失败和累计次数。无授权不自动新增。36项真实样本/有界纠正/重复提交对账/旧七图路径/正式图库检查通过，真实第三次结果另记。

2026-11-27 new-real-source-evidence-review-v1：原单色主图有明确质检失败且出现已登记的同供应商同色其他角度原片时，可对固定成图字节执行唯一一次新证据复核。不再生图或请求原图分析，不修改原参考/细节合同及累计生成次数；原失败完整保存在evidenceReviewHistory。新增原片绑定当前商品/来源/主色样/真实上传SHA，进入独立质检真实图片列表；主原片仍是中性颜色和细格纹锚点，不允许用场景暖光放行偏红偏深。原全部结构/图案/颜色flags与构图阈值不变，任一失败仍阻断；未知响应不重发，不可换证据重复复核。按原提供方ID确定唯一请求，原七图及无新增证据路径保持兼容。55项检查通过，实际复核及发布状态另记。

2026-11-27 original-source-main-v1 / verified-source-pixel-main-v1：用户要求主图锁真。新服装套图白底位默认保留真实原片，仅自动方形取景及等比Lanczos，不调用主图生图；原姿态、配饰造型和800px等原图清晰度限制如实保留。当前源背景须已为中性白底，否则独立检查阻断，不偷偷重绘或伪装背景替换。旧requestId和恢复历史沿原policy，细节/种草原模板与真实尺码既有流程继续。现有失败单色可沿sourceMainRecovery建立唯一原片派生，所有原生成/失败/分析次数保留，不伪造AI提供方回执。source_main_geometry只移除有独立人体/衣料负证据、远离主体、面积有界的极小噪点，附近细纤维、语义支持及不确定分量保护。源选区/叠图/实际成图需Codex独立核实全部选区归属、排除物和完整可见商品；之后才可注册新account-local source-main-measurements。v9绑定源图、源mask、保守映射mask、精确crop/scale及输出SHA，并通过原25%服装占比及.85/.65内容边界阈值；不是将旧mask覆盖率直接当通过，也不套用无模特upper签名。完整保真/结构/图案/颜色质检另行执行，任一失败仍阻断。图库明确verified_supplier_photo_derivative来源，输出JPEG85须逐字节等于指定无缩放编码后绑定派生测量，导出/ERP沿相同账号原证据复核。76项图像/来源/噪点/签名/JPEG/账号隔离/原图库/ERP/导出测试、162项自动化、TS构建和原黑色七图回归通过。真实新原片核实与美英发布结果另记。

2026-11-27 原片主图上下文与一次选区接续：当前用户明确改为保留原片姿态/可见造型，旧生成简报中的重新摄影/去包要求只保存在sourceMainOriginalBrief历史；当前原片派生按SOURCE_BRIEF独立检查。既有原片任务仅在原身份/结构/图案/颜色和构图全部通过、唯一剩余为旧生产要求冲突且旧请求尚无新brief策略时，可沿sourceMainContextRecovery对固定字节做一次完整复核；原mask核实和失败全部保留，任何实际保真/构图失败、未知、递归均拒绝。真实来源proof仍指向原生产/原mask记录，当前合格任务单独绑定最终完整质检，不把失败任务改通过。v2连通域只在极小面积及严格双语义非目标支持下排除近缘单/双像素误选，保留目标语义细部；只作用保守测量mask，交付原片RGB不变。已明确失败且没有成图质检的旧v1选区最多一次sourceMainSelectionRecovery，实际输出SHA必须与原照片完全相同，再核实新mask及完整成图；任何失败不递归。当前海军蓝旧14点纠正为16点，真实2像素目标分量保留，交付SHA完全相同；95项测试和162项自动化通过，真实复核结果另记。

2026-11-27 source-photo-main-shot-v1：补齐原片主图生产方法的分镜适配。原摄影分镜只作为历史保留，当前白底shot.scene/camera使用实际原片姿态、可见造型、精确自动取景和等比缩放；保留真实观察、源图编号、原始细节锚点，不改变商品事实。produce原地更新当前shot并同步task.plan，防止调用方把旧去包/重绘场景写回结果。普通新用户brief仍参与完整质检，明确不兼容的额外要求不会被默认为已完成。唯一残留旧去包分镜且真实保真/颜色/格纹/构图全部通过的旧原片任务，可沿sourceMainPlanContextRecovery对固定字节做一次完整复核；保留原简报修复、分镜冲突及其累计质检，递归、未知、真实保真失败拒绝。原片来源验证逐层核对当前合格任务和原生产证书父链，不伪造AI提供方、沿用失败通过签名或修改照片。111项图像/分镜/来源/有界接续/旧图库/ERP/导出检查通过，实际复核另记。

2026-11-27 bound-skirt-catalogue-v2：usSkirtFacts正式接续扩展同源A字中长格纹裙。逐品核实来源URL、真实供应商型号、当前原始title/attributes与冻结sourceFactsSHA，按明确高腰/中长/复古风/格纹映射High Rise/Midi/Vintage/Plaid。未提供闭合方式时仅在真实schema允许自由文字时写Not specified，标注physicalMechanismClaimed:false，不猜套穿或拉链，存在实际声明/冲突则阻断。普通纺织裙的not_applicable为卖家目录声明，保留supplierVerified:false和普通服装依据，不推断材质比例/认证；电池、电热、化学或防护声明拒绝。原US schema在本地失败且尚无保存/发布意图时，保存失败preparedInput/attrs/schemaValidation历史后重新编译派生值；已保存、未知请求和已刊登均不得清空。59项Python、47项原US/美英工作流回归及原始真实SKIRT schema父体+25子SKU离线校验通过，不代表Amazon已受理。


2026-11-28：`publication_skirt_attributes.py` 与 `ego-skirt-attribute-repair.mjs` 提供独立 `repairSkirtAttributes` 原美国SKIRT修复；只接受已确认同款完整成分和普通无电裙装声明，冻结原账号/刊登/子SKU/schema/源指纹及旧失败。仅改fabric_type与batteries_required；完整schema及原图片Hash复核后一次原生保存、一次原刊登重试，未知只对账。不复用英国卫衣专用修复，不重传图片或建立新刊登。未保存的英国原复制草稿通过同一修订迁移已确认成分，保留旧美国输入与原资料冲突。


2026-11-28 original-white-rectangular-framing-v1：原片主图新增已为中性白底的横/竖照片支持。自动衣料和独立范围并集及3%安全边距必须已完整存在于真实原片内；只在取方形画布超出原照片边界处填白，原照片范围内RGB不擦除、不蒙版抠图、不重绘，之后统一等比Lanczos。source_main_rectangular记录源坐标、实际外加白色画布像素及方法，source_main_measurement从原mask/独立bbox完整重放几何和RGB、校验映射mask/输出SHA/JPEG85，旧方图证据路径不变。非白底、缺边、低清或完整性/25%/.85/.65/真实原图保真等任一原质检失败仍阻断；不降低原阈值、不重置旧任务/未知请求和调用次数。130项图片及直接图库/导出/ERP隔离检查、162项自动化检查通过；真实商品复测另记，不能用测试或排版成功冒充商品验收或刊登成功。


2026-11-28 source-foreground-to-white-v1：新服装套图可显式设置sourceMainBackgroundPolicy，在原片主图生产中用现有固定BiRefNet前景alpha自动移除场景背景，原衣料核心RGB不重绘、不换色；非默认回退，不改变旧请求。独立核实真实衣料mask、整个人物前景alpha、白底合成与完整商品bbox，再按原安全边距及原构图门禁取景。source_main_cutout独立封装，source_main_measurement新增真实前景来源证书，逐一核对账号/原RGB/固定模型/worker回执/alpha/合成/精确几何/PNG及JPEG85字节。最终完整原图保真、模板、结构颜色及25%/.85/.65质检保持；不伪造AI提供方回执。现有同原图主图、手工蒙版、恢复和复用字段拒绝混用，原调用及未知状态不重置。154项图片/来源/图库/导出/ERP隔离回归、15项JS意图检查与162项自动化检查通过；本地真实供应商原片仅完成无付费抠像试算，不等于正式商品独立质检或发布通过。


2026-11-28 explicit-cached-offer-refresh-v1：supplier_capture.request(url,refresh={requestId,captureId,capturedAt,reason})仅将当前账号已完成且版本相符的同一货源明确复查入原FIFO末尾；完整旧body及SHA保存在capture_events，原ID保留。持久请求重放只查询原采集，不再导航；新ID无法重放旧采集版本。原90秒、固定浏览器、账号隔离、全局active/paused/nextAt与未知对账不变，不通过改URL或重置gate重采。原普通request的queued/reading先返回原状态，防止workspace旧缓存覆盖正在复查的任务。33项原队列及复查/重放/账号/旧观察保留隔离检查通过；不代表真实新货源通过。


2026-11-28 verified-data-only-size-source-context-v1：原完整七图的前六张均有真实商品图索引、唯最后measurement-table-v1纯数据尺码位显式null时，size_plan_wire仅绑定已冻结primaryReferenceIndex作为旧接口上下文，明确不渲染该商品照片、不从它取尺码。原真实sourceEvidence/表数据完整保留，其他六图及原plannerProposal不变；通用照片缺引用、无表证据和旧预览版式仍拒绝。原完整策划仅此明确提交图片前格式失败可经reusePlanTaskId唯一接续，冻结原输入/模板/参考SHA/原图分析并原样继承，不重新调用原图分析或策划；递归、已产图/抠像/未知请求/手绘及另一个同源任务均拒绝。首次生产及所有独立质量/模板/结构/颜色/构图检查照常执行，不继承QA通过。158项图片/图库/导出/ERP及真实原策划离线重放、16项JS意图检查通过；真实成图与发布另记。


2026-11-28 foreground-matte-vs-conservative-measurement-context-v1：明确独立检查中保守衣料测量mask与实际整前景抠像alpha的不同用途，全部被计数像素仍须为真实衣料，真实白底合成仍须保留所有源可见商品并经完整最终QA。原ATR/皮肤/发丝/配饰保护、原25%/.85/.65门槛与安全边距无改动。唯一旧失败可沿原sourceMainContextRecovery在原图/mask/alpha/白底字节及worker谱系全部相同时核对用途一次，旧失败和累计1+1检查保留；实际白底损伤、非归属选区、其他失败/未知或递归均拒绝，不伪造QA。188项图片/回执/图库/导出/ERP隔离回归通过；当前原片02另外实测宽度62.5%低原65%，不提交此旧图的新复核刷过，改查真实同款其他完整展示原片。

2026-11-28 backend-measured-tail：次数耗尽接续的原稿重建，在去重后不足原200字符时，从已选且有实际月搜索量、已事实支持的关键词按原顺序只补够所需未用token，过滤重复及关系停用词；原200–250字符/249UTF8字节门槛不变，原词不删除，不填新商品事实或虚构需求，不发新模型请求。新增前后SHA及追加token台账。126项文案/原九回执/三次返修/有界接续/原格式和任务隔离回归通过；有界额外修订仍须按当前任务许可执行，未提交不得声称文案或发布通过。


2026-11-28 source-main-product-instance-selection-v1：新原片前景白底请求冻结商品实例选区策略，复用现有automatic_garment_selection的同账号Codex自动定位、固定本地分割、原保护与独立复核，不再把所有上衣类别当作当前商品。首次最多2次内部尝试；旧完整七图仅在已确认其他衣物误选、真实白底/完整商品均通过且尚未产图时，通过原sourceMainSelectionRecovery唯一接续1次，继承原同款分析和完整分镜，归档原mask/检查和累计次数。未知、真实白底损伤、其他失败、递归或同原片已有实例生产拒绝。主图不重绘，25%/.85/.65/原安全边距和最终完整QA不变。277项图片、自动选区、图库、导出和ERP隔离检查通过不代表真实商品验收。

2026-11-28 普通女士开衫真实供货S/M/L/XL与实际拟售SKU完整对应时，publication_apparel_source允许依据普通款及真实绑定供货作Standard目录分类推断，来源明确inferred_workbench_classification，不冒充厂家声明或人体测量。原S–XXL规则及特殊尺码、冲突和缺证据阻断不变。38项分类/刊登事实检查通过；不回写旧冻结刊登。


2026-11-28 listing_measurement_audit：普通五点审校区分有来源、直接帮助选码的手工测量误差说明与内部缺资料/Listing限制凑字数；仍逐条核对真实依据、重复、偏题和所有原门槛，不设句子白名单。原3次返修及第4次局部修订/完整审校均已返回且唯一争议为手工测量说明时，可在用户明确追加一次审校授权后，经原continue-exhausted-review的reviewOnly:true执行1次全五点审校，新增修订/初稿/润色0次。冻结原11回执SHA/账号/任务/事实/文案/模型及原修订稿摘要，未知或输入变化阻断、同意图只读重放；全部原检查通过才由原事务应用，失败仍停原任务。133项文案、真实回执离线重建、原格式/任务与有界调用隔离检查通过，不代表真实新审校或商品发布。


2026-11-28 source-main-authorized-extra-instance-once-v1：仅在用户明确额外一次许可后接续原实例选区已完整返回的单次失败。核对同账号原图像素、原计划和独立复核签名/完整返回及同商品真实源SHA，把原独立复核作为现有LocalBackend.prior_independent_review证据，使原双证据实例保护在本次生效，不删原保护。只追加1次自动计划和独立选区检查，原真实同款分析/整套策划0次；所有主图最终核实、原构图和完整QA仍执行。不接受手工点/蒙版，不复用未知，按同源唯一额外记录阻止递归/重置。原失败及总次数完整保留。133项图片、原回执及直接消费方隔离检查通过不等于实际成图或发布通过。


2026-11-28 source-main-conservative-measurement-handoff-v1：原已授权追加实例纠正的实际候选通过原数字门禁、独立复核仅漏选且无误选时，保留其整衣换色覆盖检查false；只沿唯一原任务接续尚未执行的主图测量/完整成图核实。原mask像素、真实源图、源/overlay检查输入及计划/审校完整回执签名逐项绑定，不增加选区尝试、原图分析、整套策划或主图生图。候选不是已通过选区，不伪造accepted；新的主图独立检查仍须确认所有计数像素仅为商品、实际白底保留全部衣料与前景，随后原25%/.85/.65/3%边距及完整保真/颜色/模板QA不变。任何误选/数值失败/未知/已提交主图核实/递归均拒绝。隔离检查195项通过不代表真实商品过检或发布。


2026-11-28 原片主体证据支持真实分离衣片：当最大单块不足原5%时，只汇总每块至少50像素/源图0.01%且人体/衣料两个独立模型各80%支持当前类别的实有分量，再执行同一原源图5%门槛；不按框面积或猜测补像素。原小噪点独立排除规则、上限、实际测量核心、25%/.85/.65及3%安全边距保持。仅已明确在本地组件检查失败且主图独立核实未提交的原用途接续，可唯一重放此本地步骤，源图与原mask候选摘要不变，不增加选区/分析/策划/生图或重复主图审校。原失败与换色覆盖false留存，新主图独立归属/完整性及全部最终QA仍必须通过。隔离回归通过不是实际商品验收。



2026-11-28 listing_target_after_audit：用户明确追加局部修订及完整审校许可时，沿原文案任务核对原12回执SHA、原追加审校、事实、模型及不变原稿，唯一追加一次指定五点修订与一次全五点审校。当前历史4次修订/6次审校完整保留，provider的原有界完成器按实际历史数记新累计5次修订/7次审校，原旧路径仍默认3+1。其余四条及标题、描述、后台词等均冻结，不重新初稿或润色；未知只对账，任何新问题不继续循环。完整原事实/长度/语义/关键词/格式检查通过才由原事务替换，隔离检查不等于真实过检或发布。



2026-11-28 source-main-uncertain-measurement-island-once-v1：用户明确许可后，仅从当前账号原主图独立归属不确定结论的精确源像素小区间，自动排除其唯一断开的测量小片。区间≤256像素，分量≤256且≤源图0.01%，完整分量必须位于原审校指出的区间；客户端不接收坐标或蒙版，不把不确定当作布料或放行。其余mask不变、不得新增计数像素；实际前景alpha/白底合成SHA须与旧图完全一致，若变化即在模型前停止。保留原false检查与累计次数，只追加一次主图独立归属核实，之后完整原保真/颜色/模板/25%/.85/.65/3%安全边距检查仍须通过。未知、实际服装损伤、超预算或递归拒绝；隔离回归不代表商品过检或发布。



2026-11-28 verified-owned-source-union：只对已经独立确认所有计数像素属于商品、源/蒙版/几何/成图SHA严格重放通过的真实原片测量，按全部实际不透明衣料像素求并集面积与真实bbox，修正最大单片漏计敞开前襟；不按包围框填面积、不加入新像素，原25%/.85/.65/3%门槛不变。v10标记新计数方法。原语义完整通过、唯一v9技术失败为GARMENT_TOO_SMALL且相同像素新计数通过时，可保留原独立语义回执重算技术聚合，旧失败存历史，不再次付费审校、不重画商品。原七图仅第1图已返回、第二图本地完整指令>12000且未有提供方日志时，continueSourcePromptFormat沿原任务唯一接续第二图起，原分析/分镜/失败及次数不重置。Codex Tools精确本地路由且已配置GPT Image模型的输入采用官方32000字符/16参考图规范，完整原模板、原事实、当前分镜及原要求原字节提交；其他路线保留12000/4，文档https://developers.openai.com/api/reference/python/resources/images/methods/edit。接口输入规格不是质量放宽；全部单图/整套/模板/颜色/尺码及原图库/ERP门禁保持，隔离检查与真实离线重放不等于发布成功。



2026-11-28 局部修订目标指令修复：provider.exhausted_repair_instruction统一从实际已授权targetBullets构造系统指令及响应schema，模型调用前再断言冻结指令完全一致；旧有效目标指令原字节兼容。listing_target_after_audit不再继承旧目标5的系统指令。原错目标请求已完整返回且未进入审校/应用时，只有新增明确许可才能通过correctTargetInstruction唯一补正实际指定目标；原错误回执、原失败、原scope及累计5次修订全部保留，新一次计为累计6次，不冒称原调用未发生。仅使用原尚未执行的一次全五点审校，其他正文和四条冻结、完整原质检不变，未知/递归/已有目标修订不再付费。



2026-11-28 conservative-countable-source-garment-only-v1：只对新原片前景白底请求冻结明确面积测量用途；自动选点优先无歧义衣料内点，不为完整覆盖而强选包带/头发旁不确定细条。独立选区复核明确蓝色只是面积计数，漏计实有边缘记提醒，所有已计数像素仍必须属于当前商品，任何错误/不确定归属均false；原全部数值与硬保护不变。实际白底另须保留整件衣服及原25%/.85/.65/3%安全边距和完整QA。旧请求/换色覆盖失败不追改、不继承为通过；用途随视觉意图缓存。自动纠正对自有Codex32k输入同步使用真实接口上限，保留完整原要求/模板及失败flags，不压缩事实，不增加原每图一次纠正次数。continueAutomaticCorrectionFormat只接原本地长度校验失败、原成图提供方已完成、对应纠正提交日志为空且原一次纠正未使用的图位，沿原任务ID保留全部前序过检图片/原失败及次数，完成一次原自动纠正后继续剩余图位。真实种草图GARMENT_TOO_SMALL时采用已存在的收紧景别规则；原主体占比/结构/模板/颜色及整组三场景检查不变。未知、已开始、既有纠正或前序未通过均拒绝重发。隔离回归不表示真实过检。



2026-11-28 自动纠正输入格式接续修复：provider.poll使用原接口字典参数，完成回执绑定原商品及图位；以正式图库provider_checked复核原始模型输出URL和原始字节SHA，区分模型源图、排版中间图和交付图，不要求这些不同资产URL相同。仅接续已知未发送的原一次纠正；前序过检、失败及次数、未知提交阻断和所有原QA不变。159项离线检查及当前原任务零模型调用探针通过；不表示真实成图已通过。


2026-11-28 尺码工具保留来源测量说明：size_measurement_notes仅从冻结原文明确的manual measurement tolerance或manual1–3cm等文本提取同一范围；无依据不加默认，冲突阻断。shared_size_chart将说明交给measurement-table-v1排版，所有原列、行、单位及原图SHA保留；无注释旧版逐字节不变。continueSizeMeasurementNotes只接原确定排版首次遗漏该说明的完整七图，原尺码纠正未使用且原失败像素与v1确定排版逐像素相同；同任务只重排一次，零图片模型、一次原完整复核，旧失败与次数保留。authorizedLifestyleCompositionExtra仅接用户明确确认的原C37第三种草图唯一构图失败，在原两次生成、对应提供方/模板/源图及其他六图核实后冻结一次第三次生成，原参考顺序和完整原模板/商品事实不改；实际衣料占比原12%门槛不变，原首次/自动纠正和未知提交不重置，第三次仍不通过则停止。通过后另执行原三对差异检查。新入口在image_engine独立模块，账号/预算/回执仍沿原路线；离线检查不等于本款真实通过或发布成功。



2026-11-28 同任务种草图额外一次纠正的预检区分内部候选与正式交付：仅保留当前原任务已独立过检的原片主图时，完整重放source_main_measurement.verify并核对原商品图位、前景策略、证书、源和输出SHA与原成图质检，不要求整套此前已完成。仅用于明确授权、尚未提交的原第3次纠正，既有任何提交意图拒绝重发。正式image_engine_gallery的整套completed、原片完整来源与交付权限门禁完全不变。前次HTTP400在冻结前失败，无模型调用或额度消耗。72项离线检查及当前原任务零模型预检通过，不代表新种草图实际通过。


2026-11-28 原模板新设计组合保留真实原片主图来源：source_main_candidate_proof在内部接续中重放原片/alpha/蒙版/等比变换/输出SHA及独立核实，要求原图位已完整过检，不能把原片主图当AI提供方，不能要求正在修复的整套此前已完成。新组合逐字节复用原六图，并以sourceMainAssemblyProof绑定原任务及原行digest、真实新组合任务和冻结baseDigest。image_engine_source_main仅在新组合实际completed、原七图全部已检、三对差异完整通过、原来源任务/图位/全部主图数据完全未变且源证书重新核实后接受该来源；旧失败整套仍为needs_revision，不改历史状态或继承失败主图。没有组合证明的旧路径仍要求原任务completed。正式图库/导出/ERP仍执行原所有数值、结构、原模板、来源和账号检查；未完成组合、变更像素、失败图位、无差异审校及伪造来源均阻断。69项隔离回归通过，不等于当前七图或ERP发布已通过。



2026-11-28 来源衣料核心归属澄清：source_core_witnesses从已完成两轮且唯一numeric错误为independent_cloth_core_not_covered的原测量任务、固定原片/标签/原mask/保护及点精确重放原质量计算。只提出原mask恰好为0的源类别分歧连通块，固定ID与像素SHA；代理不画坐标、不改蒙版，不以候选mask本身证明归属。一次独立原图归属检查须完整逐块说明商品/非商品/不确定；任何商品或不确定保持原核心。仅独立确认背景/内搭等的原零mask块加入新的非商品保护证据，原硬保护不减，原mask逐像素不变，88%覆盖、点、域、保护和所有阈值不变；再做一次原mask完整独立核实。原两轮失败与四次视觉调用原样保留，新全局计划0、本地mask重算0、原图分析/策划0、主图生图0；原始数值失败不改为通过。原主图尚未开始的固定抠像、独立前景白底/衣料核实、自动几何、25%/.85/.65及完整成图质检随后正常执行。复核未知、缺项、误选/漏选或再失败停止，唯一派生意图幂等不重发。此策略仅用于保守面积测量，不用于换色、扩大选区或放宽实际图像检查；正式图库、账号、预算和ERP原门禁保留。离线重放不代表本款主图通过。



2026-11-29 明确授权的参考图生成式主图：仅单色、单张、无文字白底，当前账号真实同款目标色原图SHA必须已登记且真实子SKU完整，需明确referenceGeneratedMain.confirmed=true及逐色说明、maximumGenerations=2。默认仍走原片保真路线；没有新授权绝不自动重画，不能混用原片背景合成、换色、母版颜色变体或source-pixel证书。每商品每颜色唯一生成意图，改requestId不得清次数重发；初次加一次原自动纠正，原source_detail_contract、源结构/花纹/颜色、原25%/.85/.65及完整质量门槛不变。模型实际提供方回执与源图/原始输出保留。正式共享主图库只对该新政策补充明确的codex_reference_generated_main来源说明和sourcePixelsPreserved=false，旧记录口径及默认原片任务逐字节不变。技能工作台适配器只新增传递该明确授权字段，无新HTTP旧站入口。61项隔离回归及JS语法检查通过，不代表真实主图或发布通过。



2026-11-29 七图合并原图契约继承修复：新组合保留原同序原图契约；已存在缺失字段的明确新模板组合，仅通过不可变父/替换任务摘要、真实原图SHA、完整七图逐字段来源及原单图质检核实后，读取原契约用于正式图库验证。保留原任务、失败、生成和检查次数；不写通过、不新增模型调用、不修改像素、不降低质量/预算/账号门禁。正式图库记录契约来源证明，导出及ERP继续复核。


2026-11-29 拉链针织开衫SWEATER目录映射：仅对冻结同货源身份、普通服装分类、Acrylic blend、真实全前双向拉链和已核实罗纹领/插肩线/素针织/宽袖口一致的开衫，派生Zip-front knit cardigan款式及not_applicable目录分类，保留来源SHA、明确非供应商认证、无成分百分比。加热、电池、电气、化学及防护声明、重复或矛盾字段均阻断。按实际schema生成字段，仍执行父体和全子SKU原始校验/保存回读；保留旧失败并沿原任务继续，不换类目、库存或SKU。


2026-11-29 英国拉链针织开衫目录映射：复用同货源冻结的真实拉链、针织、衣领及袖口契约。按英国实际SWEATER schema补商品类型名、原美国已保存的manufacturer字面值（未核实厂家名称）、原Material外层、已有不防水经营默认及Knit目录分类（来源标题明确针织+冻结Body，注明推断而非原供应商工艺字段）。绑定来源SHA，拒绝危险功能、来源/枚举/国家冲突，不加入成分比例、不换SKU/草稿/图片、不降低21条原schema和保存回读门槛。
2026-12-05 `foreground_boundary_selection_recovery.py`接续原前景白底检查的背景误计：仅原实例选区上限为2、已用1且该轮独立通过、后续完整合成检查明确仅衣料mask计入背景及白底残背景失败，其余原商品完整性/源RGB/皮肤配饰保护均真、零成图零提交时适用。`resumeForegroundBoundarySelection`绑定原商品/原任务和明确接续说明；同ID保存完整原失败、请求及分镜摘要，只消耗原剩余第2次自动选区（最多新增分析+独立复核各1），不新增上限。新mask须原完整数值/独立检查通过，复用原固定抠像模型和缓存alpha，只按新独立mask重建原衣料核心保护，再做一次完整前景白底检查及原首次主图完整QA；通过后复用原七图分镜接续原未提交六图。`source_main_cutout.render_source`为原共用生产函数，无调用方坐标/手工蒙版、无源分析/策划/主图重绘。任何未知、再次调用、已用两轮、真实衣料损伤、皮肤误计、已产图或失败都不增加纠正。原失败与两轮视觉意图及当前检查分别保留，正式图库/导出/ERP沿原全部门禁。检查：`test_foreground_boundary_selection_recovery`和原foreground/source-main/image-engine回归；软件检查不等于商品通过。


2026-12-05 已授权原短稿单次审校：`listing_prepared_short_review.py`经原continue-exhausted-review的preparedShortReview入口，核对原九份SHA/账号/商品/模型/不变资料、末次padding引用和已批准中英文删除提案。仅第3条允许低于250字符，不新增初稿、润色或五点返修；同ID仅一次全五点审校，原三次返修、四次审校和失败保留。接续原未执行格式检查，原有界标题/后台词调用分别持久保存意图和响应，不改已审校五点；未知不重放。复核未知数量接续时按原证明派生初稿/润色用于重建，不改原回执。86项直接检查与180项automation检查通过，真实生产另记。
2026-12-06 原Amazon主图拒绝修复：`amazon_main_rejection_repair.py`冻结原账号、商品、原主图任务、原刊登100581/100588回执及实际失败SKU。仅此已证实平台拒绝允许原主图的新纠正任务；不改旧商用质检、失败、次数或已冻结发布输入。显式`source-foreground-to-white-v1`优先于商用原照片直通，保留原RGB和固定本地alpha。`foreground_compliance_frame_recovery.py`通过已有`resumeForegroundMainFraming`沿同一纠正ID修复近方形衣料的本地取景技术错误，复用已返回的原分析、真实衣料蒙版及实际前景复核；v2只允许原图外补白、统一整数缩放、完整衣料零丢失，确定性重放和新的独立纯白/无文字水印复核仍必需，未知审校不重放。正式图库按原contentSha256替换明确White handle并保留历史，母版及六张附图不变。`ego-main-compliance-repair.mjs`在实际原生保存请求上做源字段保留，仅改指定原子SKU的MAIN及对应locator；US在线记录的MAIN与六张附图分开保存，UK原刊登保持七图。原生控件完成布局且当前视口入口唯一后才建立写入意图；意图未知只查原ID。实际验收：IMP-US-B0HQCPSWYJ原US在线16062268/UK刊登15077570；White8SKU修复且全80原SKU/ASIN保留，美英真实家庭各80/80在售；新MAIN平台接收另行追踪，不由ERP受理推定。

2026-12-06 两件套原片完整范围：已有`compositionGarmentKind=set`由实际packageContentsEvidence.quantity=2及上衣/裤装两个来源组件冻结，不能由请求任意声明。`source_main_foreground_context.target_scope`将整套销售范围与保守上/下装计量子集分开；`source_main_cutout`在原独立前景复核中要求实际garmentBox同时包住完整上衣和裤腿/裤脚，记录额外真实setTopAndTrousersBoxComplete，finish再次核对此标志。原RGB、真实alpha、保守计量mask、解析类别和旧单件合同保持；不因名称中的“裤”把主图裁成单件，不新增重复视觉调用。测试`test_source_sold_set_scope`覆盖两件套范围、缺实际复核拒绝及单件兼容；真实过检另据实际原任务。

2026-12-06 `colour_variant_source_context.py`的原`clarifyColourVariantSourceContext`接续也支持尚无策划/图片提交的原七图母版。每张有序原参考都须有同货源、实际颜色、原SHA及可供子SKU绑定；异色只能为detail结构参考，目标外观颜色仅取primary0。现有原ID保存完整失败快照、原分析唯一回执及次数后，只增加一次带新真实颜色身份上下文的来源分析。不能删除真实结构冲突、替换原图或将颜色标签当同结构通过；独立观察仍可能拒绝。新增测试覆盖七图上下文、缺实际参考绑定拒绝及真实口袋结构冲突继续阻断。实际套装原4aaf930316b84c2bbc3be5a88a3df121已沿同ID完成此来源澄清，七图质量另据后续真实回执。

2026-12-06 商用原片留白与整数尺寸：仅当前原批、当前账号真实用户商用质检授权可显式选择`verified-foreground-compliance-frame-v2`，freeze保存sourceMainFramingPolicyAuthorization；未知或无授权拒绝。独立核实必须仍确认完整真实衣料/整套范围及干净白底。v2以最小0.5%边距自动取景、只在原片外补白、统一整数缩放；若整数放大超4096长边，仅自动扩大短边所含原场景/白色画布以同时满足1600短边与4096长边，不裁商品、不拉伸、不重画。几何和交付从原mask/alpha/RGB精确重放；旧v1及旧v2无需整数适配的回执保持相同字节。原七图已完整独立核实、仅旧3%外留白报错且零图片提交时，沿`resumeForegroundMainFraming`的原ID一次本地接续，保留旧失败/次数；新的主图独立复核通过并验证原证书后，仅继续原未提交六图，拒绝未知/已发送/真实缺衣料。50项直接源图、商用、颜色上下文和排版检查通过；实际母版4aaf930316b84c2bbc3be5a88a3df121的完整七图及三对同模特场景均已过检，当前其他真实颜色主图串行制作。

2026-12-06 `listing_supplier_scope_continuation.py`接续原抽样资料Listing：仅当前串行原档案、同源原父SKU/材质/包装/原图均保留，且逐色实际观察、供货行及实测尺码图字节/DOM来源完整时，通过既有`continue-exhausted-review`的`sourceFactsReconciliation`分支冻结当前输入。复用原已返回初稿和全部研究，不再初稿/润色；保存原任务完整快照、严格重放旧失败及全部原次数后，作一次有新真实供货范围的修订和实际审校。每次模型请求先保存意图、实际回执绑定新范围摘要；未知只对账，不因换requestId重发。仅新范围成功完成才允许按当前摘要应用，字段锁/版本冲突保留稿件，旧任务inputDigest与旧失败不改。
2026-12-06 `source_review_coordinates.py`仅机械适配实际独立复核返回的整组整数原片像素点：原计划仍只收0–1坐标，混合/小数像素/越界/含糊点拒绝；原复核JSON与失败不改，新审校仍须实际通过。`source_review_coordinate_recovery.py`通过`resumeSourceReviewCoordinateFormat`仅接续同ID的已证实第2轮本地读取失败：第一轮数值通过但独立失败、两轮计划及首轮复核均完整返回、第二轮未编译/未选区/未复核、无成图或未知意图。原缓存和整任务快照按SHA保留，完整重放两轮原计划和原首轮复核且请求摘要必须一致，不加分析，只用未使用的第二次独立复核；随后仍核实前景、白底、完整服装和主图，再继续原六图。旧错误、旧3次视觉调用及各次计数全保留，不换ID、不清空源图主图意图。
2026-12-06 选区缓存路径别名：重放已返回复核时，仅`internalConservation.newCandidateMaskPath`变化、其余完整请求及图像SHA一致，且新旧路径的实际PNG字节相同并吻合原候选摘要，才创建附有原签名/SHA的派生缓存回执；原始回执字节不改。坐标技术接续的首轮复核强制复用，路径之外任何差异在付费前失败。首次接续中误多返回的首轮复核保留真实第4条记录，不删次数；已证实该缓存路径故障且没有未知调用时，同ID保留完整故障快照后仅接续仍未运行的原第二轮检查。
2026-12-06 `commercial_garment_photo_frame.py`按既有用户商用标准处理真实上衣照片的内部测量蒙版失败：仅两轮数值过检、真实独立复核仅报头发/皮肤/造型衣物误计、无实际衣料漏选、无成图/未知请求时，沿原`reviewImagesForCommercialUse`接续。蒙版与失败全保留且不用来加工/认证照片。新增实际原片取景审查须给完整上衣框、原背景适合白底、取景内无水印和原模特保留的明确真值；自动取景保留原上边界、完整框与0.5%安全边，外加白底、等比缩放，不重画或涂改像素。新主图还须独立明确纯白/无文字水印及全部商用商品/颜色/同模特检查。图库/交付按新真实取景回执、原源SHA及逐字节重放绑定，不给失败蒙版发证，非上衣、真实错商品、无实测、未知调用不适用。
2026-12-06 后续真实各色单主图可显式选`sourceMainFramingPolicy=commercial-source-garment-photo-frame-v1`：仅单白底上衣、有当前账号真实用户商用授权，仍走同原图唯一任务门禁、原来源及结构检查。先实际核实完整上衣/原白背景/无水印取景，后实际完整主图复核；无内部计量或换色需求时不重复付费计算已知不必要的衣料测量mask。来源证书如实标原片裁取/等比/外加白画布且未重画，非默认前景抠像证书。旧任务仍沿原ID，不能用新字段重建或改原请求。已返回取景若唯一问题为实际非商品短裤造型说明，`resumeCommercialPhotoFramingFormat`保留旧失败和实际原框，只作本地接续，最终主图仍独立检查纯白及无水印；不改原模型回执或伪造人工通过。
2026-12-06 新单白底取景兼容原counts完整格式：white=1、其余已知图种=0与仅white=1等价，原请求不删字段、不改SHA。若原单主图在任何取景/生图意图之前仅因该等价格式检查失败，沿原`reviewImagesForCommercialUse`接续，保留原sourceMainProductionStarted及完整失败快照，复用原来源分析和策划，只做原未提交的取景及完整主图复核。不重建同源任务或重发原模型分析。
2026-12-06 `returned_size_source_binding.py`为已完成原七图补录真实尺码来源元数据：只接受原request尺码列、全部数值、单位及来源URL与当前实际供应商尺码证据逐项相等、原第7图是同一原始chartHash的确定排版、实际数字复核通过且无旧sourceEvidence时适用。实际源图字节/SHA、原货源DOM、下载回执和工作区路径闭合后，沿`bindReturnedSizeSourceEvidence`同ID追加证明，零新模型/生图。原请求、sizeDataSha256、原图与原QA逐字节不改；图库只借该新证明核对来源，原确定排版仍按原chartHash重放，并将补录证明另纳入正式图库签名。错误数字、来源不一致、非确定排版、旧已有来源冲突及改动后图片均拒绝。
2026-12-06 `publication_womens_half_zip.py`通过原`usSweatshirtFacts`入口接续已冻结的女士立领半拉链上衣：同货源url/title/attributes摘要、原厂家货号、Women档案与冻结标题、立领/宽松/长袖/套头半拉链/无帽及100%涤纶均须一致。`ego-womens-half-zip.mjs`只按实际US SWEATSHIRT schema的已有枚举映射Collared Neck、Loose、普通无电纺织品not_applicable分类，明确DG为目录推断而非供货认证；不新增性别、电池、织法或性能事实。仅原美国保存前且真实全schema检查失败的原任务可追加，完整旧输入、原失败与次数保留，之后原41条schema/原草稿保存回读及授权门禁照旧。旧男士quarter-zip/连帽卫衣分支保持独立。

2026-12-06 英国同货源女士半拉链上衣织法缺项：`publication_unspecified_sweatshirt_weave.py` / `ego-unspecified-sweatshirt-weave.mjs`只沿原`ukSweatshirtWeave`入口接续原已复制、尚未保存的GB SWEATSHIRT草稿。当前真实货源全文及冻结属性均无织法、无已有经营默认，且实际schema明确允许不受枚举限制的自由文字时，才能声明`Not specified`；记录supplierVerified:false、actualWeaveKnown:false及declarationOnly:true，不推断Knit/Woven，不伪称用户或供应商确认。绑定当前货源全文SHA、原商品/型号/属性SHA、原美国受理及真实GB schema；原失败归档。完整父子schema、原草稿保存回读、真实平台回执和父子关系核验仍须通过；平台不接受则按原ID处理。

2026-12-06 原成功Listing补全实际颜色尺码：`listing_applied_supplier_scope.py`通过原`sourceFactsReconciliation`入口绑定`appliedSourceReceiptId`，只对当前仍为原已应用稿、真实供货范围已变化的原任务追加一次规格修订和正常审校，不重做初稿或润色；原成功稿、旧审校次数及回执完整归档。当前真实逐色行、原父SKU/来源/材质/包装和尺码图字节必须一致。失败或未知任务不适用此分支。

2026-12-06 原七图旧规格/不同模特方案接续：`image_supplier_scope_continuation.py`的`reconcileOriginalImageSupplierScope`仅适用尚无成图/提交、两次内部计量都只报衣料核心未覆盖且独立泄漏均为搭配内层、全部四份分析已返回的原上衣任务。保留原请求/分镜/失败/次数，绑定当前真实全色全码和尺码原图，沿同一ID追加真实AI分镜更新完整尺码及同模特；原照片和五张原模板字节不变。明确CDN同文件`_.webp`编码变体须真实观察、验证字节/同尺寸/小编码差异，不能以同商品名或相似照片替代。后续`commercial_foreground_photo`只用固定本地前景alpha与原RGB，不使用或批准旧计量mask；完整商品、同一可见人物、颜色、纯白和无水印须重新真实复核。不能将内部mask失败改成通过，也不重置未知模型或成图次数。

母版七图及整组人物检查真实通过后，其余真实颜色可显式选择`commercial-original-foreground-photo-v1`的单主图策略。仅当前商用品质授权、upper单白底位、已正式prepare-variant-source且绑定当前原子SKU的supplier_product_image适用；source_main_cutout仍保留同原图旧任务去重与未知不重发门禁。固定本地前景alpha和真实原RGB清理背景，独立MAIN复核必须明确纯白、无水印及正确实际商品/颜色/人物；不生成商品、不换色、不做其他颜色附图。原失败任务仍只能沿原ID，不可通过此新策略另建任务避开失败。

2026-12-06 US SWEATER空旧类目路径的必填修正：`ego-bound-womens-polyester-pullover.mjs`从冻结的本款标题及小标题明确Women、Style套头衫、100%Polyester、同货源URL/属性SHA/货号以及ordinary_apparel分类推导Womens/female/Adult和普通无电纺织品not_applicable。必须逐项匹配实际US/en_US SWEATER schema及目的市场，不依据相似款或空旧类目路径猜测；DG明确为目录分类推断、supplierVerified:false。只补这四项，不猜版型、领型或织法，不改原尺码值。`ego-us-draft`在保存前全父子schema检查，并持久化推导依据；原失败进入attributeCompilationHistory。可直接同步publisher JS后在下一原流程调用生效，不为此重启Python服务。标准schema预检不代表Amazon接受或在售。
