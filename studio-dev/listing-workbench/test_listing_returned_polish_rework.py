import copy
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import listing_returned_polish_rework as recovery


class ReturnedPolishReworkTests(unittest.TestCase):
    def test_returned_single_attribute_paragraph_keeps_every_word_and_number(self):
        notes=recovery.provider.DESCRIPTION_NOTES
        value={'description':'Coat\nMaterial: Polyester\nLong hooded coat with a zipper.\nSizes: S, M\n\nProduct: coat\n\n'+notes}
        result=recovery.normalize_returned_attribute_paragraph(value,'coat','US')
        self.assertIn('Style: Long hooded coat with a zipper.',result['description'])
        self.assertEqual(value['description'],result['description'].replace('Style: ',''))
        long=copy.deepcopy(value);long['description']=long['description'].replace('Sizes: S, M','Garment measurements (cm; Size / Length / Bust / Shoulder / Sleeve): S / 82 / 108 / 48 / 63')
        self.assertIn('Garment measurements: (cm; Size / Length / Bust / Shoulder / Sleeve)',recovery.normalize_returned_attribute_paragraph(long,'coat','US')['description'])
        value['description']=value['description'].replace('Sizes: S, M','More unlabeled text.\nSizes: S, M')
        with self.assertRaises(ValueError):recovery.normalize_returned_attribute_paragraph(value,'coat','US')

    def test_supplier_label_suffix_is_removed_without_changing_sizes(self):
        value={'description':'Sizes: S, M, L, XL, XXL (supplier labels)',
               'translations':{'description':'尺码: S、M、L、XL、XXL（供应商标识）'}}
        value.update({key:'Original '+key for key in ('title','highlights','bullets','terms')})
        result=recovery.normalized_polish(value)
        self.assertEqual(result['description'],'Sizes: S, M, L, XL, XXL')
        self.assertNotIn('供应商',result['translations']['description'])
        value['description']+='\nSizes: M (supplier labels)'
        with self.assertRaises(ValueError):recovery.normalized_polish(value)

    def test_metadata_reconciliation_rejects_changed_facts_locks_or_unverified_detail_bytes(self):
        old={'url':'/uploads/original.jpg','sha256':'old'}
        product={'id':'P','sourceUrl':'same','material':'polyester','observedAt':'2026-12-03T00:00:00.890Z',
                 'assets':[old],'supplierColorReferences':[old],'assetColorBindings':{old['url']:'Khaki'}}
        snapshot={'product':copy.deepcopy(product),'copy':None,'review':None}
        job={'inputSnapshot':snapshot,'inputDigest':'old-input','productId':'P','market':'US'}
        with tempfile.TemporaryDirectory() as folder:
            data=Path(folder);(data/'uploads').mkdir();(data/'uploads/detail.jpg').write_bytes(b'actual photo')
            current=copy.deepcopy(product);current['observedAt']='2026-12-03T00:00:00.89Z'
            current['assets']=[{'url':'/uploads/detail.jpg','sha256':hashlib.sha256(b'actual photo').hexdigest(),
              'referenceType':'supplier_product_detail','sourceSupplierUrl':'same','garmentColourNotUsed':True}]
            current['supplierColorReferences']=[];current['assetColorBindings']={}
            current['sourceAssetCorrectionHistory']=[{'asset':old,'reason':'Packed item removed from colour truth'}]
            state={'products':[current]}
            with patch.object(recovery.app_paths,'DATA',data),patch.object(recovery.provider,'listing_fact_context',return_value={'same':'facts'}):
                self.assertEqual(recovery.metadata_proof(job,state)['newModelCalls'],0)
                changed=copy.deepcopy(state);changed['products'][0]['material']='cotton'
                with self.assertRaises(ValueError):recovery.metadata_proof(job,changed)
                changed=copy.deepcopy(state);changed['copy']={'P-US':{'title':'new locked text'}}
                with self.assertRaises(ValueError):recovery.metadata_proof(job,changed)
                (data/'uploads/detail.jpg').write_bytes(b'changed photo')
                with self.assertRaises(ValueError):recovery.metadata_proof(job,state)

    def test_only_source_prefix_is_removed_numbers_and_other_fields_stay_exact(self):
        value={key:'Original '+key for key in('title','highlights','bullets','terms')}
        value.update(description='Measurements\nSupplier size labels: M, L\nBust: M84cm, L86cm',
                     translations={'description':'实测尺寸\n供应商尺码标签：M、L\n胸围：M84厘米、L86厘米'})
        before=copy.deepcopy(value);result=recovery.normalized_polish(value)
        self.assertEqual(value,before)
        self.assertEqual(re.findall(r'\d+',result['description']),re.findall(r'\d+',before['description']))
        self.assertEqual(result['description'],before['description'].replace('Supplier size labels:','Size labels:'))
        for key in('title','highlights','bullets','terms'):self.assertEqual(result[key],before[key])
        value['description']+='\nUnverified fibre'
        with self.assertRaises(ValueError):recovery.normalized_polish(value)

    def test_returned_receipts_are_exactly_two_complete_task_bound_stages(self):
        job={'id':'old','owner':1,'productId':'P','inputDigest':'input','market':'US'}
        identity={key:job[key]for key in('owner','productId','inputDigest')};identity['jobId']='old'
        with tempfile.TemporaryDirectory()as folder:
            root=Path(folder);responses=root/'listing-responses';responses.mkdir()
            records=[]
            for index,purpose in enumerate([None,'listing_unslop']):
                value={'market':'US','listingTask':identity,'provider':'Codex Tools','createdAt':str(index),
                       'response':{'model':'fixture','choices':[{'finish_reason':'stop','message':{'content':'{}'}}]}}
                if purpose:value['purpose']=purpose
                path=responses/(str(index)*32+'.json');path.write_text(json.dumps(value),'utf-8');records.append((path,value))
            with patch.object(recovery.jobs,'DB',root/'studio.sqlite3'),patch.object(recovery.provider,'text_settings',
                    return_value={'provider':'Codex Tools','model':'fixture'}),patch.object(recovery.provider,'text_provider_name',return_value='Codex Tools'):
                found=recovery.returned(job);self.assertEqual([r['_receiptFileId']for r,_ in found],['0'*32,'1'*32])
                path,value=records[1];value['response']['choices'][0]['finish_reason']='length';path.write_text(json.dumps(value),'utf-8')
                with self.assertRaises(ValueError):recovery.returned(job)
                value['response']['choices'][0]['finish_reason']='stop';path.write_text(json.dumps(value),'utf-8')
                (responses/('2'*32+'.json')).write_text(json.dumps(value),'utf-8')
                with self.assertRaises(ValueError):recovery.returned(job)


if __name__=='__main__':unittest.main()
