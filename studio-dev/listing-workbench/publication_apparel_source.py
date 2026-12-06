"""Source provenance and ordinary size-series classification; not supplier claims."""
import hashlib,json,re

def _ordinary_top_standard(facts,product,supplier):
 attrs=supplier['attributes'];title=supplier['title'];style=str(product.get('style')or'')
 text=' '.join(str(v or'')for v in(title,product.get('name'),style,attrs.get('特殊尺码'),attrs.get('尺码类型')))
 if (str(product.get('targetAudience','')).strip().lower()not in('women','女士','女性')
     or not re.search(r'T恤|上衣|衬衫|\bshirts?\b|\btops?\b',title,re.I)
     or re.search(r'开衫|外套|\bcardigan\b|petite|plus\s*size|big\s*(?:and|&)\s*tall|maternity|大码|加大码|孕妇|小个子|高个',text,re.I)
     or not str(attrs.get('衣长','')).startswith('普通款')):return False
 normal=lambda s:{'2XL':'XXL','XXXL':'3XL'}.get(str(s).strip().upper(),str(s).strip().upper())
 raw=attrs.get('尺码');observed={normal(s)for s in re.split(r'[,，、\s]+',raw.strip())if s}if isinstance(raw,str)else set()
 allowed={'S','M','L','XL','XXL','3XL'}
 eligible=product.get('sourceImport',{}).get('amazon',{}).get('listingEligibleVariants')
 if not isinstance(eligible,list)or not eligible or any(x.get('listingEligible')is not True or not x.get('sku')for x in eligible):return False
 selected={normal(x.get('supplierSize'))for x in eligible}
 if (not {'S','M','L'}.issubset(selected)or selected not in({'S','M','L','XL'},{'S','M','L','XL','XXL'},allowed)
     or not selected.issubset(observed)or not observed.issubset(allowed)):return False
 facts['specialSizeType']='Standard'
 facts['specialSizeTypeEvidence']={'source':'inferred_workbench_classification','inferred':True,
  'rule':'bound_ordinary_womens_tops_selected_standard_alpha_v2','sourceUrl':supplier['url'],
  'basis':{'productCategory':product['cat'],'targetAudience':product['targetAudience'],'supplierTitle':title,
   'supplierLength':attrs['衣长'],'selectedSupplierSizes':sorted(selected),'supplierAllSizes':raw,'selectedChildren':len(eligible)},
  'note':'依同源普通款女士上衣及实际拟售常规字母尺码推断Standard目录分类；不是供应商明确声明，不用成衣胸围推断人体体型。'}
 return True


def _ordinary_skirt_standard(facts,product,supplier):
 attrs=supplier['attributes'];title=supplier['title']
 text=' '.join(str(v or'')for v in(title,product.get('name'),product.get('style'),attrs.get('特殊尺码'),attrs.get('尺码类型')))
 if (str(product.get('targetAudience','')).strip().lower()not in('women','女士','女性')
     or not re.search(r'半身裙|中长裙|A字裙|\bskirts?\b',title,re.I)
     or re.search(r'petite|plus\s*size|big\s*(?:and|&)\s*tall|maternity|大码|加大码|孕妇|小个子|高个',text,re.I)
     or attrs.get('裙型')!='A型' or attrs.get('裙长')!='中长裙'):return False
 normal=lambda x:{'2XL':'XXL'}.get(str(x).strip().upper(),str(x).strip().upper())
 raw=attrs.get('尺码')
 observed={normal(x)for x in re.split(r'[,，、\s]+',raw.strip())if x}if isinstance(raw,str)else set()
 eligible=product.get('sourceImport',{}).get('amazon',{}).get('listingEligibleVariants')
 if not isinstance(eligible,list)or not eligible or any(x.get('listingEligible')is not True or not x.get('sku')for x in eligible):return False
 selected={normal(x.get('supplierSize'))for x in eligible}
 if selected!={'S','M','L','XL','XXL'}or observed!=selected:return False
 facts['specialSizeType']='Standard'
 facts['specialSizeTypeEvidence']={'source':'inferred_workbench_classification','inferred':True,
  'rule':'bound_womens_aline_midi_skirt_selected_s_to_xxl_v1','sourceUrl':supplier['url'],
  'basis':{'productCategory':product['cat'],'targetAudience':product['targetAudience'],'supplierTitle':title,
   'supplierSkirtShape':attrs['裙型'],'supplierSkirtLength':attrs['裙长'],'supplierAllSizes':raw,
   'selectedSupplierSizes':sorted(selected),'selectedChildren':len(eligible)},
  'note':'同源女士A型中长半身裙及实际S–XXL系列的Standard目录分类推断；不是供应商明确声明，不从成衣腰臀围推断人体体型。'}
 return True

def supplement(facts,product,supplier,same_source):
 if not same_source or product.get('cat')!='服装':return
 url=supplier.get('url');title=supplier.get('title');attrs=supplier.get('attributes')
 if not isinstance(url,str)or not re.fullmatch(r'https://detail\.1688\.com/offer/\d+\.html',url)or not isinstance(title,str)or not title.strip()or not isinstance(attrs,dict)or not supplier.get('retrievedAt'):return
 facts['boundSupplierSource']={'source':'bound_supplier_source','sourceUrl':url,'retrievedAt':supplier['retrievedAt'],
  'sourceFactsSha256':hashlib.sha256(json.dumps({'url':url,'title':title,'attributes':attrs},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
  'manufacturerModelRequired':False}
 if facts.get('specialSizeType'):return
 if _ordinary_skirt_standard(facts,product,supplier):return
 if _ordinary_top_standard(facts,product,supplier):return
 text=' '.join(str(v or'')for v in(title,product.get('name'),product.get('style'),attrs.get('特殊尺码'),attrs.get('尺码类型')))
 if str(product.get('targetAudience','')).lower()not in('women','女士','女性')or not re.search(r'开衫|\bcardigan\b',text,re.I)or re.search(r'petite|plus\s*size|big\s*(?:and|&)\s*tall|maternity|大码|加大码|孕妇|小个子|高个',text,re.I):return
 eligible=(product.get('sourceImport',{}).get('amazon',{}).get('listingEligibleVariants'))
 if not isinstance(eligible,list)or not eligible or any(x.get('listingEligible')is not True or not x.get('sku')for x in eligible):return
 sizes={x.get('supplierSize')for x in eligible}
 rule='bound_womens_cardigan_selected_s_to_xxl_v1'
 if sizes=={'S','M','L','XL'}:
  observed={v for v in re.split(r'[,，、\s]+',str(attrs.get('尺码','')).strip())if v}
  if observed!=sizes or not str(attrs.get('衣长','')).startswith('普通款'):return
  rule='bound_womens_cardigan_selected_s_to_xl_v1'
 elif sizes!={'S','M','L','XL','XXL'}:return
 facts['specialSizeType']='Standard'
 facts['specialSizeTypeEvidence']={'source':'inferred_workbench_classification','inferred':True,'rule':rule,'sourceUrl':url,
  'basis':{'productCategory':product['cat'],'targetAudience':product['targetAudience'],'supplierTitle':title,'selectedSupplierSizes':sorted(sizes),'supplierAllSizes':attrs.get('尺码'),'selectedChildren':len(eligible)},
  'note':'对当前实际拟售且货源完整覆盖的普通女士开衫字母尺码系列作Standard目录分类；供应商更大尺码原文保留，不声称供应商原文写有Standard，不使用成衣胸围推定人体体型。'}
