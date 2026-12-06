"""Bridge a cropped upper garment's full/upper subtype disagreement, not background."""
import cv2
import numpy as np
VERSION='cropped-upper-full-consensus-v1'

def primary(cloth,human,opaque,kind):
 label={'upper':1,'lower':2,'full':3}[kind]
 current=(cloth==label)&opaque
 threshold=max(50,current.size*.001)
 core=cv2.erode(current.astype('uint8'),np.ones((5,5),'uint8'))>0
 if kind=='upper'and core.sum()<threshold:
  # Both pinned models must see garment at this exact original pixel. A
  # background, lower garment, skin, hair or accessory label cannot seed it.
  bridge=(cloth==3)&(human==4)&opaque
  candidate=current|bridge
  consensus=candidate&np.isin(human,[4,5,6,7])
  candidate_core=cv2.erode(consensus.astype('uint8'),np.ones((5,5),'uint8'))>0
  if candidate_core.sum()>=threshold:return candidate
 return current
