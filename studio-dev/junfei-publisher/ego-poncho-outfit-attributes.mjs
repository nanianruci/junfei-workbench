// Catalogue values are backed by the frozen actual supplier record. Unknown
// fastening remains unknown; sleeve drapes do not become invented fitted sleeves.
export function ponchoOutfitAttributes(input,meta,target=input.destination,{uk=false,categoryChoice}={}){
 const e=input.usPreparation?.ponchoOutfitFacts;if(!e||meta.product_type_name!=='COORDINATED_OUTFIT')return null;
 const facts=input.publicationFacts||{},description=String(input.goods?.description||'').replace(/<br\s*\/?\s*>/gi,'\n');
 if(e.source!=='bound_supplier_poncho_trouser_outfit'||e.version!=='bound-poncho-trouser-outfit-v1'||
    e.productId!==input.productId||e.sourceUrl!==input.goods.sourceUrl||e.sourceUrl!==facts.boundSupplierSource?.sourceUrl||
    e.sourceFactsSha256!==facts.boundSupplierSource?.sourceFactsSha256||!/^[a-f0-9]{64}$/.test(e.sourceFactsSha256)||
    e.supplierModel!==facts.supplierModelNumber||e.quantity!==2||JSON.stringify(e.components)!==JSON.stringify(['Poncho Top','Pants'])||
    e.supplierSleeve!=='无袖'||e.sleeveLength!=='sleeveless'||e.supplierStyle!=='休闲'||e.style!=='Casual'||
    e.closure!=='Not specified'||!e.closureBasis||e.ordinaryUnpoweredTextile?.inferred!==true||e.ordinaryUnpoweredTextile?.supplierVerified!==false||
    !/^Material: 95% polyester, 5% elastane\r?$/im.test(description)||!/Women's.*Poncho.*Pants/i.test(description)||
    /\b(?:heated|battery|batteries|electric|chemical|protective)\b/i.test(input.goods.title+' '+description))throw Error('两件套目录缺少原同货源或真实部件依据');
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content;
 const country=uk?'GB':'US',language=uk?'en_GB':'en_US';
 if(meta.country_code!==country||meta.locale!==language||!meta.hash||target.countryCode!==country||target.languageTag!==language||
    schema.$defs?.marketplace_id?.default!==target.marketplaceId||(!uk&&e.usSchemaHash!==meta.hash))throw Error('两件套实际schema站点不符');
 const resolve=d=>d?.$ref?.startsWith('#/$defs/')?schema.$defs[d.$ref.slice(8)]:d;
 const permits=(d,v)=>{d=resolve(d);return !!d&&(d.enum?d.enum.includes(v):d.anyOf?d.anyOf.some(x=>permits(x,v)):d.type===typeof v);};
 const props=schema.properties,attrs={},evidence={},market=target.marketplaceId;
 const loc=(key,value)=>{const p=props[key]?.items?.properties;if(!permits(p?.value,value))throw Error('实际套装schema不接受有据属性 '+key);return{value,...(p.language_tag?{language_tag:language}:{}),...(p.marketplace_id?{marketplace_id:market}:{})};};
 attrs.style=[loc('style',e.style)];attrs.included_components=e.components.map(v=>loc('included_components',v));
 const cp=props.closure?.items?.properties,sp=props.sleeve?.items?.properties;
 if(!permits(cp?.type?.items?.properties?.value,e.closure)||!permits(sp?.type?.items?.properties?.value,'Sleeveless')||
    !permits(sp?.length_description?.items?.properties?.value,'sleeveless'))throw Error('实际套装schema无法准确表示未知闭合或供应商无袖');
 attrs.closure=[{type:[{value:e.closure,language_tag:language}],marketplace_id:market}];
 attrs.sleeve=[{type:[{value:'Sleeveless',language_tag:language}],length_description:[{value:'sleeveless'}],marketplace_id:market}];
 attrs.supplier_declared_dg_hz_regulation=[loc('supplier_declared_dg_hz_regulation','not_applicable')];
 if(props.batteries_required)attrs.batteries_required=[loc('batteries_required',false)];
 if(uk){
  const path=String(categoryChoice?.text||target.categoryHints?.path||'').toLowerCase().replace(/[^a-z0-9]/g,'');
  if(path!=='fashionwomenclothingclothingsetstrousertopsets'||!input.goods.manufacturer)throw Error('英国两件套缺少实际女士长裤套装类目');
  attrs.item_type_name=[loc('item_type_name','Clothing Set')];attrs.manufacturer=[loc('manufacturer',input.goods.manufacturer)];
  const p=props.outer?.items?.properties,m=p?.material?.items?.properties;
  if(!permits(m?.value,'Synthetic'))throw Error('英国套装schema无法表示已知合成纤维分类');
  attrs.outer=[{material:[{value:'Synthetic',...(m.language_tag?{language_tag:language}:{})}],...(p.marketplace_id?{marketplace_id:market}:{})}];
 }
 for(const[key,value]of Object.entries(attrs))evidence[key]={source:key==='closure'?'unknown_source_fact_explicitly_not_specified':
  ['supplier_declared_dg_hz_regulation','batteries_required','outer','item_type_name'].includes(key)?'inferred_catalogue_classification':key==='manufacturer'?'frozen_goods':'bound_supplier_attribute',
  value:structuredClone(value),sourceUrl:e.sourceUrl,sourceFactsSha256:e.sourceFactsSha256,supplierVerified:!['closure','supplier_declared_dg_hz_regulation','batteries_required','outer','item_type_name','manufacturer'].includes(key),humanReviewed:false};
 return {attributes:attrs,evidence};
}
