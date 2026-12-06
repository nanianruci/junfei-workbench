const assert = require('node:assert/strict');
const fs = require('node:fs');
const test = require('node:test');
const vm = require('node:vm');

const sources = ['publication-tasks.js', 'product-production.js'].map(name =>
 fs.readFileSync(`${__dirname}/${name}`, 'utf8'));

function archive(task, owner = 4) {
 const requests = [];
 const context = vm.createContext({
  task, owner, signedUser: { id: 4 }, serverReady: true, view: 'products',
  state: { products: [{ id: 'product', sku: 'PARENT' }] }, filter: '刊登跟踪',
  esc: String, art: () => '', productIdentity: () => '', toast: assert.fail,
  setTimeout: () => 1, clearTimeout: () => {},
  document: { getElementById: () => null }, render: () => {},
  fetch: async (url, options) => {
   requests.push([url, options]);
   return { ok: true, json: async () => options.method === 'POST' ? { job: task } : { jobs: [task] } };
  },
 });
 const run = code => vm.runInContext(code, context);
 for (const source of sources) run(source);
 run(`drawRows = () => {};
  productPublicationOwner = owner; productPublicationJobs = [task];
  productionOwner = 4;
  productionOverview.drafts = [{productId:'product',parentSku:'PARENT',draftId:'41',marketplace:'US'}];`);
 return { run, requests };
}

const original = { id: 'original', productId: 'product', parentSku: 'PARENT', status: 'submitted',
 publishSubmitted: true, usPublishId: '101', ukPublishId: '102', canObserveLatestReceipts: true };

test('archive keeps the original publication failure visible above the verified draft', () => {
 const { run } = archive({ ...original, status: 'needs_reconciliation', error: '图片被拒绝',
  usPublicationObservation: { publishId: '101', verification: 'failed', failed: true } });
 const html = run('archiveRecords().filter(archiveFilter).map(archiveRowMarkup).join(\'\')');
 assert.match(html, /刊登待核对/);
 assert.match(html, /美国 101 · 有报错/);
 assert.match(html, /英国 102/);
 assert.match(html, /图片被拒绝/);
 assert.doesNotMatch(html, /前往发布|开始制作/);
});

test('archive distinguishes a complete ERP online readback from partial or mismatched evidence', () => {
 const { run } = archive({ ...original,
  usPublicationObservation: { publishId: '101', verification: 'accepted', failed: false, status: 'online', allChildrenOnline: true },
  ukPublicationObservation: { publishId: '102', verification: 'partial_online_readback' } });
 const html = run('archiveRowMarkup(archiveRecords()[0])');
 assert.match(html, /美国 101 · ERP 显示全部子体在线/);
 assert.match(html, /英国 102 · ERP 线上资料待核验/);
 assert.doesNotMatch(html, />在售</);
 assert.equal(run('archiveMarketPublication(\'英国\', \'102\', task.usPublicationObservation)'), '英国 102');
});

test('archive recheck only posts the current account original job in observation mode', async () => {
 const { run, requests } = archive(original);
 await run('observeArchivePublication(\'original\')');
 const writes = requests.filter(([, options]) => options.method === 'POST');
 assert.equal(writes.length, 1);
 const [[url, options]] = writes;
 assert.equal(url, '/api/publication/continue');
 assert.equal(options.headers['X-Workspace-Account'], '4');
 assert.deepEqual(JSON.parse(options.body), { id: 'original', confirmed: true, observeOnly: true });

 for (const [task, owner] of [[original, 5], [{ ...original, status: 'running' }, 4], [{ ...original, ukPublishId: undefined }, 4]]) {
  const unavailable = archive(task, owner);
  await unavailable.run('observeArchivePublication(\'original\')');
  assert.equal(unavailable.requests.length, 0);
 }
});

test('archive reports supplier blockers and counts recorded SKU rows instead of multiplying dimensions', () => {
 const { run } = archive(original, 5);
 run(`productionOverview.drafts = [];
  productionOverview.supplierChecks = {product:{ready:false,issues:['缺少 Blue / L 的供货记录']}};
  state.products[0].colors = 2;
  state.products[0].sizes = 3;
  state.products[0].sourceImport = {amazon:{listingEligibleVariants:[{sku:'PARENT-A'}, {sku:'PARENT-B'}]}};`);
 const html = run('archiveRowMarkup(archiveRecords()[0])');
 assert.match(html, /2 个 SKU/);
 assert.match(html, /缺少 Blue \/ L 的供货记录/);
 assert.doesNotMatch(html, /开始制作|6 个 SKU/);
});

test('supplier gaps still allow reconciliation of an existing blocked ERP task', () => {
 const {run}=archive(original,5);
 run(`productionOverview.drafts=[];
  productionOverview.supplierChecks={product:{ready:false,issues:['需要复查库存']}};
  productionOverview.jobs=[{id:'production-original',productId:'product',parentSku:'PARENT',
   stage:'erp',status:'blocked',phase:'ERP 草稿',erpJobId:'erp-original'}];`);
 const html=run('archiveRowMarkup(archiveRecords()[0])');
 assert.match(html,/继续制作/);
 assert.match(html,/需要复查库存/);
});
