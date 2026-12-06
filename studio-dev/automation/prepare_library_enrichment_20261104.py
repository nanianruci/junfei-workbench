import json,re
from pathlib import Path
O=Path(__file__).resolve().parents[1]/'outputs/cyclic30-A1CL1EHU54VFT9-20261104'
def read(n):return json.loads((O/n).read_text(encoding='utf8'))
chosen={
 'B0HQ6T361R':['B0HJZYKLQX'],
 'B0HPSZWBCT':['B0HN4D6VQM','B0HN43KB16','B0HN438M8Q','B0HN4378CT','B0HN446J6T'],
 'B0HNP3KW79':['B0HP1NYB62','B0HP1X5KY5','B0HP1Q7HRG','B0HNPL1RXZ','B0HNPHRF6S']}
patches=[]
for a,asins in chosen.items():
 v=read('full-variants-'+a+'-parsed.json');f=v['fields'];vv=f['variationValues'][0];dims=f['dimensions'][0];av=f['dimensionValuesDisplayData'][0]
 children=[{'asin':asin,**dict(zip(dims,values)),'url':'https://www.amazon.com/dp/'+asin} for asin,values in av.items()]
 assert len(children)==len(vv['color_name'])*len(vv['size_name'])
 d=read(('competitor-search-'+a+'.json') if a!='B0HNP3KW79' else ('search-'+a+'-visible.json'));records=[]
 for ca in asins:
  x=next(x for x in d['products'] if x['asin']==ca)
  rs=x.get('ranks') or [{'value':int(m[0].replace(',','')),'category':m[1].strip()} for m in re.findall(r'#([\d,]+)\s*in\s*([^\n]+)',x['raw'])]
  assert rs and all(r['value']>0 for r in rs)
  records.append({'asin':ca,'title':x['title'],'ranks':rs,'sellerName':x.get('sellerName'),'url':'https://www.amazon.com/dp/'+ca,'searchUrl':d['url'],'checkedAt':d['checkedAt'],'evidenceRaw':x['raw'],'match':'同款颜色或尺码变体；已核对参考图片，不将同父体当独立销量累加'})
 patches.append({'asin':a,'colors':vv['color_name'],'sizes':vv['size_name'],'parentAsin':f['parentAsin'][0],'variants':children,'sourceUrl':v['url'],'checkedAt':v['checkedAt'],'variationEvidence':'full-variants-'+a+'-raw.json','competitorAsins':asins,'rankedCompetitors':records,'competitorEvidence':('competitor-search-'+a+'.json') if a!='B0HNP3KW79' else ('search-'+a+'-visible.json')})
 print(a,len(vv['color_name']),len(vv['size_name']),len(children),'competitor ASINs',len(records))
(O/'library-full-variants-competitors-patch.json').write_text(json.dumps({'accountId':1,'instruction':'全部颜色尺码采集；每款保留一个已核验货源，不逐色记录货源；竞品有几个算几个，最多5个','products':patches},ensure_ascii=False,indent=2),encoding='utf8')
