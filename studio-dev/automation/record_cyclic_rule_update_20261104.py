"""Preserve the user rule update and the current, unqualified research checkpoint."""
import hashlib,json
from decimal import Decimal,ROUND_CEILING
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/cyclic30-A1CL1EHU54VFT9-20261104'
cfg=json.loads((ROOT/'automation/config.json').read_text(encoding='utf-8'))
pricing=cfg['pricing'];weight=Decimal('.45');dims=[45,30,3]
charge=max(weight,Decimal(45*30*3)/Decimal(str(pricing['volumetric_divisor'])))
quotes=[]
for channel in pricing['preferred_channels']['US']:
    filename,code=channel.split('|');path=ROOT/'listing-workbench/data/logistics'/filename
    raw=path.read_bytes();table=json.loads(raw)
    for row in table['records']:
        if row.get('channel_code')!=code or row.get('country_code')!='US':continue
        grams=(charge*1000).to_integral_value(rounding=ROUND_CEILING)
        if not Decimal(str(row['start_weight']))<=grams<=Decimal(str(row['end_weight'])):continue
        freight=charge*Decimal(str(row['first_freight']))+Decimal(str(row['handling_fee']))
        total=Decimal(52)+freight+Decimal(7)
        net=Decimal(str(pricing['exchange_rate_cny_per_usd']))*(1-Decimal(str(pricing['platform_fee_rate'])))
        formula_price=(total*(1+Decimal(str(pricing['cost_markup_rate'])))/net).quantize(Decimal('.01'),rounding=ROUND_CEILING)
        quotes.append({'channel':channel,'source_row':row['source_row'],'source_date':table.get('source_header'),'sha256':hashlib.sha256(raw).hexdigest(),
                       'rate_rmb_kg':row['first_freight'],'handling_rmb':row['handling_fee'],'freight_rmb':str(freight),'total_cost_rmb':str(total),
                       'formula_price_usd':str(formula_price),'profit_at_formula_price_rmb':str(formula_price*net-total),
                       'observed_candidate_price_usd':'32.99','profit_at_observed_candidate_price_rmb':str(Decimal('32.99')*net-total)})
record={'date':'2026-11-04','accountId':1,'asin':'B0HQ6T361R','status':'source_and_profit_review_pending','qualified':False,'imported':False,
        'rank':{'asin':'B0HJZYKLQX','value':4000225,'category':'Clothing, Shoes & Jewelry','secondaryRank':20466,'secondaryCategory':"Women's Cardigans",
                'source':'Amazon search page extension','evidence':'search-B0HQ6T361R-visible.json','same_product_visual_evidence':['candidate-cardigan.png','ranked-cardigan.png'],
                'judgment':'搜索首项拼图包含候选同款模特及短裤搭配，纽扣、V领、落肩与双口袋结构一致；有排名，可继续货源核算。'},
        'supplier':{'offer_id':'1071423095677','source_url':'https://detail.1688.com/offer/1071423095677.html','variant':'驼色 M','purchase_price_rmb':52,
                    'public_sales_raw':'已售400+件','moq_raw':'2件起批','packaging_weight_g':450,'packaging_dimensions_cm':dims,
                    'packaging_evidence':'supplier-1071423095677-camel-packaging.json','domestic_freight_raw':'运费¥7起，送至江苏徐州'},
        'chargeable_weight_kg':str(charge),'quote_scenarios':quotes,'scope':'conditional_base_scenario_only',
        'pending':['核对货源驼色图片和实际款式细节；供应商品牌字段不作为Amazon品牌',
                   '7元为页面国内运费起价，未证明实际仓库运费；本核算仅采用7元基础情景',
                   '报价表日期和档位已保存，当前适用性、渠道限制及附加费未证实',
                   '最低2件及混批适用条件需如实保留；未下单',
                   '工作台auth/status返回账号1，但页面initServer加载失败，尚未诊断；未入库'],
        'note':'16 dated Generic observations in the discovery ledger are not 16 distinct qualified styles. No new library import.'}
(OUT/'verification-B0HQ6T361R.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
files=[Path('C:/Users/ExampleUser00/.codex/skills/cyclic-product-discovery/SKILL.md'),Path('C:/Users/ExampleUser00/.codex/skills/amazon-full-pipeline/SKILL.md'),ROOT/'automation/config.json',ROOT/'automation/pipeline.py',ROOT/'automation/test_pipeline.py']
receipt={'date':'2026-11-04','instruction':cfg['selection']['same_product_rank_policy']['instruction'],
         'changes':['同款任意卖家排名','1688货源按钮及异步标签','公开销量优先核对目标规格','按配置公式核算成本利润后入围入库'],
         'validation':{'skills_validated':2,'automation_tests_passed':26},'live_exe_rebuilt':False,'library_imports':0,
         'files':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]}
(ROOT/'automation/data/cyclic-rule-update-20261104.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'rule_saved':True,'quote_scenarios':len(quotes),'qualified':False,'imported':False},ensure_ascii=False))
