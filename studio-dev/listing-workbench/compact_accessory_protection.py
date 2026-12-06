"""Source-bound protection of compact rigid accessories inside model ribbons.

Long occluders keep the existing path processor. This processor releases only
independently source-certified fabric; it never deletes existing hard protection.
"""
import hashlib
import cv2
import numpy as np

VERSION = 'compact-source-accessory-v1'


def refine(ribbon, evidence, object_points, centres):
    tube = ribbon > 0
    audit = {'method': 'compact_accessory_not_applicable', 'version': VERSION}
    yy, xx = np.where(tube)
    if not len(xx) or not object_points:
        return None, audit
    width, height = int(xx.max()-xx.min()+1), int(yy.max()-yy.min()+1)
    # This alternative represents a closed compact object, never a long strap,
    # hair, skin or a large polygon. Its source component must close in the ROI.
    if max(width, height)/max(1, min(width, height)) > 3 or tube.sum() > tube.size*.005:
        audit['reason'] = 'not_a_compact_local_ribbon'
        return None, audit
    if any(not tube[y,x] or not evidence['primary'][y,x] or
           evidence['distance'][y,x] <= 18 for x,y in object_points):
        audit['reason'] = 'seed_not_independently_distinct_from_source_fabric'
        return None, audit
    pad = max(3, round(max(width,height)*.35))
    x0=max(0,int(xx.min())-pad); x1=min(tube.shape[1],int(xx.max())+pad+1)
    y0=max(0,int(yy.min())-pad); y1=min(tube.shape[0],int(yy.max())+pad+1)
    lab=evidence['sourceLab'][y0:y1,x0:x1]
    # L records illumination; a/b tracks the independently observed object's
    # chroma across that illumination. The existing 12-unit separation remains.
    delta=np.min(np.stack([np.linalg.norm(lab[:,:,1:]-c[1:],axis=2)
                           for c in centres]),axis=0)
    candidates=delta<12
    _,labels=cv2.connectedComponents(candidates.astype('uint8'))
    keep={int(labels[y-y0,x-x0]) for x,y in object_points}-{0}
    obj=np.isin(labels,list(keep))
    if not keep or obj.sum()<9 or obj[0,:].any() or obj[-1,:].any() or obj[:,0].any() or obj[:,-1].any():
        audit['reason']='source_object_not_closed_inside_local_window'
        return None,audit
    oy,ox=np.where(obj); ow=int(ox.max()-ox.min()+1); oh=int(oy.max()-oy.min()+1)
    if max(ow,oh)/max(1,min(ow,oh))>3 or obj.sum()/(ow*oh)<.3:
        audit['reason']='source_component_not_compact'
        return None,audit
    primary=evidence['primary'][y0:y1,x0:x1]
    protected=evidence['protected'][y0:y1,x0:x1]
    distance=evidence['distance'][y0:y1,x0:x1]
    fabric=primary&(distance<10)&~protected&(delta>12)
    # Evaluate surrounding fabric beyond the mixed antialiased boundary;
    # internal highlights and holes are not the object's surrounding material.
    flooded=np.pad(obj.astype('uint8'),1,constant_values=0)
    cv2.floodFill(flooded,None,(0,0),2)
    silhouette=flooded[1:-1,1:-1]!=2
    ring=(cv2.dilate(silhouette.astype('uint8'),np.ones((13,13),'uint8'))>0)&~(
        cv2.dilate(silhouette.astype('uint8'),np.ones((7,7),'uint8'))>0)
    support=float((ring&fabric).sum()/max(1,ring.sum()))
    if support<.60:
        audit.update(reason='closed_object_not_surrounded_by_certified_source_fabric',fabricRingFraction=support)
        return None,audit
    # Do not classify every non-object pixel as fabric. Uncertain pixels and
    # the antialiased object boundary remain protected, as do all hard masks.
    edge=cv2.dilate(silhouette.astype('uint8'),np.ones((3,3),'uint8'))>0
    released=tube[y0:y1,x0:x1]&fabric&~edge
    if not released.any():
        audit['reason']='no_certified_source_fabric_overcoverage'
        return None,audit
    result=tube.copy(); result[y0:y1,x0:x1]&=~released
    if any(not result[y,x] for x,y in object_points):
        raise AssertionError('source accessory seed lost')
    audit.update(method='source_pixel_compact_accessory',originalRibbonPixels=int(tube.sum()),
        retainedPixels=int(result.sum()),releasedSourceClothPixels=int(released.sum()),
        sourceObjectPixels=int(obj.sum()),fabricRingFraction=support,
        sourceOccluderSeedsPixels=object_points,sourceOccluderCentresLab=[c.tolist()for c in centres],
        hardProtectionPixelsReleased=int((tube&evidence['protected']&~result).sum()),
        sourcePixelMaskSha256=hashlib.sha256(result.astype('uint8').tobytes()).hexdigest())
    return result,audit
