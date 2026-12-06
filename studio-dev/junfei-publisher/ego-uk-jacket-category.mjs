export const UK_JACKET=/^Fashion\s+Women\s+Clothing\s+Coats\s+Jackets\s*&\s*Gilets\s+Jackets$/i;
export function ordinaryUsCasualJacket(input,source){
 const path=input.categoryHints?.path||input.destination?.categoryHints?.path;
 return source?.country_code==='US'&&source.product_type_name==='COAT'&&input.publicationFacts?.waterResistanceLevelSource?.basis?.classification==='ordinary_apparel'
  &&/^Clothing, Shoes & Jewelry\s*>\s*Women\s*>\s*Clothing\s*>\s*Coats, Jackets & Vests\s*>\s*Casual Jackets$/i.test(path||'')?path:null;
}
export function mapOrdinaryUkJacket(candidates,input,source){
 const path=ordinaryUsCasualJacket(input,source);if(!path)return null;
 const matches=candidates.filter(c=>UK_JACKET.test(c.text?.trim()||''));if(!matches.length)return null;
 if(matches.length!==1||!/^\d+(?:,\d+)+$/.test(matches[0].value||''))throw Error('英国普通女士夹克路径或节点不唯一');
 return {source:'verified_us_casual_jacket_to_observed_uk_jacket',sourcePath:path,sourceProductType:'COAT',targetPath:matches[0].text,targetValue:matches[0].value,humanReviewed:false};
}
