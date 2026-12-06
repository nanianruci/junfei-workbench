"""Reconcile narrowly additive supplier evidence against an immutable old hash.

The original full product hash must still be reconstructed exactly. SKU, garment,
size, material, original references and all non-inventory row facts stay frozen.
"""
import copy

from image_engine_suite_revision import digest

POLICY = 'immutable-master-supplier-evidence-refresh-v1'


def same_scope(before, after):
    if not isinstance(before, dict) or not isinstance(after, dict):
        return False
    dynamic = {'checkedAt', 'evidence', 'supplierObservedVariants'}
    if ({k:v for k,v in before.items() if k not in dynamic}
            != {k:v for k,v in after.items() if k not in dynamic}):
        return False
    def rows(value):
        result = {}
        for row in value.get('supplierObservedVariants', []):
            key = (row.get('color'), row.get('size'))
            if key in result or not all(key) or type(row.get('stock')) is not int or row['stock'] <= 0:
                return None
            result[key] = {k:v for k,v in row.items() if k not in ('stock', 'observedAt')}
        return result or None
    left, right = rows(before), rows(after)
    return left is not None and left == right


def reconcile(expected_hash, product, engine):
    import image_engine_gallery as gallery
    import source_main_measurement
    import image_engine_source_main
    import supplier_variants
    import variant_colours

    current = gallery.product_truth(product)
    if digest(current) == expected_hash:
        return None
    if not supplier_variants.production_readiness(product)['ready']:
        raise ValueError('当前供货规格未完整，不接续旧母版来源摘要')
    master = variant_colours.colour_key(product.get('masterColor'))
    added = [row for row in current.get('supplierColorReferences', []) if row.get('sourceProofTaskId')]
    references = []
    urls = set()
    for row in added:
        colour = variant_colours.colour_key(row.get('color'))
        if (not colour or colour == master or row.get('sourceSupplierUrl') != product.get('sourceUrl')
                or row.get('url') in urls
                or current.get('assetColorBindings', {}).get(row.get('url')) != row.get('color')):
            raise ValueError('新增原片不能修改母版来源、颜色归属或货源')
        task = engine.get(row['sourceProofTaskId'])
        results = task.get('results', [])
        if (task.get('productId') != product['id'] or task.get('status') != 'completed'
                or task.get('request', {}).get('count') != 1 or len(results) != 1):
            raise ValueError('新增原片未绑定当前商品已完成的单主图原记录')
        result = results[0]
        review = result.get('review', {})
        if (result.get('raw') != row.get('url') or result.get('rawSha256') != row.get('sha256')
                or review.get('blocking') is not False or review.get('issues')
                or any(review.get(key) is not True for key in
                       ('identityPreserved', 'sourceStructureMatched', 'patternPlacementMatched', 'sourceColourMatched'))
                or not source_main_measurement.verified(result.get('sourcePixelMainProof', {}).get('response'))):
            raise ValueError('新增原片真实来源、完整选区或完整保真检查未通过')
        image_engine_source_main.verify_result(result, engine)
        urls.add(row['url'])
        references.append({'taskId': task['id'], 'colour': row['color'], 'sourceSha256': row['sha256'],
                           'nativeImageSha256': result['sourcePixelMainProof']['imageSha256']})
    original_references = [r for r in current.get('supplierColorReferences', []) if r not in added]
    original_bindings = {k:v for k,v in current.get('assetColorBindings', {}).items() if k not in urls}
    for previous in reversed(product.get('supplierVariantCoverageHistory', [])):
        if not same_scope(previous, current.get('supplierVariantCoverage')):
            continue
        reconstructed = copy.deepcopy(current)
        reconstructed.update(supplierColorReferences=original_references, assetColorBindings=original_bindings,
                             supplierVariantCoverage=previous)
        if digest(reconstructed) != expected_hash:
            continue
        value = {'policy': POLICY, 'originalProductTruthSha256': expected_hash,
                 'currentProductTruthSha256': digest(current),
                 'originalSupplierCoverageSha256': digest(previous),
                 'currentSupplierCoverageSha256': digest(current['supplierVariantCoverage']),
                 'addedVerifiedNonMasterReferences': references,
                 'unchangedGarmentSizeSkuAndOriginalReferences': True,
                 'inventoryOnlyRowRefresh': True, 'newModelCalls': 0,
                 'originalRequestAndHashUnchanged': True, 'qualityThresholdsChanged': False}
        return {**value, 'digest': digest(value)}
    raise ValueError('当前商品不能从原冻结摘要精确重建；不覆盖旧母版事实或来源')
