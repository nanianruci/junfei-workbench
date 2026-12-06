// Product archive and the account's persisted draft-production queue.
let productionOwner = null;
let productionOverview = { jobs: [], drafts: [], destinations: [] };
let productionRequest = null;
let productionTimer;
let productionDestination = '';
let productionSubmitting = false;
const archiveObservations = new Set();
let archivePage = 1;
let archivePageSize = 50;

const archiveTabs = ['全部', '待制作', '制作中', '已完成', 'ERP 草稿', '已发布', '刊登跟踪', '服装', '日用百货'];

function archiveRecords() {
 const current = productionOwner === signedUser?.id ? productionOverview : { jobs: [], drafts: [] };
 const jobs = new Map(current.jobs.map(job => [job.productId, job]));
 const drafts = new Map(current.drafts.map(draft => [draft.productId, draft]));
 const positions = new Map(current.jobs.filter(job => ['queued', 'running', 'blocked'].includes(job.status))
  .map((job, index) => [job.id, index + 1]));
 return state.products.map(product => {
  const job = jobs.get(product.id);
  const draft = drafts.get(product.id);
  const matchedJob = job?.parentSku === product.sku ? job : null;
  const matchedDraft = (draft?.parentSku === product.sku && draft.draftId) ? draft : null;
  const supplierCheck = current.supplierChecks?.[product.id];
  const amazon = product.sourceImport?.amazon;
  const actualVariants = amazon?.listingEligibleVariants ?? amazon?.variants;
  const skuCount = Array.isArray(actualVariants) ? actualVariants.length : null;
  const publications = productPublicationJobsFor(product);
  const activePublication = publications.find(task => ['queued', 'running'].includes(task.status));
  const publicationNeedsAttention = publications.some(task => ['needs_reconciliation', 'failed', 'blocked'].includes(task.status));
  const publication = productCompletionRecord(product);
  const published = Boolean(publication);
  const archived = published || Boolean(matchedDraft);
  let status = productDisplayStatus(product);
  if (activePublication) status = activePublication.observationOnly ? '刊登核对中' : '刊登执行中';
  else if (publicationNeedsAttention) status = '刊登待核对';
  else if (published) status = publication.verifiedLive ? '在售' : '刊登已受理';
  else if (matchedDraft) status = 'ERP 草稿已核验';
  else if (supplierCheck?.ready === false && (!matchedJob || matchedJob.status === 'blocked')) status = '货源规格待核对';
  else if (matchedJob?.status === 'queued') status = '排队中';
  else if (matchedJob?.status === 'running') status = '制作中';
  else if (matchedJob?.status === 'blocked') status = '待处理';
  return { product, job: matchedJob, draft: matchedDraft, supplierCheck, skuCount, publications, archived, published, status,
           position: positions.get(matchedJob?.id) };
 });
}

function archiveFilter(row) {
 if (filter === '全部') return true;
 if (filter === '待制作') return !row.archived && !row.job && !row.publications.length;
 if (filter === '制作中') return !row.archived && (row.job || row.status === '制作中');
 if (filter === '已完成') return row.archived;
 if (filter === 'ERP 草稿') return row.archived && !row.published;
 if (filter === '已发布') return row.published;
 if (filter === '刊登跟踪') return row.publications.length > 0;
 return row.product.cat === filter;
}

function setArchiveMessage(message) {
 const status = document.getElementById('archiveStatus');
 if (status) status.textContent = message;
}

async function refreshArchiveProduction() {
 clearTimeout(productionTimer);
 if (!serverReady || !signedUser || view !== 'products') return;
 const user = signedUser;
 if (productionOwner !== user.id) {
  productionOwner = user.id;
  productionOverview = { jobs: [], drafts: [], destinations: [] };
  productionRequest = null;
  productionDestination = '';
  archivePage = 1;
 }
 if (productionRequest) return;
 const request = {};
 productionRequest = request;
 try {
  const response = await fetch('/api/products/production', { headers: { 'X-Workspace-Account': String(user.id) } });
  const payload = await response.json();
  if (!response.ok) throw Error(payload.error || '暂时无法读取制作队列');
  if (signedUser !== user || view !== 'products' || productionRequest !== request) return;
  const changed = JSON.stringify(payload) !== JSON.stringify(productionOverview);
  productionOverview = payload;
  if (!payload.destinations.some(destination => destination.id === productionDestination)) productionDestination = '';
  if (changed) drawRows();
  setArchiveMessage('');
  if (payload.revision > serverRevision && !syncPending && !syncBusy && !syncConflict) await refreshSavedArchive();
 } catch (error) {
  if (signedUser === user && view === 'products') setArchiveMessage(error.message);
 } finally {
  if (productionRequest === request) productionRequest = null;
  if (signedUser === user && view === 'products') {
   const active = productionOverview.jobs.some(job => ['queued', 'running'].includes(job.status));
   productionTimer = setTimeout(refreshArchiveProduction, active ? 4000 : 15000);
  }
 }
}

async function queueArchiveProduction(productId = '') {
 if (productionSubmitting || !serverReady) return;
 const user = signedUser;
 const row = productId ? archiveRecords().find(item => item.product.id === productId) : null;
 const ids = batchArchiveIds(archiveRecords());
 if (!productId && !ids.length) return;
 productionSubmitting = true;
 drawRows();
 try {
  await flushWorkspace();
  if (signedUser !== user) return;
  const destinationId = row?.job?.destinationId || productionDestination;
  const body = productId ? { productId } : { productIds: ids };
  if (destinationId) body.destinationId = destinationId;
  const response = await fetch('/api/products/production', {
   method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Workspace-Account': String(user.id) },
   body: JSON.stringify(body)
  });
  const payload = await response.json();
  if (!response.ok) throw Error(payload.error || '暂时无法开始制作');
  if (signedUser !== user) return;
  productionRequest = null;
  const jobs = new Map(productionOverview.jobs.map(job => [job.id, job]));
  for (const job of payload.jobs) jobs.set(job.id, job);
  productionOverview.jobs = [...jobs.values()];
  const skipped = payload.skipped?.length || 0;
  toast(row?.job ? '已继续原制作任务' : `已安排 ${payload.jobs.length} 款${skipped ? `，${skipped} 款货源规格待核对` : '，按顺序制作'}`);
  void refreshArchiveProduction();
 } catch (error) {
  if (signedUser === user) toast(error.message);
 } finally {
  productionSubmitting = false;
  if (view === 'products') drawRows();
 }
}

function batchArchiveIds(records) {
 const destinations = productionOwner === signedUser?.id ? productionOverview.destinations : [];
 return records.filter(({ product, archived, job, publications, supplierCheck }) => {
  if (archived || job || publications.length || supplierCheck?.ready === false) return false;
  const market = product.sourceImport?.market || product.market || 'US';
  const targets = destinations.filter(target => target.marketplace === market &&
   (!productionDestination || target.id === productionDestination));
  return targets.length === 1 && (product.selectionResearch?.reference || product.sourceImport?.amazon?.variants?.length);
 }).map(row => row.product.id);
}

async function refreshSavedArchive() {
 const user = signedUser;
 try {
  await flushWorkspace();
  const response = await fetch('/api/state', { headers: { 'X-Workspace-Account': String(user.id) } });
  const payload = await response.json();
  if (!response.ok) throw Error(payload.error || '档案刷新失败');
  if (signedUser !== user || view !== 'products' || syncPending || syncBusy || syncConflict) return;
  serverRevision = payload.revision;
  if (payload.state) state = payload.state;
  render();
 } catch (error) { if (signedUser === user) toast(error.message); }
}

function canObserveArchivePublication(task) {
 return task?.canObserveLatestReceipts === true &&
  publicationNumber(task.usPublishId) && publicationNumber(task.ukPublishId) &&
  !['queued', 'running'].includes(task.status) && !archiveObservations.has(`${signedUser?.id}:${task.id}`);
}

async function observeArchivePublication(id) {
 const user = signedUser;
 if (!serverReady || !user || productPublicationOwner !== user.id) return;
 const task = productPublicationJobs.find(job => job.id === id);
 const key = `${user.id}:${id}`;
 if (!canObserveArchivePublication(task)) return;
 archiveObservations.add(key);
 drawRows();
 try {
  const response = await fetch('/api/publication/continue', {
   method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Workspace-Account': String(user.id) },
   body: JSON.stringify({ id, confirmed: true, observeOnly: true })
  });
  const payload = await response.json();
  if (!response.ok) throw Error(payload.error || '暂时无法核对原刊登');
  if (signedUser === user && productPublicationOwner === user.id) {
   productPublicationJobs = productPublicationJobs.map(job => job.id === id ? payload.job : job);
   productPublicationRequest = null;
   void refreshProductPublicationStatus();
  }
 } catch (error) {
  if (signedUser === user) toast(error.message);
 } finally {
  archiveObservations.delete(key);
  if (signedUser === user && view === 'products') drawRows();
 }
}

function archiveMarketPublication(label, id, observation) {
 if (!publicationNumber(id)) return `${label}刊登号待取得`;
 let status = '';
 if (String(observation?.publishId) === String(id)) {
  if (observation.failed === true || observation.verification === 'failed') status = ' · 有报错';
  else if (observation.verification === 'partial_online_readback') status = ' · ERP 线上资料待核验';
  else if (observation.verification === 'accepted' && observation.failed === false &&
           ['online', 'active', 'buyable', 'discoverable'].includes(observation.status) &&
           observation.allChildrenOnline === true) status = ' · ERP 显示全部子体在线';
  else if (observation.verification === 'pending') status = ' · 待平台处理';
  else if (publicationObservationAllowsCompletion(observation, id)) status = ' · 已受理';
 }
 return `${label} ${id}${status}`;
}

function renderProducts() {
 const actions = `<button class="btn" id="archiveRefresh" ${serverReady ? '' : 'disabled'}>刷新档案</button>
  <button class="btn" id="import">批量导入</button><button class="btn" id="new">新建产品</button>`;
 $('#content').innerHTML = title('产品档案', '制作 Codex 已交接的商品。ERP 草稿核验后可前往交付页发布。', actions) + `
  <div class="stats" id="archiveStats"></div>
  <div class="panel">
   <div class="toolbar">
    <div class="tabs" aria-label="档案状态">${archiveTabs.map(tab => `<button class="tab ${filter === tab ? 'active' : ''}" data-archive-filter="${esc(tab)}">${esc(tab)}</button>`).join('')}</div>
    <input id="search" type="search" placeholder="搜索产品 ID、名称或父 SKU" value="${esc(query)}" aria-label="搜索产品">
   </div>
   <div class="toolbar" id="productionControls"></div>
   <p class="sub" id="archiveStatus" role="status"></p>
   <div class="tablewrap"><table><thead><tr><th>父 SKU</th><th>产品</th><th>变体</th><th>站点</th><th>负责人</th><th>状态</th><th>操作</th></tr></thead><tbody id="rows"></tbody></table></div>
   <div class="footerline"><span id="count"></span><div class="actions">
    <label>每页 <select id="archivePageSize"><option>25</option><option>50</option><option>100</option><option>200</option></select></label>
    <button class="btn" id="archivePrev">上一页</button><span id="archivePage" aria-live="polite"></span><button class="btn" id="archiveNext">下一页</button>
   </div></div>
  </div>`;
 $('#search').oninput = event => { query = event.target.value; archivePage = 1; drawRows(); };
 document.querySelectorAll('[data-archive-filter]').forEach(button => {
  button.onclick = () => { filter = button.dataset.archiveFilter; archivePage = 1; render(); };
 });
 $('#archivePageSize').value = String(archivePageSize);
 $('#archivePageSize').onchange = event => { archivePageSize = Number(event.target.value); archivePage = 1; drawRows(); };
 $('#archivePrev').onclick = () => { archivePage--; drawRows(); };
 $('#archiveNext').onclick = () => { archivePage++; drawRows(); };
 $('#archiveRefresh').onclick = refreshSavedArchive;
 $('#new').onclick = newProduct;
 $('#import').onclick = importDialog;
 drawRows();
 void refreshProductPublicationStatus();
 void refreshArchiveProduction();
}

function drawRows() {
 const records = archiveRecords();
 const published = records.filter(row => row.published).length;
 const draftCount = records.filter(row => row.archived && !row.published).length;
 const working = records.filter(row => row.job && !row.archived).length;
 $('#archiveStats').innerHTML = [['产品总数', records.length], ['制作队列', working],
  ['ERP 草稿', draftCount], ['已发布', published]].map(([name, count]) =>
  `<div class="stat"><small>${name}</small><strong>${count}</strong></div>`).join('');
 const oldTarget = document.getElementById('productionDestination');
 const destinations = productionOwner === signedUser?.id ? productionOverview.destinations : [];
 const controls = $('#productionControls');
 if (!oldTarget || oldTarget.dataset.targets !== JSON.stringify(destinations)) {
  controls.innerHTML = `<label>ERP 草稿目标 <select id="productionDestination"><option value="">按站点匹配唯一已配置店铺</option>
   ${destinations.map(target => `<option value="${esc(target.id)}">${esc(target.marketplace)} · ${esc(target.name || target.store)}</option>`).join('')}</select></label>
   <button class="btn primary" id="archiveBatch">按顺序开始制作</button><span class="sub" id="productionQueueHint"></span>`;
  const target = $('#productionDestination');
  target.dataset.targets = JSON.stringify(destinations);
  target.value = productionDestination;
  target.onchange = event => { productionDestination = event.target.value; drawRows(); };
  $('#archiveBatch').onclick = () => void queueArchiveProduction();
 }
 const batchCount = batchArchiveIds(records).length;
 $('#archiveBatch').disabled = !batchCount || productionSubmitting || !serverReady;
 const blocked = records.find(row => row.job?.status === 'blocked' && row.position === 1);
 $('#productionQueueHint').textContent = !destinations.length ? '先配置当前账号的 ERP 草稿店铺' : blocked ?
  `队首 ${blocked.product.sku} 待处理，继续原任务后恢复队列` : `可加入 ${batchCount} 款，按入档先后制作`;

 const search = query.trim().toLowerCase();
 const filtered = records.filter(row => archiveFilter(row) &&
  [row.product.name, row.product.id, row.product.sku].filter(Boolean).join(' ').toLowerCase().includes(search));
 if (filter === '待制作') filtered.reverse();
 if (filter === '制作中') filtered.sort((a, b) => (a.position ?? Infinity) - (b.position ?? Infinity));
 const pages = Math.max(1, Math.ceil(filtered.length / archivePageSize));
 archivePage = Math.min(Math.max(archivePage, 1), pages);
 const first = (archivePage - 1) * archivePageSize;
 $('#rows').innerHTML = filtered.slice(first, first + archivePageSize).map(archiveRowMarkup).join('') ||
  '<tr><td colspan="7" class="empty">没有符合条件的产品</td></tr>';
 $('#count').textContent = `${filtered.length ? `${first + 1}–${Math.min(first + archivePageSize, filtered.length)} / ` : ''}${filtered.length} 款`;
 $('#archivePage').textContent = `${archivePage} / ${pages} 页`;
 $('#archivePrev').disabled = archivePage === 1;
 $('#archiveNext').disabled = archivePage === pages;
 $('#rows').querySelectorAll('[data-edit]').forEach(button => { button.onclick = () => openProduct(button.dataset.edit, 'listing'); });
 $('#rows').querySelectorAll('[data-produce]').forEach(button => { button.onclick = () => void queueArchiveProduction(button.dataset.produce); });
 $('#rows').querySelectorAll('[data-publish]').forEach(button => { button.onclick = () => openListingWorkspace(button.dataset.publish, 'delivery'); });
 $('#rows').querySelectorAll('[data-observe-publication]').forEach(button => {
  button.onclick = () => void observeArchivePublication(button.dataset.observePublication);
 });
}

function archiveHandoffSummary(p) {
 const bundle = p.selectionHandoff?.bundle;
 if (!bundle || p.status !== '待补资料') return null;
 const variants = Array.isArray(bundle.variants) ? bundle.variants : [];
 const pairs = new Set(variants.filter(v => typeof v.color === 'string' && v.color.trim() &&
  typeof v.size === 'string' && v.size.trim()).map(v => JSON.stringify([v.color, v.size])));
 const rows = bundle.sourceEvidence?.actualVariantRows;
 const image = bundle.research?.reference?.referenceImages?.[0];
 return { quoted: pairs.size, sourceRows: Array.isArray(rows) ? rows.length : null,
  image: typeof image === 'string' && /^https:\/\/(?:m\.media-amazon\.com|images-na\.ssl-images-amazon\.com)\/images\//.test(image) ? image : null };
}

function archiveRowMarkup({ product: p, job, draft, supplierCheck, skuCount, publications, archived, published, status, position }) {
 const handoff = archiveHandoffSummary(p);
 const thumbnail = handoff?.image ? `<img src="${esc(handoff.image)}" alt="${esc(p.name)}参考图" loading="lazy" style="width:100%;height:100%;object-fit:contain">` : art(p);
 const handoffMarkup = handoff ? `<br><span class="sub">已核价 ${handoff.quoted} 组 · 货源规格记录 ${handoff.sourceRows ?? '未获取'} 行</span>` : '';

 const phase = draft && status === 'ERP 草稿已核验' ? `草稿 ${draft.draftId}` :
  job && !archived && !publications.length ? `${position ? `队列第 ${position} 位 · ` : ''}${job.phase}` : '';
 const shade = job?.status === 'blocked' || ['需修改', '刊登待核对', '货源规格待核对'].includes(status) ? 'red' :
  ['刊登核对中', '刊登执行中'].includes(status) ? 'blue' : archived ? 'complete' : job ? 'blue' : '';
 const canStart = serverReady && !productionSubmitting && !archived && !publications.length &&
  (supplierCheck?.ready !== false || job?.stage === 'erp') && (!job || job.status === 'blocked');
 const publish = publications.length || (draft?.marketplace === 'US' && !published) ?
  `<button class="btn" data-publish="${esc(p.id)}">${publications.length ? '查看刊登' : '前往发布'}</button>` : '';
 const produce = canStart ? `<button class="btn primary" data-produce="${esc(p.id)}">${job ? '继续制作' : '开始制作'}</button>` : '';
 const tracking = publications.map(task => {
  const us = archiveMarketPublication('美国', task.usPublishId, task.usPublicationObservation);
  const uk = archiveMarketPublication('英国', task.ukPublishId, task.ukPublicationObservation);
  const stores = [task.sourceStore, task.targetStore].filter(Boolean).join(' / ');
  const canObserve = serverReady && canObserveArchivePublication(task);
  return `<div class="sub">${stores ? `${esc(stores)}<br>` : ''}${esc(us)}<br>${esc(uk)}
   ${task.error ? `<br>${esc(task.error)}` : ''}
   ${canObserve ? `<br><button class="link" data-observe-publication="${esc(task.id)}">只读核对两站</button>` : ''}</div>`;
 }).join('');
 return `<tr><td><code class="product-id" title="来源记录 ID：${esc(p.id)}">${esc(p.sku || p.id)}</code></td>
  <td><div class="product"><div class="thumb">${thumbnail}</div><div><strong>${esc(p.name)}</strong>
  <span class="sub product-identity">${esc(productIdentity(p))}</span><span class="sub product-category">${esc(p.cat)}</span></div></div></td>
  <td>${esc(p.colors)} 色 · ${esc(p.sizes)} 码${skuCount === null ? '' : `<br><span class="sub">${skuCount} 个 SKU</span>`}${handoffMarkup}</td>
  <td><span class="badge">${esc(p.sourceImport?.market || p.market || 'US')}</span></td><td>${esc(p.owner)}</td>
  <td><span class="pill ${shade}">${esc(status)}</span>${phase ? `<div class="sub">${esc(phase)}</div>` : ''}
  ${status === '货源规格待核对' ? supplierCheck.issues.map(issue => `<div class="sub">${esc(issue)}</div>`).join('') :
   job?.error && !archived && !publications.length ? `<div class="sub">${esc(job.error)}</div>` : ''}${tracking}</td>
  <td>${produce || publish} <button class="link" data-edit="${esc(p.id)}">${archived ? '查看产品' : '编辑产品 →'}</button></td></tr>`;
}
