"""Unverified source shadow ridges, activated only by native joint SAM.

No quality coordinate becomes a constraint. Source model positives, the original
clothing parser, native SAM, source chroma and protected/negative boundaries must
agree; uncertain source regions never become foreground by colour alone.
"""
import hashlib
import cv2
import numpy as np
from PIL import Image,ImageDraw

VERSION='source-native-shadow-proposals-v1'


def inspection(source,evidence,maximum=4):
    """Enlarge parser disagreements for the existing planner, never select them."""
    rgba=np.asarray(source.convert('RGBA'));h,w=rgba.shape[:2]
    candidate=evidence['primary']&~evidence['protected']&np.isin(evidence['human'],[0,11])&(rgba[:,:,3]>230)
    count,labels,stats,_=cv2.connectedComponentsWithStats(candidate.astype('uint8'))
    regions=[]
    for label in range(1,count):
        x,y,width,height,area=map(int,stats[label])
        if not 16<=area<=min(candidate.size*.02,max(16,evidence['primary'].sum()*.08)):continue
        local=labels[y:y+height,x:x+width]==label
        padded=np.pad(local.astype('uint8'),1)
        depth=cv2.distanceTransform(padded,cv2.DIST_L2,3)[1:-1,1:-1]
        yy,xx=np.where(depth==depth.max());at=len(xx)//2;px=x+int(xx[at]);py=y+int(yy[at])
        side=min(w,h,128);left=max(0,min(w-side,px-side//2));top=max(0,min(h-side,py-side//2))
        regions.append({'componentPixels':area,'hypothesisLabel':label,'bboxPixels':[left,top,left+side,top+side],
            'bboxEncoding':'xyxy_half_open_original_source_pixels','unverifiedHypothesis':True})
    regions=sorted(regions,key=lambda x:-x['componentPixels'])[:maximum]
    context={'version':VERSION,'sourceSize':[w,h],'sourcePixelSha256':hashlib.sha256(rgba.tobytes()).hexdigest(),
        'regions':regions,'maximumRegions':maximum,'certifiesSelection':False,'modifiesMask':False,
        'purpose':'Inspect actual source clothing-parser/face-or-background-parser disagreements; reject any skin, hair or background hypothesis. No crop grants ownership.'}
    if not regions:return context,None
    montage=Image.new('RGB',(512,len(regions)*280),'white');draw=ImageDraw.Draw(montage)
    for n,row in enumerate(regions):
        x0,y0,x1,y1=row['bboxPixels'];rgb=rgba[y0:y1,x0:x1,:3].copy();overlay=rgb.copy()
        selected=labels[y0:y1,x0:x1]==row['hypothesisLabel']
        overlay[selected]=np.rint(rgb[selected]*.4+np.array([20,150,240])*.6).astype('uint8')
        for col,pixels in enumerate((rgb,overlay)):
            montage.paste(Image.fromarray(pixels).resize((256,256),Image.Resampling.NEAREST),(col*256,n*280+24))
            draw.text((col*256+4,n*280+4),f"SHADOW {n+1} "+('SOURCE'if col==0 else'HYPOTHESIS'),fill='black')
        row['cropPixelSha256']=hashlib.sha256(rgb.tobytes()).hexdigest()
    return context,montage


def propose(source,evidence,points,protection,maximum=2048):
    blocked=np.asarray(protection.convert('L'))>0
    before=hashlib.sha256(blocked.tobytes()).hexdigest()
    lab=evidence['sourceLab'];h,w=blocked.shape
    opaque=np.asarray(source.convert('RGBA'))[:,:,3]>230
    eligible=evidence['primary']&~blocked&opaque&np.isin(evidence['human'],[0,4,5,6,7,11])
    # Native SAM must later corroborate these candidates; human hair, arms,
    # legs, accessories and every existing hard protection are excluded here.
    radius=min(128,max(16,round(min(w,h)*.08)))
    proposals=np.zeros((h,w),bool)
    for x,y in points['foreground']:
        if not eligible[y,x]:continue
        x0=max(0,x-radius);x1=min(w,x+radius+1);y0=max(0,y-radius);y1=min(h,y+radius+1)
        centre=np.median(lab[max(0,y-1):y+2,max(0,x-1):x+2],axis=(0,1))
        # Existing related-shade chroma tolerance, with illumination kept
        # separate. Only the darker source fold is proposed for this pathway.
        patch=lab[y0:y1,x0:x1]
        related=eligible[y0:y1,x0:x1]&(np.linalg.norm(patch[:,:,1:]-centre[1:],axis=2)<8)
        _,labels=cv2.connectedComponents(related.astype('uint8'))
        label=int(labels[y-y0,x-x0])
        if not label:continue
        component=labels==label
        # This is only probable cloth, not a certain foreground constraint.
        # Native source geometry must agree before the ordinary source-RGB
        # matting solver sees it; mixed edges remain its unknown pixels.
        ridge=component&(patch[:,:,0]<centre[0])
        # The existing source-body colour gate already handles ordinary cloth;
        # this proposal addresses darker parser/GrabCut disagreements only.
        ridge&=~np.isin(evidence['human'][y0:y1,x0:x1],[4,5,6,7])
        proposals[y0:y1,x0:x1]|=ridge
    for x,y in points['background']:cv2.circle(proposals.view('uint8'),(x,y),7,0,-1)
    yy,xx=np.where(proposals)
    candidates=[[int(x),int(y)]for x,y in zip(xx,yy)][:maximum]
    return candidates,{'version':VERSION,'unverifiedHypothesis':True,'certifiesSelection':False,
        'candidateCount':len(candidates),'maximumRidgePixels':maximum,'localRadiusPixels':radius,
        'sourceChromaDistanceLimit':8,'nativeJointSamRequired':True,
        'hardProtectionSha256Before':before,'hardProtectionSha256After':hashlib.sha256(blocked.tobytes()).hexdigest()}


def corroborate(proposal,candidates,protection,maximum):
    mask=np.asarray(proposal.convert('L'))>127;blocked=np.asarray(protection.convert('L'))>0
    rows=[[x,y]for x,y in candidates if mask[y,x] and not blocked[y,x]][:maximum]
    return rows,{'version':VERSION,'nativeProposalRequired':True,'nativeProposalPixelSha256':hashlib.sha256(mask.tobytes()).hexdigest(),
        'candidateCount':len(candidates),'nativeCorroboratedProposalPixels':len(rows),'hardProtectedPixelsAdded':sum(bool(blocked[y,x])for x,y in rows),
        'maximumRidgePixels':maximum,'certifiesSelection':False}
