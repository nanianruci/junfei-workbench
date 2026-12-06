"""Save user-directed weight basis and a conditional actual-weight price scenario."""
from pathlib import Path
from decimal import Decimal, ROUND_CEILING
import hashlib
import json

root = Path(__file__).resolve().parents[1]
policy = json.loads((root/'automation/config.json').read_text(encoding='utf-8'))['pricing']
quotes = []
for channel in policy['preferred_channels']['US']:
    filename, code = channel.split('|')
    raw = (root/'listing-workbench/data/logistics'/filename).read_bytes()
    table = json.loads(raw)
    for row in table['records']:
        if row.get('country_code') != 'US' or row.get('channel_code') != code:
            continue
        if not Decimal(str(row['start_weight'])) <= 650 <= Decimal(str(row['end_weight'])):
            continue
        freight = Decimal('0.650')*Decimal(str(row['first_freight']))+Decimal(str(row['handling_fee']))
        price = ((Decimal('68')+freight)*Decimal(str(1+policy['cost_markup_rate'])) /
                 (Decimal(str(policy['exchange_rate_cny_per_usd']))*(1-Decimal(str(policy['platform_fee_rate']))))).quantize(Decimal('.01'), rounding=ROUND_CEILING)
        quotes.append({'channel':channel,'channelName':row.get('channel_name'),
                       'sourceRow':row.get('source_row'),'sourceDate':table.get('source_header'),
                       'quoteSha256':hashlib.sha256(raw).hexdigest(),
                       'rateRmbKg':str(row['first_freight']),'handlingRmb':str(row['handling_fee']),
                       'freightRmb':str(freight),'conditionalPriceUsd':str(price)})
record = {'date':'2026-11-03','accountId':1,'productId':'IMP-US-B0GY4WTGN1',
          'sku':'WYJ20261103103550','instruction':'重量按货源的',
          'pricingWeightG':650,'basis':'user_directed_supplier_listed_weight',
          'sourceUrl':'https://detail.1688.com/offer/841842937008.html',
          'verifiedPackagedGrossWeight':False,'packageDimensionsCm':None,
          'supplierBodyDimensionsCm':[34,11,29],
          'bodyDimensionsUsedAsPackage':False,'costRmb':68,
          'quotes':quotes,'scope':'conditional_actual_weight_scenario_only',
          'condition':'Only applies if billable weight is 650g; volumetric weight, quote validity and channel eligibility remain unverified.',
          'sellingPriceConfirmed':False,'published':False}
target=root/'automation/data/woven-user-weight-pricing-20261103.json'
target.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
auth_path=root/'automation/data/woven-publication-authorization-20261103.json'
auth=json.loads(auth_path.read_text(encoding='utf-8'))
auth.update(pricingWeightG=650,weightBasis='user_directed_supplier_listed_weight',
            weightInstruction='重量按货源的',weightEvidence=str(target),
            missingInputs=['Package dimensions for volumetric billing or explicit user-specified selling price'])
auth_path.write_text(json.dumps(auth,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(record,ensure_ascii=False,indent=2))
