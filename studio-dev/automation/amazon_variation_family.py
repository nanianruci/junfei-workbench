"""Verify real Amazon variation membership against an immutable SKU/ASIN baseline.

ERP acceptance, SKU prefixes and a matching child count are not relationship
evidence. This module never creates, deletes or republishes a listing.
"""
import re
from urllib.parse import urlsplit

ORIGINS = {'UK': 'https://sellercentral.amazon.co.uk',
           'US': 'https://sellercentral.amazon.com'}
MARKET_LABELS = {'UK': '英国', 'US': '美国'}
ASIN = re.compile(r'[A-Z0-9]{10}')


def assess(expected, observed):
    """Return relationship status, without treating missing observations as a pass.

    ``expected.children`` contains the original SKU and already observed ASIN.
    ``observed.children`` must come from the *expanded Amazon family*, rather
    than from an ERP container or an inventory search for the SKU prefix.
    """
    issues = []

    def issue(code, **details):
        issues.append({'code': code, **details})

    children = expected.get('children') or []
    wanted = {str(c.get('sku', '')): c for c in children}
    if (len(children) < 2 or len(wanted) != len(children) or '' in wanted
            or not expected.get('parentSku') or expected['parentSku'] in wanted
            or any(not ASIN.fullmatch(str(c.get('asin', ''))) for c in children)):
        raise ValueError('Original parent SKU and unique child SKU/ASIN baseline are required')
    market = expected.get('marketplace')
    if market not in ORIGINS:
        raise ValueError('Unsupported marketplace')
    parts = urlsplit(str(observed.get('url', '')))
    origin = parts.scheme + '://' + parts.netloc
    header = ' '.join(str(observed.get('selectedHeader', '')).split())
    expected_header = expected['seller'] + ' ' + MARKET_LABELS[market]
    if (origin != ORIGINS[market] or header != expected_header
            or str(observed.get('storeId')) != str(expected.get('storeId'))):
        issue('TARGET_IDENTITY_MISMATCH', origin=origin, selectedHeader=header)
    if observed.get('source') != 'ziniao_cli_amazon_inventory':
        issue('AMAZON_OBSERVATION_REQUIRED')
    if not observed.get('observedAt'):
        issue('OBSERVATION_TIME_MISSING')
    if observed.get('relationshipEvidence') != 'expanded_variation_family':
        issue('EXPANDED_AMAZON_FAMILY_REQUIRED')
    if observed.get('parentSku') != expected['parentSku']:
        issue('PARENT_SKU_NOT_VERIFIED', expected=expected['parentSku'],
              observed=observed.get('parentSku'))
    parent_asin = str(observed.get('parentAsin') or '')
    if not ASIN.fullmatch(parent_asin):
        issue('PARENT_ASIN_NOT_VERIFIED')
    elif expected.get('parentAsin') and expected['parentAsin'] != parent_asin:
        issue('EXISTING_PARENT_ASIN_CHANGED', expected=expected['parentAsin'],
              observed=parent_asin)

    actual = observed.get('children') or []
    skus = [str(c.get('sku', '')) for c in actual]
    if len(set(skus)) != len(skus):
        issue('DUPLICATE_CHILD_SKU')
    if set(wanted) - set(skus):
        issue('MISSING_CHILDREN', skus=sorted(set(wanted) - set(skus)))
    if set(skus) - set(wanted):
        issue('UNEXPECTED_CHILDREN', skus=sorted(set(skus) - set(wanted)))
    for child in actual:
        sku = str(child.get('sku', ''))
        if sku not in wanted:
            continue
        if child.get('asin') != wanted[sku]['asin']:
            issue('ORIGINAL_CHILD_ASIN_CHANGED', sku=sku,
                  expected=wanted[sku]['asin'], observed=child.get('asin'))
        if (child.get('parentSku') != expected['parentSku']
                or child.get('parentAsin') != parent_asin):
            issue('CHILD_IN_DIFFERENT_FAMILY', sku=sku)
    verified = not issues
    status = 'verified' if verified else 'unverified'
    if (not verified and observed.get('inventoryCoverage') == 'complete'
            and observed.get('standaloneOriginalChildren') is True):
        status = 'needs_relationship_repair'
    return {'status': status, 'verified': verified,
            'scope': 'actual_amazon_parent_child_membership',
            'storeId': expected.get('storeId'), 'marketplace': market,
            'parentSku': expected['parentSku'], 'parentAsin': parent_asin or None,
            'expectedChildCount': len(children),
            'verifiedChildCount': len(children) if verified else 0,
            'originalChildSkusAndAsinsPreserved': verified,
            'observedAt': observed.get('observedAt'), 'issues': issues,
            'erpAcceptedIsNotFamilyVerification': True}
