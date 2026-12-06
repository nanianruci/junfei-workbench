const competitorMarketplaces=[['US','美国'],['CA','加拿大'],['MX','墨西哥'],['BR','巴西'],['UK','英国'],['DE','德国'],['FR','法国'],['IT','意大利'],['ES','西班牙'],['NL','荷兰'],['SE','瑞典'],['PL','波兰'],['BE','比利时'],['IE','爱尔兰'],['TR','土耳其'],['JP','日本'],['IN','印度'],['AU','澳大利亚'],['SG','新加坡'],['AE','阿联酋'],['SA','沙特阿拉伯'],['EG','埃及'],['ZA','南非']];
const competitorEnhanceBefore=enhance;
enhance=function(){competitorEnhanceBefore();if(view==='listing')mountCompetitorResearch(document.querySelector('.grid').parentElement,document.querySelector('.grid'));};
function mountCompetitorResearch(parent,before=null){
 const p=product();
 const section=document.createElement('section');
 section.className='panel box';
 section.style.marginBottom='22px';
 section.innerHTML='<h2>已存竞品与关键词</h2><p class="sub">勾选要用于 Listing 的关键词。缺少资料时，可从产品档案导入选品资料包。</p><label style="display:block;margin:12px 0">来源站点 <select id="competitorMarket"></select></label><p id="researchStatus" role="status"></p><div id="researchResult"></div>';
 parent.insertBefore(section,before);
  const dossier=selectionDossierView(p,market);if(dossier)section.prepend(dossier);
 const site=section.querySelector('#competitorMarket');
 const markets=new Map(competitorMarketplaces);
 for(const code of new Set([market,...Object.keys(p.competitorResearch||{})])){
  site.add(new Option((markets.get(code)||code)+'站 · '+code,code));
 }
 site.value=market;
 const draw=()=>{
  const report=p.competitorResearch?.[site.value];
  section.querySelector('#researchStatus').textContent=report?'':'该站点没有已保存的竞品资料。';
  section.querySelector('#researchResult').replaceChildren();
  if(report)drawResearch(report,p,site.value);
 };
 site.onchange=draw;
 draw();
}
function seedSourceLabel(source){return source==='product_facts'?'（已确认商品词）':source==='reverse'?'（反查词）':'';}
function drawResearch(report,p,targetMarket){const container=document.getElementById('researchResult');if(!container)return;container.replaceChildren();const status=document.createElement('div');status.className='notice';status.style.marginTop='16px';status.textContent='竞品来源：'+(report.market||targetMarket)+' 站。'+(report.warnings||'');container.append(status);if(report.reviewReport){const rr=report.reviewReport;const info=document.createElement('p');info.className='notice';info.textContent=rr.samples?.length?'评论样本 '+rr.samples.length+' 条 · '+(rr.analysis?'联合分析完成，请到下方查看评论洞察':rr.analysisError||'评论分析未完成，样本已保留，可单独重试分析'):'评论获取未完成：'+(rr.error||(rr.sources||[]).map(x=>x.asin+' '+(x.error||'无正文')).join('；'))+'。原评论数据保留，关键词结果可正常使用。';container.append(info)}for(const source of report.sources||[]){const details=document.createElement('details');const summary=document.createElement('summary');summary.textContent=source.asin+' · '+((source.status==='ok'||(!source.status&&Boolean(source.title)))?'已读取：'+(source.title?'标题 / ':'')+(source.bullets||[]).length+' 段五点 / 描述 '+(source.description||'').length+' 字符'+(source.keywordData?' / '+source.keywordData.length+' 个反查词':''):'读取失败');details.append(summary);const text=document.createElement('p');text.style.cssText='white-space:pre-wrap;margin:12px 0';text.textContent=(source.status==='ok'||(!source.status&&Boolean(source.title)))?[source.title,...(source.bullets||[]),source.description||'描述未提取到（可能位于A+或页面限制）',...(source.limitations||[])].join('\n'):source.error;details.append(text);container.append(details)}const strategy=document.createElement('p');strategy.style.cssText='white-space:pre-wrap;margin:16px 0';strategy.textContent=report.structure||'';container.append(strategy);for(const entry of report.mining||[]){const info=document.createElement('p');info.className='sub';info.textContent=(entry.searchRange?'五点定向挖词（月搜 '+entry.searchRange.join('–')+'）':'关键词挖掘')+' · '+entry.seed+seedSourceLabel(entry.seedSource)+'：'+(['ok','partial'].includes(entry.status)?'已读取 '+entry.items.length+' / '+(entry.total??'未知')+' 个拓展词（'+(entry.pages||1)+'页）'+(entry.error?'；部分读取失败：'+entry.error:''):entry.error||'查询失败');container.append(info)}const keywords=selectionKeywordView(report,p,targetMarket);const counts=document.createElement('p');counts.className='sub';counts.textContent='共 '+keywords.length+' 条关键词记录，已选 '+keywords.filter(k=>k.selected!==false).length+' 个。未选词默认不用于生成，可手动勾选。';container.append(counts);const sortLabel=document.createElement('label');sortLabel.style.cssText='display:block;margin:12px 0';sortLabel.textContent='关键词排序：';const sort=document.createElement('select');sort.innerHTML='<option value="default">模型推荐顺序</option><option value="desc">月搜索量：高到低</option><option value="asc">月搜索量：低到高</option><option value="purchases">购买量：高到低</option><option value="purchaseRate">购买率：高到低</option><option value="trafficPercentage">竞品流量占比：高到低</option>';sortLabel.append(sort);container.append(sortLabel);const tabLabel=document.createElement('label');tabLabel.style.cssText='display:block;margin:12px 0';tabLabel.textContent='关键词页面：';const tab=document.createElement('select');tab.innerHTML='<option value="all">全部关键词（含未选词）</option><option value="selected">已选关键词</option><option value="unselected">未选关键词</option><option value="reverse">反查词</option><option value="mining-new">拓展新增词</option><option value="bullet-mining">五点定向挖词</option>';tabLabel.append(tab);container.append(tabLabel);const table=document.createElement('table');table.style.minWidth='1180px';table.className='keyword-metrics-table';const header=document.createElement('tr');for(const name of ['选用','关键词 / 长尾词','来源 / ASIN / 挖词核心词','建议位置','月搜索量','购买量','购买率','竞品流量占比','自然排名','数据月份','当前文案覆盖']){const th=document.createElement('th');th.textContent=name;header.append(th)}table.append(header);const copy=state.copy[p.id+'-'+targetMarket]||{};const normalize=s=>' '+String(s).toLowerCase().replace(/[^a-z0-9]+/g,' ').trim()+' ';const renderRows=()=>{table.querySelectorAll('tr:not(:first-child)').forEach(row=>row.remove());const sorted=keywords.map((k,index)=>({k,index})).filter(({k})=>tab.value==='all'||(tab.value==='selected'&&k.selected!==false)||(tab.value==='unselected'&&k.selected===false)||(tab.value==='bullet-mining'&&k.bulletMiningSeeds?.length)||(tab.value==='reverse'&&k.origins?.includes('竞品反查'))||(tab.value==='mining-new'&&k.origins?.includes('关键词挖掘')&&!k.origins?.includes('竞品反查')));if(sort.value!=='default')sorted.sort((a,b)=>{const volume=k=>Math.max(...(k.metrics||[]).filter(m=>m[(['purchases','purchaseRate','trafficPercentage'].includes(sort.value)?sort.value:'searches')]!==null&&m[(['purchases','purchaseRate','trafficPercentage'].includes(sort.value)?sort.value:'searches')]!==undefined).map(m=>Number(m[(['purchases','purchaseRate','trafficPercentage'].includes(sort.value)?sort.value:'searches')])).filter(Number.isFinite),-1);const av=volume(a.k),bv=volume(b.k);if(av<0)return bv<0?a.index-b.index:1;if(bv<0)return -1;return sort.value!=='asc'?bv-av:av-bv});for(const {k,index}of sorted){const row=document.createElement('tr'),cell=document.createElement('td'),checkbox=document.createElement('input');checkbox.type='checkbox';checkbox.checked=k.selected!==false;checkbox.setAttribute('aria-label','选用关键词 '+k.phrase);checkbox.onchange=()=>{p.competitorResearch[targetMarket].keywords[index].selected=checkbox.checked;persist()};cell.append(checkbox);row.append(cell);const coverage=[['title','主标题'],['highlights','商品亮点'],['bullets','五点'],['description','描述'],['terms','后台词']].filter(([f])=>normalize(copy[f]||'').includes(normalize(k.phrase))).map(([,label])=>label).join('、')||'未覆盖';for(const value of [k.phrase+' | '+(k.translation||'待翻译'),[...(k.origins||[]),...(Array.isArray(k.sourceAsins)?k.sourceAsins:[]),...(k.miningSeeds||[]).map(s=>'核心词：'+s+seedSourceLabel(k.metrics?.find(m=>m.seed===s)?.seedSource)+(k.bulletMiningSeeds?.includes(s)?' · 五点定向':''))].join(' · '),k.placement,keywordMetricCell(k,'searches'),keywordMetricCell(k,'purchases'),keywordMetricCell(k,'purchaseRate',true),keywordMetricCell(k,'trafficPercentage',true),keywordMetricCell(k,'naturalRank'),[...new Set((k.metrics||[]).map(m=>m.month||m.updatedTime).filter(Boolean))].join(' / ')||'—',coverage]){const td=document.createElement('td');td.textContent=value;if(row.children.length>=4&&row.children.length<=9){td.classList.add('metric-number');td.title=(k.metrics||[]).map(m=>(m.asin||m.seed||'挖掘词')+'：月搜 '+(m.searches??'—')+'；购买量 '+(m.purchases??'—')+'；购买率 '+formatKeywordRate(m.purchaseRate)+'；流量占比 '+formatKeywordRate(m.trafficPercentage)+'；排名 '+(m.naturalRank??'—')+'；'+(m.month||m.updatedTime||'')).join('\n');}if(row.children.length===1)td.classList.add('keyword-phrase');row.append(td)}table.append(row)}};sort.onchange=renderRows;tab.onchange=renderRows;renderRows();const wrap=document.createElement('div');wrap.className='tablewrap';wrap.append(table);container.append(wrap);const note=document.createElement('p');note.className='sub';note.textContent='覆盖采用完整词组匹配，不是亚马逊收录判定。指标来自已保存的选品资料。数字按同词各来源最大值展示，自然排名取最佳值；鼠标悬停数字可查看各来源原始值。购买率为关键词市场指标，不是本产品或竞品ASIN转化率；未返回不等于0。流量占比仅反查词有数据时展示。后台词可能按单词拆分。生成仍需核对类目规则和产品事实。';container.append(note)}

// Fold lengthy listing sections while keeping editable copy easy to reach.
const listingFoldState=new Map();
const beforeListingFolds=enhance;
enhance=function(){beforeListingFolds();if(view!=='listing')return;const root=document.getElementById('content');for(const notice of root.querySelectorAll(':scope > .notice')){if(notice.textContent.startsWith('采集资料已自动填入产品信息'))notice.remove()}let index=0;for(const section of [...root.children]){if(section.classList.contains('titlebar')||section.classList.contains('market-switch')||section.classList.contains('actions')||section.id==='listingGenerationProgress'||section.tagName==='DETAILS')continue;const isGrid=section.classList.contains('grid');const heading=section.querySelector('h2');const label=isGrid?'产品信息与文案':section.dataset.foldTitle||heading?.textContent?.trim()||(section.querySelector('a')?'来源链接与采集原文':section.classList.contains('notice')?'说明与资料提示 '+(++index):'');if(!label)continue;const key=product().id+'|'+market+'|'+label;const fold=document.createElement('details');fold.className='listing-fold';fold.open=listingFoldState.has(key)?listingFoldState.get(key):isGrid;const summary=document.createElement('summary');summary.textContent=label;section.before(fold);fold.append(summary,section);fold.addEventListener('toggle',()=>listingFoldState.set(key,fold.open))}const toolbar=document.createElement('div');toolbar.className='actions';toolbar.style.cssText='margin:0 0 16px';const jump=document.createElement('button');jump.className='btn';jump.textContent='跳到文案字段 ↓';jump.onclick=()=>{const grid=root.querySelector('.grid'),fold=grid?.closest('details');if(fold)fold.open=true;grid?.scrollIntoView({behavior:'smooth',block:'start'})};toolbar.append(jump);root.querySelector('.market-switch')?.after(toolbar)};

const beforeBilingualEditor=enhance;
enhance=function(){beforeBilingualEditor();if(view!=='listing')return;const p=product(),copyKey=p.id+'-'+market;const copy=state.copy[copyKey]||defaults(p);const legacy=copy.zh||'';const parsed={};const markers=[...legacy.matchAll(/(标题|五点描述|五点|卖点|产品描述|描述|后台搜索词)[：:]\s*/g)];for(let i=0;i<markers.length;i++){const names={'标题':'title','五点描述':'bullets','五点':'bullets','卖点':'bullets','产品描述':'description','描述':'description','后台搜索词':'terms'};parsed[names[markers[i][1]]]=legacy.slice(markers[i].index+markers[i][0].length,markers[i+1]?.index||legacy.length).trim()}for(const field of document.querySelectorAll('.grid .field')){const original=field.querySelector('textarea[data-field]');if(!original)continue;const key=original.dataset.field;if(key==='zh'){(field.closest('.copy-fold')||field).remove();continue}const fold=field.closest('.copy-fold');const row=document.createElement('div');row.className='bilingual-row';field.before(row);row.append(field);const label=document.createElement('label');label.className='field';const heading=document.createElement('span');heading.textContent='中文翻译';const input=document.createElement('textarea');input.setAttribute('aria-label',key+' 中文翻译');input.placeholder='点击“翻译原文”生成中文翻译，也可手动填写';input.value=copy.translations?.[key]||parsed[key]||'';input.style.minHeight=original.style.minHeight;const button=document.createElement('button');button.className='btn';button.type='button';button.textContent='翻译原文';heading.append(button);label.append(heading,input);row.append(label);const englishLabel=field.querySelector('span');englishLabel.prepend(document.createTextNode(({JP:'日语',DE:'德语',FR:'法语',IT:'意大利语',ES:'西班牙语',MX:'西班牙语（墨西哥）',CA:'英语（加拿大）',IN:'英语（印度）',US:'英语（美国）',UK:'英语（英国）'}[market]||'目标语言')+' · '));input.oninput=()=>{state.copy[copyKey]||={...copy};state.copy[copyKey].translations||={};state.copy[copyKey].translations[key]=input.value;persist()};button.onclick=async()=>{if(!original.value.trim())return toast('请先填写原文');if(!confirm('调用 DeepSeek 翻译，可能产生 API 费用，是否继续？'))return;const text=original.value,previous=input.value;button.disabled=true;try{const r=await fetch('/api/translate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({texts:{[key]:text}})});const data=await r.json();if(!r.ok)throw Error(data.error||'翻译失败');if(original.value!==text||input.value!==previous)return toast('内容已变更，请重新翻译');input.value=data.translations[key];input.oninput();toast('中文翻译已保存')}catch(e){toast(e.message)}finally{button.disabled=false}}}
const result=document.getElementById('researchResult');if(result){const button=document.createElement('button');button.className='btn';button.textContent='翻译关键词';result.before(button);button.onclick=async()=>{const targetMarket=market;if(!p.competitorResearch?.[targetMarket]?.keywords?.length)return toast('请先导入选品关键词');if(!confirm('调用 DeepSeek 翻译关键词，可能产生 API 费用，是否继续？'))return;const report=p.competitorResearch[targetMarket],keywords=report.keywords;button.disabled=true;try{const r=await fetch('/api/translate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({texts:Object.fromEntries(keywords.map((k,i)=>[String(i),k.phrase]))})});const data=await r.json();if(!r.ok)throw Error(data.error||'翻译失败');if(p.competitorResearch[targetMarket]!==report)return;keywords.forEach((k,i)=>k.translation=data.translations[String(i)]);persist();if(view==='listing'&&selected===p.id&&market===targetMarket)drawResearch(report,p,targetMarket)}catch(e){toast(e.message)}finally{button.disabled=false}}}};


// Resolve compact handoff rows from their saved canonical metrics without mutating or expanding persisted state.
function selectionKeywordView(report, product, targetMarket) {
 const bundle=product?.selectionHandoff?.bundle, details=bundle?.researchDetail?.keywords||[];
 return (report.keywords||[]).map(keyword=>{
  const raw=Number.isInteger(keyword.detailRow)?details[keyword.detailRow]:null;
  if(bundle?.market!==targetMarket||!raw||raw.keyword!==keyword.phrase)return keyword;
  const supplements={
   metrics:[{asin:raw.sourceCompetitorAsin,seed:raw.sourceSeed,searches:raw.monthlySearchVolumeEstimate,
    naturalRank:raw.naturalRank,rawTrafficShare:raw.trafficSharePerAsin,trafficPercentage:raw.trafficSharePerAsin,
    purchaseRate:raw.purchaseRate,purchases:null,month:raw.dataMonth||raw.period,updatedTime:raw.collectedAt}],
   origins:[raw.origin],sourceAsins:raw.sourceCompetitorAsin?[raw.sourceCompetitorAsin]:[],
   miningSeeds:raw.sourceSeed?[raw.sourceSeed]:[],reason:raw.selectionStatus,suggestedPlacement:raw.suggestedPlacement
  };
  return new Proxy(keyword,{get(target,key,receiver){const value=Reflect.get(target,key,receiver);
   return (value==null||(Array.isArray(value)&&value.length===0))&&Object.hasOwn(supplements,key)?supplements[key]:value;}});
 });
}

function formatKeywordRate(value){return typeof value==='number'&&Number.isFinite(value)?(value*100).toFixed(2)+'%':'未返回'}

function keywordMetricCell(keyword,field,percent=false){
 const entries=(keyword.metrics||[]).filter(m=>typeof m[field]==='number'&&Number.isFinite(m[field]));
 if(!entries.length)return '—';
 const values=entries.map(m=>m[field]);const value=field==='naturalRank'?Math.min(...values):Math.max(...values);
 return percent?formatKeywordRate(value):value.toLocaleString('en-US',{maximumFractionDigits:2});
}

// Read-only selection dossier. Opening this view never collects or generates data.
function selectionDossierView(product, market) {
 const bundle=product.selectionHandoff?.bundle;
 if(!bundle||bundle.market!==market)return null;
 const research=bundle.researchDetail||{},source=bundle.sourceEvidence||{},obs=source.observations||{},supplier=bundle.supplier||{};
 const root=document.createElement('section');root.className='selection-dossier';
 const el=(tag,text,parent=root)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;parent.append(n);return n;};
 const value=v=>v===null||v===undefined||v===''?'未获取':Array.isArray(v)?v.join('、'):String(v);
 const line=(label,v,parent)=>{const p=el('p',undefined,parent);el('strong',label+'：',p);p.append(document.createTextNode(value(v)));return p;};
 const fold=(title,parent=root)=>{const d=el('details',undefined,parent);d.style.cssText='margin:14px 0;padding:12px;border:1px solid #dbe5df;border-radius:8px';el('summary',title,d);return d;};
 const link=(label,url,parent)=>{if(!/^https?:\/\//i.test(url||''))return;const a=el('a',label,parent);a.href=url;a.target='_blank';a.rel='noreferrer';a.style.marginRight='20px';};
 const table=(headers,rows,parent)=>{const wrap=el('div',undefined,parent);wrap.className='tablewrap';const t=el('table',undefined,wrap);t.style.minWidth='820px';const tr=el('tr',undefined,el('thead',undefined,t));headers.forEach(h=>el('th',h,tr));const body=el('tbody',undefined,t);rows.forEach(row=>{const tr=el('tr',undefined,body);row.forEach(v=>{const td=el('td',value(v),tr);td.style.cssText='white-space:pre-wrap;vertical-align:top;max-width:420px';});});return t;};
 const images=(rows,parent)=>{const grid=el('div',undefined,parent);grid.style.cssText='display:flex;gap:12px;flex-wrap:wrap';rows.forEach((x,i)=>{if(!x)return;const url=typeof x==='string'?x:x.url;if(!/^https?:\/\//i.test(url||''))return;const a=el('a',undefined,grid);a.href=url;a.target='_blank';a.rel='noreferrer';const img=el('img',undefined,a);img.src=url;img.alt=x.label||'已存图片 '+(i+1);img.loading='lazy';img.referrerPolicy='no-referrer';img.style.cssText='width:130px;height:150px;object-fit:contain;background:#f5f7f5';});};
 el('h2','选品资料明细');
 const report=product.competitorResearch?.[market]||{},words=report.keywords||[],mining=report.keywordMiningCoverage||research.keywordMiningCoverage||[];
 el('p',`竞品 ${(research.competitors||[]).length} 款 · 关键词 ${words.length} 条记录 · 评论正文 ${(research.reviews||[]).length} 条`);
 line('关键词挖掘与拓展',mining.length?`已查询 ${mining.length} 个种子词；共用词族复用已保存结果`:'未完成',root);
 const missing=[...(product.selectionHandoff.completeness?.missing||[]),...(research.missing||[])];
 const names={completeSourceEvidence:'完整货源资料',supplierAttributes:'货源属性',supplierImages:'货源图片',supplierVariants:'货源规格',sizeChart:'尺码表',purchaseQuote:'采购报价',amazonReference:'商品参考',keywords:'关键词',reviews:'评论',rankedCompetitors:'不同父体竞品'};
 if(missing.length)line('仍待补', [...new Set(missing.map(x=>names[x]||x))].join('、'),root);
 const overview=fold('产品、标题首句与搜索链接');
 line('候选ASIN',bundle.asin,overview);line('标题首句',bundle.selection?.titleOpening||bundle.title,overview);
 link('Amazon搜索',bundle.selection?.searchUrl,overview);link('Amazon商品','https://www.amazon.com/dp/'+bundle.asin,overview);link('1688货源',supplier.url,overview);
 line('研究摘要',research.researchSummary,overview);
 const supply=fold('货源参数、全部原图与真实规格');
 line('供应商标题',supplier.title,supply);
 const attrs=Object.entries(supplier.attributes||{});if(attrs.length)table(['已存属性','原值'],attrs,supply);
 const raw=obs.supplierOriginal?.text||supplier.rawObservation?.page?.text||'';
 const start=raw.indexOf('商品属性'),end=raw.indexOf('商品详情',start+4);const rawDetails=start>=0?raw.slice(start,end>start?end:undefined):raw;
 const original=fold('供应商原始参数与包装原文（含未核实或矛盾字段）',supply);const pre=el('pre',rawDetails||'未获取',original);pre.style.cssText='white-space:pre-wrap;max-height:420px;overflow:auto';
 const saved=obs.savedImages||[];images(saved.length?saved:supplier.images||[],supply);
 const matrix=obs.actualVariantMatrix;
 if(matrix?.observations?.length){line('规格范围',matrix.scope||'以下为采集时可见规格和库存，未自动加入拟刊登SKU',supply);table(['颜色','原始尺码、价格、库存','采集时间'],matrix.observations.map(x=>[x.color,(x.rows||[]).map(r=>r.text).join('\n'),x.at]),supply);}else line('全规格矩阵','未获取',supply);
 const chart=bundle.sizeChart||source.verifiedSizeChart||source.unverifiedSizeChart;const sizes=fold('尺码表与适用范围',supply);
 if(chart){line('单位',chart.units,sizes);line('适用规格',chart.applicableSupplierSku,sizes);line('说明',chart.note,sizes);if(chart.columns&&chart.rows)table(chart.columns,chart.rows,sizes);link('尺码来源',chart.sourcePage,sizes);if(chart.sourceImage)images([chart.sourceImage],sizes);}else line('尺码表','未获取',sizes);
 const cost=fold('采购报价、物流与利润');const q=bundle.procurementQuote||{},p=bundle.profit||{},input=p.inputs||{};
 table(['项目','已存数值'],[['核价规格',q.sku],['数量',q.quantity],['采购 CNY',q.purchaseCny??input.purchaseCny],['国内运费 CNY',q.domesticFreightCny??input.domesticFreightCny],['包装实重 kg',input.weightKg],['包装长宽高 cm',[input.lengthCm,input.widthCm,input.heightCm]],['计费渠道',p.code],['计费依据',p.billingBasis],['计费重量 kg',p.chargeableKg],['国际运费 CNY',p.internationalFreight],['总成本 CNY',p.total],['核价市场售价 USD',input.marketPriceUsd],['市场价利润 CNY',p.marketProfit],['公式售价 USD',p.targetUsd],['汇率 CNY/USD',input.exchangeRate],['平台费率',input.platformFee],['报价条件',q.conditions],['核价时间',q.capturedAt]],cost);
 const comps=fold(`竞品完整信息（${(research.competitors||[]).length}款）`);
 for(const x of research.competitors||[]){const d=fold(x.asin+' · '+value(x.title),comps);images([x.image],d);table(['字段','内容'],[['ASIN',x.asin],['父体',x.parentAsin],['卖家',x.sellerName],['卖家ID',x.sellerId],['价格',x.price],['币种',x.currency],['BSR',x.bsr],['排名类目',x.bsrCategory],['采集时间',x.collectedAt],['同款／相似依据',x.matchEvidence]],d);link('竞品商品',x.url,d);}
 const kw=fold('关键词来源、挖掘与拓展范围');
 if(mining.length)table(['种子词','阶段','本次返回词数','统计月份','覆盖范围'],mining.map(x=>[x.seed,x.stage||'种子拓展',x.returnedWords??x.returned,x.dataMonth||'逐词月份见关键词表',x.scope||(x.page?.hasMore?'有后续页（未翻页）':'按已存返回窗口')]),kw);else line('状态','未做关键词挖掘与拓展',kw);
 const keywordRows=research.keywords||[];
 if(keywordRows.length){line('关键词记录',keywordRows.length,kw);const rate=v=>typeof v==='number'?(v*100).toFixed(2)+'%':'未获取';
  table(['关键词','中文含义','来源类型','竞品ASIN／种子词','月搜索量估算','自然排名','单ASIN流量份额','购买率','查询组流量份额','建议位置','指标窗口／月份','采用状态'],
   keywordRows.map(x=>[x.keyword,x.translation,x.origin,x.sourceCompetitorAsin||x.sourceSeed,x.monthlySearchVolumeEstimate,x.naturalRank,rate(x.trafficSharePerAsin),rate(x.purchaseRate),rate(x.groupTrafficShare),x.suggestedPlacement,[x.period,x.dataMonth].filter(Boolean).join(' / '),x.selectionStatus]),kw);
 }

 const reviews=fold(`买家评论全文与中文分析（${(research.reviews||[]).length}条）`);
 for(const x of research.reviews||[]){const d=fold(`${value(x.star)}星 · ${value(x.date)} · ${value(x.reviewId)}`,reviews);line('来源竞品／父体',[x.sourceCompetitorAsin,x.sourceParentAsin],d);line('来源角色与差异',[x.sourceRole,x.difference],d);line('购买规格',x.purchasedVariant,d);line('已验证购买',x.verifiedPurchase===true?'是':x.verifiedPurchase===false?'否':'未获取',d);line('Vine',x.vine===true?'是':x.vine===false?'否':'未获取',d);line('原文',x.original,d);line('中文摘要',x.summaryZh,d);line('好评点',x.positive,d);line('痛点',x.painPoint,d);line('改进建议',x.recommendation,d);}
 if(!(research.reviews||[]).length)line('评论正文','未获取',reviews);
 return root;
}

