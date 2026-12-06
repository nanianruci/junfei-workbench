// An explicit unknown, not a guessed manufacturing method or supplier proof.
export function unspecifiedSweatshirtWeave(input,meta,target){
 const e=input.ukPreparation?.sweatshirtWeave;if(e?.source!=='supplier_not_specified')return null;
 const us=input.usPreparation?.sweatshirtFacts,b=input.publicationFacts?.boundSupplierSource;
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content;
 const p=schema.properties?.weave_type?.items?.properties?.value;
 if(meta.country_code!=='GB'||meta.locale!=='en_GB'||meta.product_type_name!=='SWEATSHIRT'||e.schemaHash!==meta.hash||
    e.productId!==input.productId||e.sourceUrl!==input.goods.sourceUrl||e.value!=='Not specified'||e.supplierVerified!==false||
    e.actualWeaveKnown!==false||e.declarationOnly!==true||e.humanReviewed!==false||e.scope!=='missing_catalogue_attribute_only'||
    us?.source!=='bound_supplier_womens_half_zip_sweatshirt'||us.sourceFactsSha256!==e.sourceFactsSha256||us.productId!==input.productId||
    us.sourceUrl!==e.sourceUrl||us.supplierModel!==input.publicationFacts?.supplierModelNumber||
    b?.source!=='bound_supplier_source'||b.sourceFactsSha256!==e.sourceFactsSha256||b.sourceUrl!==e.sourceUrl||
    !/^[a-f0-9]{64}$/.test(e.sourceFactsSha256||'')||!/^[a-f0-9]{64}$/.test(e.sourceObservationSHA256||'')||
    input.publicationFacts?.weaveTypeEvidence||p?.type!=='string'||['enum','const','pattern','format'].some(k=>Object.hasOwn(p,k))||
    !p?.anyOf?.some(v=>v.type==='string'&&!['enum','pattern','format','const'].some(k=>Object.hasOwn(v,k)))||
    e.value.length<(p.minLength??0)||e.value.length>(p.maxLength??10000)||
    target.countryCode!=='GB'||target.languageTag!=='en_GB'||schema.$defs?.marketplace_id?.default!==target.marketplaceId)
  throw Error('原货源未说明声明或实际英国自由文本schema不符');
 return {value:'Not specified',language_tag:target.languageTag,marketplace_id:target.marketplaceId};
}
