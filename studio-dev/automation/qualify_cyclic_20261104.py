"""Qualify reviewed batch facts, preserving original task claims and quote assumptions."""
import argparse,csv,hashlib,json,re
from datetime import date
from decimal import Decimal,ROUND_CEILING
from pathlib import Path
from pipeline import Pipeline,CHECKS
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/cyclic30-A1CL1EHU54VFT9-20261104'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def source(url,raw,when):return {'url':url,'raw':raw,'checked_at':when}
def quotes(spec,cfg):
    pricing=cfg['pricing'];D=lambda v:Decimal(str(v))
    l,w,h=spec['dimensions_cm'];charge=max(D(spec['weight_g'])/1000,D(l*w*h)/D(pricing['volumetric_divisor']))
    output=[]
    for channel in pricing['preferred_channels']['US']:
        filename,code=channel.split('|');path=ROOT/'listing-workbench/data/logistics'/filename;raw=path.read_bytes();table=json.loads(raw)
        for row in table['records']:
            if row.get('country_code')!='US' or row.get('channel_code')!=code:continue
            grams=(charge*1000).to_integral_value(rounding=ROUND_CEILING)
            if not D(row['start_weight'])<=grams<=D(row['end_weight']):continue
            freight=charge*D(row['first_freight'])+D(row['handling_fee'])+D(pricing['draft_estimation']['surcharge_rmb'])
            total=D(spec['purchase_rmb'])+freight+D(spec['domestic_rmb_base'])+D(pricing['draft_estimation']['other_costs_rmb'])
            net=D(pricing['exchange_rate_cny_per_usd'])*(1-D(pricing['platform_fee_rate']))
            price=(total*(1+D(pricing['cost_markup_rate']))/net).quantize(D('.01'),rounding=ROUND_CEILING)
            output.append({'channel':channel,'source_row':row['source_row'],'quote_source_header':table.get('source_header'),'quote_sha256':hashlib.sha256(raw).hexdigest(),
                'chargeable_weight_kg':str(charge),'rate_rmb_per_kg':row['first_freight'],'handling_fee_rmb':row['handling_fee'],'freight_rmb':str(freight),'total_cost_rmb':str(total),'formula_price_usd':str(price),
                'market_price_usd':spec['market_price_usd'],'profit_at_market_price_rmb':str(D(spec['market_price_usd'])*net-total),'profit_at_formula_price_rmb':str(price*net-total),
                'scope':'quote_based_draft_base_scenario','assumptions':['国内运费采用页面基础情景：'+spec['domestic_raw']+'；未证明实际仓库结算价','未确认附加费及其他费用按已授权草稿情景计0；不是实际费用证明','报价表有效期及渠道限制未重新确认，发布前须复核']})
    return sorted(output,key=lambda q:D(q['total_cost_rmb']))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--commit',action='store_true');ap.add_argument('--asin',action='append');args=ap.parse_args()
    cfg=read(ROOT/'automation/config.json');specs=read(ROOT/'automation/cyclic_qualification_specs_20261104.json')
    claims={r['asin']:r for r in read(OUT/'pipeline-candidates.json')};p=Pipeline(ROOT/'automation/data/pipeline.sqlite3',cfg)
    curated=read(OUT/'qualified-products.json') if (OUT/'qualified-products.json').exists() else []
    for spec in specs:
        asin=spec['asin']
        if args.asin and asin not in args.asin:continue
        claim=claims[asin];job=claim['job_id'];task=p.get(job);taskcfg=json.loads(task['config'])
        if task['stage']>=2:
            if not any(r['asin']==asin for r in curated):raise ValueError('Task completed but local reviewed record missing; reconcile first')
            continue
        amazon=read(OUT/f'detail-{asin}.json');dated=read(OUT/spec['date_file']);search=read(OUT/spec['search_file']);supplier=read(OUT/spec['supplier_file']);seller=read(OUT/f"seller-{spec['seller_id']}.json")
        assert amazon['brand']=='Brand: Generic'
        de=next(x for x in dated['dateElements'] if x['id']=='seller-sprite-extension-quick-view-listing')
        assert re.search(r'上架时间\s*[:：]?\s*'+spec['date'],de['text'])
        ranked=next(x for x in search['products'] if x['asin']==spec['matched_asin'])
        observed_ranks=ranked.get('ranks') or [{'value':int(v.replace(',','')),'category':c.strip()} for v,c in re.findall(r'#([\d,]+)\s*\nin\s*([^\n]+)',ranked['raw'])]
        assert {'value':spec['matched_rank'],'category':spec['rank_category']} in observed_ranks
        assert '\nCN\n' in seller['text'] and 'Shipper / Seller' in amazon['text'] and spec['seller_name'] in amazon['text']
        qs=quotes(spec,cfg);assert qs and Decimal(qs[0]['profit_at_market_price_rmb'])>0
        when=search['checkedAt'];url='https://www.amazon.com/dp/'+asin;su='https://detail.1688.com/offer/'+spec['supplier_id']+'.html'
        ds={**source(url,de['text'],dated['checkedAt']),'capture_type':'sellersprite_browser_extension','tool':'SellerSprite','asin':asin,'element_id':de['id']}
        patent={'status':'skipped_by_user','searchPerformed':False,'instruction':taskcfg['selection']['patent_search_policy']['instruction'],'judgment':'按用户要求未检索，不作无专利或不侵权结论。'}
        brand={**source(url,'Brand: Generic\n'+amazon['title'],amazon['checkedAt']),'observedBrand':'Generic','status':'clear','query':asin+' Amazon Brand','judgment':'Amazon品牌字段明确Generic，仅证明本次品牌准入。'}
        marks={**source(su,'目标产品照片无可见第三方品牌Logo；页面供应商品牌不写入Listing。\n'+supplier['text'][:600],supplier['checkedAt']),'status':'clear','query':spec['supplier_variant']+' visible marks','searchPerformed':False,'scope':'visible_product_brand_marks_only','judgment':'已看目标商品照片，未见商品上的第三方品牌/Logo；只作可见标识核查，未进行商标数据库检索，不保证不存在权利风险。'}
        image={**source(su,'已实际查看 '+spec['source_visual']+'；供应商页面图片按用户默认采用，非商家许可。',supplier['checkedAt']),'status':'user_default','basis':'user_default_supplier_use_not_supplier_license','visuallyReviewed':True,'noUnauthorizedMarks':True,'query':spec['supplier_id']+' target image','judgment':'已核对目标款式图片，排除供应商网页Logo；不使用Amazon竞品图作生产素材。'}
        ledger=ROOT/taskcfg['selection']['selected_ledger']
        item={'asin':asin,'marketplace':'US','seller_id':spec['seller_id'],'collection_date':'2026-11-04','freshness_scope':'sellersprite_product_listing','product_listing_date':spec['date'],'product_listing_source':ds,
              'seller_country':'CN','seller_country_source':source(seller['url'],seller['text'][seller['text'].index('Detailed Seller Information'):seller['text'].index('Shipping Policies')],seller['checkedAt']),
              'fulfillment_type':'FBM','fulfillment_source':source(url,amazon['text'][amazon['text'].index('Shipper / Seller'):amazon['text'].index('Shipper / Seller')+190],amazon['checkedAt']),
              'precise_keyword':search['keyword'],'front_search':{**source(search['url'],'标题首句搜索，核对搜索结果同款和销售排名。',when),'status':'opened'},
              'match':{'asin':spec['matched_asin'],'level':'exact','source':source('https://www.amazon.com/dp/'+spec['matched_asin'],spec['match_judgment'],when)},
              'matched_rank':{**source(search['url'],ranked['raw'],when),'source':'Amazon search page extension','capture_type':'browser_search_card','asin':spec['matched_asin'],'value':spec['matched_rank'],'category':spec['rank_category']},
              'ip_checks':{'brand':brand,'trademark':marks,'designPatent':patent,'utilityPatent':patent,'imageRights':image},
              'dedupe':{'ledger_path':str(ledger.resolve()),'ledger_sha256':hashlib.sha256(ledger.read_bytes()).hexdigest()},
              'daily_quota':{'marketplace':'US','seller_id':spec['seller_id'],'collection_date':'2026-11-04','count_after_selection':spec['quota'],'source':source('https://www.amazon.com/s?me='+spec['seller_id']+'&s=date-desc-rank','本批次同店入选序号'+str(spec['quota'])+'，父款/样式去重见批次明细。',when)}}
        record={**spec,'qualified':True,'imported':False,'qualification_scope':'positive_estimated_profit_under_configured_base_scenario','quote_scenarios':qs,'selected_quote':qs[0],'job_id':job,'accountId':1,'selected_at':date.today().isoformat(),
                'production_ready':False,'patents':'未检索','supplierLicenseObtained':False,'style_deduplication':'同父款及颜色尺码变体只计一款','evidence_files':[spec['search_file'],spec['date_file'],spec['supplier_file'],spec['source_visual'],*spec['match_images']]}
        ev={'job_id':job,'stage':'selection','simulated':False,'summary':'标题首句同款排名、Generic、30天日期、CN/FBM、同款货源及配置基础情景正利润核验；非最终刊登价格。','checks':dict.fromkeys(CHECKS['selection'],True),'selection_evidence':item,'profit_evidence':record,'sources':[ds,source(su,supplier['text'],supplier['checkedAt'])],'artifacts':[str((OUT/f).resolve()) for f in record['evidence_files']]}
        save(OUT/f'selection-evidence-{asin}.json',ev)
        if args.commit:
            if task['stage']==0:p.finish(job,task['token'],ev)
            current=p.get(job)
            if current['stage']==1:
                cl=p.claim(job);p.finish(job,cl['token'],{'job_id':job,'stage':'sourcing','simulated':False,'summary':'同款目标规格及公开包装件重尺/采购价已核对，按用户默认供应商图使用规则，保存报价估算范围。','checks':dict.fromkeys(CHECKS['sourcing'],True),'sources':[source(su,supplier['text'],supplier['checkedAt'])],'artifacts':[str((OUT/spec['supplier_file']).resolve())],'sourcing_evidence':record})
            curated=[r for r in curated if r['asin']!=asin]+[record];save(OUT/'qualified-products.json',curated)
        print(json.dumps({'asin':asin,'committed':args.commit,'profit_rmb':qs[0]['profit_at_market_price_rmb'],'formula_usd':qs[0]['formula_price_usd']},ensure_ascii=False))
    p.db.close()
if __name__=='__main__':main()
