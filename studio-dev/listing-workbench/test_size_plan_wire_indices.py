import copy
import unittest
import size_plan_wire as wire


def inputs(index):
    chart={'style':'measurement-table-v1','source':'https://supplier/item',
           'columns':['Size','Bust'],'rows':[{'size':'M','Bust':'84'}],
           'sourceEvidence':{'sourceImageIndex':14,'sourceImage':'/uploads/'+'a'*32+'.jpg',
                             'sha256':'b'*64,'sourceUrl':'https://supplier/item'}}
    recipe={'sizeRenderingPolicy':'verified-typeset-v1','sizeLayoutCompiler':'layout-contract-v2',
            'count':7,'references':['a','b','c'],'apparelSuite':{'sizeChart':chart,
             'primaryReferenceIndex':0,'slots':[{'kind':k}for k in ['white','seller','seller','ins','ins','ins','size']]}}
    proposal={'shots':[{'sourceIndex':i%3}for i in range(6)]+[
        {'kind':'size','sourceIndex':index,'layout':'feature','evidence':'Verified source size table'}]}
    return proposal,recipe


class SupplierIndexWireTests(unittest.TestCase):
    def test_supplier_number_is_not_photo_reference_number(self):
        proposal,recipe=inputs(14);before=copy.deepcopy(proposal)
        fixed=wire.canonicalize(proposal,recipe)
        self.assertEqual(fixed['shots'][6]['sourceIndex'],0)
        self.assertEqual(fixed['shots'][6]['sizeSourceContext']['originalSourceIndex'],14)
        self.assertEqual(fixed['shots'][:6],proposal['shots'][:6])
        self.assertEqual(proposal,before)

    def test_arbitrary_out_of_range_index_is_not_repaired(self):
        proposal,recipe=inputs(15)
        self.assertEqual(wire.canonicalize(proposal,recipe),proposal)

    def test_missing_photo_hash_or_wrong_source_blocks_supplier_mapping(self):
        for key in ('sha256','sourceUrl'):
            proposal,recipe=inputs(14);recipe['apparelSuite']['sizeChart']['sourceEvidence'].pop(key)
            self.assertEqual(wire.canonicalize(proposal,recipe),proposal)

    def test_invalid_product_photo_reference_is_never_normalized(self):
        proposal,recipe=inputs(14);proposal['shots'][2]['sourceIndex']=14
        self.assertEqual(wire.canonicalize(proposal,recipe),proposal)

    def test_legacy_null_mapping_and_real_photo_context_remain_compatible(self):
        proposal,recipe=inputs(None)
        self.assertIsNone(wire.canonicalize(proposal,recipe)['shots'][6]['sizeSourceContext']['originalSourceIndex'])
        proposal,recipe=inputs(1)
        self.assertEqual(wire.canonicalize(proposal,recipe),proposal)


if __name__=='__main__':unittest.main()
