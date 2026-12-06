import copy,unittest
from unittest.mock import Mock,patch
import colour_variant_source_context as context
import source_detail_contract as details

def fixture():
    refs=['navy-photo','khaki-photo'];hashes=['a'*64,'b'*64]
    value={'version':context.VERSION,'references':[{'url':u,'sha256':sha}for u,sha in zip(refs,hashes)],'primaryColourOnly':True,'qualityThresholdsChanged':False}
    value['digest']=context.digest(value)
    return refs,hashes,value

class VariantContextTests(unittest.TestCase):
    def test_original_seven_suite_requires_real_bound_colour_photos(self):
        refs=['burgundy-primary','burgundy-front','black-back'];hashes=['a'*64,'b'*64,'c'*64]
        url='https://detail.1688.com/offer/123456.html'
        req={'mode':'suite','count':7,'sourceDetailPolicy':'source-grounded-details-v1','references':refs,'referenceSha256':hashes,
             'apparelSuite':{'counts':{'white':1},'references':[{'sourceIndex':i,'sameProduct':True,'role':['primary','same_sku','detail'][i]}for i in range(3)]}}
        p={'id':'original','sku':'original-parent','masterColor':'Burgundy','sourceUrl':url,'sourceImport':{'supplier':{'url':url}},
           'supplierColorReferences':[{'url':ref,'sha256':sha,'color':'Black'if i==2 else'Burgundy','sourceSupplierUrl':url}for i,(ref,sha)in enumerate(zip(refs,hashes))]}
        groups={k:{'ready':True}for k in ['burgundy','black']}
        with patch('variant_colours.catalog',return_value=groups),patch('image_engine_gallery.source_hash',side_effect=lambda p,k,g:set(hashes[:2]if k=='burgundy'else hashes[2:])):
            value=context.build(req,p);self.assertEqual(value['targetColourKey'],'burgundy');self.assertEqual(value['references'][2]['supplierColourKey'],'black')
            p['supplierColorReferences'].pop()
            with self.assertRaisesRegex(ValueError,'唯一实际供应商颜色绑定'):context.build(req,p)
    def test_exact_reference_order_and_hashes_remain_required(self):
        refs,hashes,value=fixture();context.checked_context(value,refs,hashes)
        with self.assertRaises(ValueError):context.checked_context(value,refs[::-1],hashes)
        wrong=copy.deepcopy(value);wrong['primaryColourOnly']=False
        with self.assertRaises(ValueError):context.checked_context(wrong,refs,hashes)
    def test_colour_metadata_never_removes_a_real_structure_conflict(self):
        refs,hashes,value=fixture();response={'parts':[{'part':'pocket','surfacePattern':'plain','edgeFinish':'stitched','construction':'openings differ','sourceIndices':[0,1]}],
          'appearance':{'ground':'navy','motifs':'none'},'uncertainties':[],'conflicts':['Actual pocket construction differs.']}
        with self.assertRaisesRegex(ValueError,'Actual pocket construction differs'):
            details.observe(refs,hashes,Mock(return_value=response),verified_context=value)

if __name__=='__main__':unittest.main()
