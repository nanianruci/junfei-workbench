export function boundZipKnitSource(input){
 const text=String(input.goods?.description||'').replace(/<br\s*\/?\s*>/gi,'\n').replace(/\r\n/g,'\n');
 const lines=text.split('\n'),line=label=>{const found=lines.filter(x=>x.startsWith(label+':'));return found.length===1?found[0].slice(label.length+1).trim():null;};
 const facts=input.publicationFacts||{},bound=facts.boundSupplierSource,source=input.goods?.sourceUrl,basis=facts.specialSizeTypeEvidence?.basis||{},rawStyle=lines.filter(x=>x.startsWith('Style:'));
 if(!/^https:\/\/detail\.1688\.com\/offer\/\d+\.html$/.test(source||'')||bound?.source!=='bound_supplier_source'||bound.sourceUrl!==source||!bound.retrievedAt||!/^[a-f0-9]{64}$/.test(bound.sourceFactsSha256||'')||
    facts.specialSizeTypeEvidence?.sourceUrl!==source||basis.productCategory!=='服装'||!['拉链','针织','开衫'].every(x=>String(basis.supplierTitle||'').includes(x))||
    facts.waterResistanceLevelSource?.basis?.classification!=='ordinary_apparel'||!(/\bcardigan\b/i.test(input.goods?.title||''))||!(/\bknit(?:ted)?\b.*\bcardigan\b/i.test(lines[0]||''))||
    line('Material')!=='Acrylic blend'||line('Closure')!=='Full-front two-way metal zipper'||line('Body')!=='Plain knit, solid color'||line('Shoulder seams')!=='Raised raglan'||line('Collar')!=='Tall and ribbed; stands or folds'||line('Sleeves')!=='Long, with broad ribbed cuffs'||
    rawStyle.length>1||(rawStyle.length===1&&!/^Zip-front knit cardigan$/i.test(line('Style')||''))||
    /\b(?:heated|heating|battery|batteries|electric|electronic|chemical|flammable|protective|retardant|pesticide)\b/i.test(JSON.stringify({goods:input.goods,facts})))return null;
 return {source,bound,facts,material:line('Material'),supplierTitle:basis.supplierTitle};
}
