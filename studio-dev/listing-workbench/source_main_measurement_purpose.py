"""Source-main mask ownership is distinct from a complete colour-edit mask."""
import copy
POLICY='conservative-countable-source-garment-only-v1'
PLAN='''
CURRENT TOOL PURPOSE: conservative source-main garment AREA MEASUREMENT ONLY.
No image pixels will be recoloured or removed by this measurement mask.
Prefer unambiguous garment interiors and source-supported large components.
Do not seed an uncertain sliver beside a bag strap, hair, skin or another top
just to cover every garment edge. A genuine garment patch can remain uncounted.
Every counted pixel must be verifiably THIS product; keep all original hard
protections and source evidence. This does not approve framing or the final photo.
'''
REVIEW='''
CURRENT TOOL PURPOSE: independently verify a CONSERVATIVE AREA MEASUREMENT,
not a recolouring mask. Blue pixels will be counted as garment area only.
An omitted real garment edge is not a colour-edit miss in this measurement
mode; record conservative omissions as warnings, with an empty misses array.
accepted=true still requires EVERY counted pixel to be source-supported current
product, no uncertain ownership, skin, hair, bag, strap, other clothing or actual
background/gaps. For any such counted wrong/uncertain pixel return accepted=false,
concrete issues and leaks. All numeric gates and protections remain mandatory.
This response never approves the actual white photo: the separate original main
checks must retain ALL visible garment, source colour and structure and meet the
original 25% garment area, size envelope, safety margin and full final image QA.
'''
def adapt(instruction,context):
 value=copy.deepcopy(context);value['toolPurpose']=POLICY;value['measurementIsNotPixelEditing']=True
 return instruction+'\n'+(REVIEW if 'numericGate'in context else PLAN),value
