import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
import app_paths,commercial_image_review as commercial,commercial_foreground_photo as f


class ForegroundCommercialTests(unittest.TestCase):
    def failed(self):
        return {'id':'original','productId':'p','status':'failed','error':'自动选区在2次有界分析后仍未通过，未交付未核实蒙版',
            'request':{'mode':'suite','count':1,'mainProductionPolicy':'original-source-main-v1',
                'sourceMainBackgroundPolicy':'source-foreground-to-white-v1'},'results':[],
            'plan':{'shots':[{'index':0,'sourceIndex':0,'apparelKind':'white'}]},'sourceDetailContract':{'verified':True},
            'sourceMainInstanceSelection':{'state':'rejected','verified':False,'accepted':False,'imageGenerationSubmitted':False,
                'attempts':[{'state':'rejected','quality':{'accepted':True},'independentReview':{'accepted':False,
                    'misses':[],'leaks':[{'kind':'other_garment','evidence':'gray shoe at trouser hem'}]}}for _ in range(2)]}}

    def test_only_known_completed_measurement_failure_is_eligible(self):
        task=self.failed();self.assertTrue(f.eligible(task));self.assertTrue(commercial.eligible(task))
        for field,value in [('pending',{'requestId':'unknown'}),('results',[{'image':'old'}]),('attempts',[{}])]:
            other=copy.deepcopy(task);other[field]=value;self.assertFalse(commercial.eligible(other))
        for key,value in [('count',7),('sourceMainBackgroundPolicy',None)]:
            other=copy.deepcopy(task);other['request'][key]=value;self.assertFalse(f.eligible(other))
        other=copy.deepcopy(task);other['sourceMainInstanceSelection']['attempts'][0]['quality']['accepted']=False
        self.assertFalse(f.eligible(other));self.assertFalse(commercial.eligible(other))

    def test_whole_photo_uses_original_rgb_and_truthful_background_receipt(self):
        source=Image.new('RGB',(400,600),(20,40,60));rgb=np.asarray(source,dtype=float)/255
        alpha=np.ones((600,400));alpha[:,:100]=0
        with patch.object(f.matting,'matte',return_value=(rgb,alpha,{'actual':'receipt'})):
            image,geometry,receipt=f.render(source)
        self.assertEqual(image.size,(1600,1600));self.assertTrue(geometry['sourcePhotoRetouched'])
        self.assertFalse(geometry['sourcePhotoCropped']);self.assertFalse(geometry['garmentMeasurementMaskUsed'])
        self.assertEqual(image.getpixel((800,800)),(20,40,60));self.assertEqual(image.getpixel((0,0)),(255,255,255))
        self.assertEqual(receipt,{'actual':'receipt'})

    def test_replay_reads_bound_completed_cache_and_rejects_tampered_alpha(self):
        with tempfile.TemporaryDirectory()as temp,patch.object(app_paths,'DATA',Path(temp)):
            source=Image.new('RGB',(4,6),(20,40,60));policy={'workerSha256':'w','weightSha256':'m'}
            source_hash=hashlib.sha256(np.asarray(source.convert('RGBA')).tobytes()+str(source.size).encode()).hexdigest()
            key=hashlib.sha256(json.dumps({'source':source_hash,'identity':policy},sort_keys=True).encode()).hexdigest()
            folder=Path(temp)/'foreground-matting'/key;output=folder/'r-original';output.mkdir(parents=True)
            alpha=output/'alpha.npy';np.save(alpha,np.ones((6,4)))
            receipt={'sourceSize':[4,6],'sourceRgbSha256':hashlib.sha256(source.tobytes()).hexdigest(),
                'sourceRgbPreserved':True,**policy,'files':{'alpha.npy':{'sha256':f.matting.sha(alpha)}}}
            path=output/'receipt.json';path.write_text(json.dumps(receipt))
            (folder/'completed.json').write_text(json.dumps({'directory':output.name,'receiptSha256':f.matting.sha(path)}))
            proof={**receipt,'adapterVersion':f.matting.VERSION,'sourcePixelSha256':source_hash,
                'sourcePixelsNeverRedrawn':True,'semanticReviewStillRequired':True,'receiptPath':str(path),'humanReviewed':False}
            with patch.object(f.matting,'identity',return_value=policy),patch.object(f.matting,'matte',side_effect=AssertionError('no worker in replay')):
                f.render(source,proof)
                np.save(alpha,np.zeros((6,4)))
                with self.assertRaises(ValueError):f.render(source,proof)

    def test_actual_white_and_text_failures_cannot_be_passed(self):
        row={'review':{'blocking':False,'issues':[],'mainPureWhiteBackground':False,'mainNoTextOrWatermark':True}}
        f.require_review(row);self.assertTrue(row['review']['blocking'])
        with self.assertRaises(ValueError):f.require_review({'review':{'blocking':False}})


if __name__=='__main__':unittest.main()
