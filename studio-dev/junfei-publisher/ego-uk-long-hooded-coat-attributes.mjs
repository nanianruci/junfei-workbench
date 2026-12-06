// Extra GB COAT fields; preserve the already verified original US attributes.
export function supplementUkLongHoodedCoat(attributes,input,meta,prepared,categoryChoice){
 const f=input.usPreparation?.coatFacts;
 if(f?.source!=='bound_supplier_long_hooded_coat')return null;
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content;
 const target=prepared.destination,bound=input.publicationFacts?.boundSupplierSource;
 const path='Fashion Men Clothing Coats Jackets & Gilets Coats',norm=v=>String(v||'').replace(/\s*>\s*/g,' ').replace(/\s+/g,' ').trim();
 const description=String(input.goods.description).replace(/<br\s*\/?\s*>/gi,'\n');
 if(meta.country_code!=='GB'||meta.locale!=='en_GB'||meta.product_type_name!=='COAT'||!meta.hash||
    target.countryCode!=='GB'||target.languageTag!=='en_GB'||schema.$defs?.marketplace_id?.default!==target.marketplaceId||
    norm(categoryChoice?.text)!==path||norm(target.categoryHints?.path)!==path||
    f.productId!==input.productId||f.sourceUrl!==input.goods.sourceUrl||bound?.sourceUrl!==f.sourceUrl||
    bound.source!=='bound_supplier_source'||bound.sourceFactsSha256!==f.sourceFactsSha256||!/^[a-f0-9]{64}$/.test(f.sourceFactsSha256||'')||
    f.humanReviewed!==false||f.observedAt!==bound.retrievedAt||f.style!=='Long hooded faux suede coat'||
    f.supplierAttributes?.['材质成分']!=='聚酯纤维（涤纶）:100%'||f.supplierAttributes?.['门襟']!=='拉链'||
    f.wearer?.department!=='Mens'||f.wearer.gender!=='male'||f.wearer.ageRange!=='Adult'||
    !/^Material: 100% Polyester; lining 100% Polyester\r?$/m.test(description)||
    !description.split('\n').includes('Style: '+f.frozenStyle)||!input.goods.manufacturer)
  throw Error('英国男士长外套额外属性缺少原货源、原类目或冻结文案依据');
 const props=schema.properties,loc=value=>({value,language_tag:target.languageTag,marketplace_id:target.marketplaceId});
 const permits=(definition,value)=>(definition?.enum??definition?.anyOf?.flatMap(v=>v.enum??[])??[]).includes(value);
 if(!permits(props.outer?.items?.properties?.material?.items?.properties?.value,'Synthetic'))throw Error('英国实际COAT schema未提供Synthetic外层材质');
 const additions={item_type_name:[loc('Coat')],manufacturer:[loc(input.goods.manufacturer)],
  outer:[{material:[{value:'Synthetic',language_tag:target.languageTag}],marketplace_id:target.marketplaceId}]};
 const choice=input.ukPreparation?.coatWeave;
 if(choice){
  if(input.publicationFacts.weaveTypeEvidence||choice.source!=='user_configured_defaults'||choice.productId!==input.productId||
     choice.supplierVerified!==false||choice.scope!=='missing_catalogue_attribute_only'||choice.value!=='Plain'||
     choice.schemaHash!==meta.hash||!choice.configuredAt||!choice.instruction?.trim()||!permits(props.weave_type?.items?.properties?.value,'Plain'))
   throw Error('英国织法目录默认与原商品或真实schema不符');
  additions.weave_type=[loc(choice.value)];
 }
 const result=structuredClone(attributes),evidence={};
 for(const [key,value]of Object.entries(additions)){
  if(!props[key])throw Error('英国实际COAT schema缺少 '+key);
  if(Object.hasOwn(result,key))continue;
  result[key]=value;evidence[key]=key==='weave_type'?structuredClone(choice):{
   source:key==='item_type_name'?'verified_category_mapping':'frozen_original_product_facts',humanReviewed:false,
   value:structuredClone(value),sourceUrl:f.sourceUrl,sourceFactsSha256:f.sourceFactsSha256,
   basis:key==='outer'?'100% Polyester shell maps to schema Synthetic':key==='manufacturer'?'frozen goods.manufacturer':'actual GB mens Coats leaf and COAT product type'};
 }
 return{attributes:result,evidence};
}
