"""Production image instructions, never a quality approval or model submission."""
import copy

SHARED_SECONDARY='colour-main-shared-secondary-v1'

def contract(images):
    policy=images.get('variant_image_policy')
    if policy is None:return {'variantImagePolicy':'legacy-per-colour-gallery','slotsPerColour':7}
    if policy!=SHARED_SECONDARY:raise ValueError('Unknown image variant policy')
    if images.get('automatic_recolour')is not False:raise ValueError('Shared secondary policy requires automatic_recolour=false')
    if images.get('gallery_count')!=7:raise ValueError('Shared secondary policy requires seven image slots')
    return {'variantImagePolicy':SHARED_SECONDARY,'slotsPerColour':7,'mainSlots':[0],
        'sharedSecondarySlots':list(range(1,7)),'automaticRecolour':False,
        'mainImageRequirement':'checked_actual_colour_reference',
        'secondaryRequirement':'one_complete_checked_template_master',
        'qualityPolicy':'unchanged','publicationAuthorized':False}

def gallery_selection(master_task_id,master_color_key,main_handles,images,delivery_profile=None):
    specification=contract(images)
    if specification['variantImagePolicy']!=SHARED_SECONDARY:raise ValueError('This planner only builds shared secondary selections')
    if not master_task_id or not master_color_key or master_color_key in main_handles:raise ValueError('Invalid master or duplicated master colour')
    variants=[]
    for key,handle in main_handles.items():
        if not key or not isinstance(handle,dict)or set(handle)!={'taskId','resultIndex'}or not handle['taskId']or type(handle['resultIndex'])is not int or handle['resultIndex']<0:
            raise ValueError('Every non-master colour needs one actual checked main-image task handle')
        variants.append({'colorKey':key,'slots':[copy.deepcopy(handle)]})
    selection={'masterTaskId':master_task_id,'masterColorKey':master_color_key,'variantImagePolicy':SHARED_SECONDARY,'variants':variants}
    if delivery_profile is not None:selection['deliveryProfile']=delivery_profile
    # The native gallery freeze still checks ALL real colours, source hashes, QA and child SKUs.
    return selection
