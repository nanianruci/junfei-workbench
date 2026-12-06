"""Render measurement qualifications recorded with the source table."""
import re
def notes(chart):
 evidence=chart.get('sourceEvidence') or {}
 fields=[chart.get('measurementMethod',''),evidence.get('notes',''),evidence.get('note','')]
 values=set()
 manual=False
 for text in fields:
  if not isinstance(text,str):raise ValueError('尺码测量说明须为原文')
  for hit in re.finditer(r'(手工|人工)测量[^；。\n]{0,16}?(\d+(?:\.\d+)?)\s*[-–—]\s*(\d+(?:\.\d+)?)\s*(?:cm|厘米)\s*(?:的)?误差',text,re.I):
   _,lo,hi=hit.groups()
   if not 0<float(lo)<=float(hi)<=10:raise ValueError('原手工测量误差范围无效')
   manual=True;values.add((lo,hi))
  # Equivalent supplied wording: "allows 1–3 cm manual variation".
  for hit in re.finditer(r'\b(\d+(?:\.\d+)?)\s*[-–—]\s*(\d+(?:\.\d+)?)\s*cm\s+manual\s+(?:measurement\s+)?variation\b',text,re.I):
   lo,hi=hit.groups()
   if not 0<float(lo)<=float(hi)<=10:raise ValueError('原手工测量误差范围无效')
   manual=True;values.add((lo,hi))
  for hit in re.finditer(r'\b(?:(manual)\s*(?:measurement\s*)?(?:tolerance\s*)?|supplier\s+measurement\s+tolerance\s*)(\d+(?:\.\d+)?)\s*[-–—]\s*(\d+(?:\.\d+)?)\s*cm\b',text,re.I):
   label,lo,hi=hit.groups()
   if not 0<float(lo)<=float(hi)<=10:raise ValueError('原手工测量误差范围无效')
   manual=manual or bool(label)
   values.add((lo,hi))
 raw_tolerance=evidence.get('tolerance','')
 direct=re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*[-–—]\s*(\d+(?:\.\d+)?)\s*(?:cm|厘米)\s*',raw_tolerance,re.I)if isinstance(raw_tolerance,str)else None
 if direct:
  lo,hi=direct.groups()
  if not 0<float(lo)<=float(hi)<=10:raise ValueError('原手工测量误差范围无效')
  values.add((lo,hi))
 if len(values)>1:raise ValueError('尺码原始测量误差说明冲突，不能猜测')
 prefix='Manual measurement tolerance: 'if manual else'Measurement tolerance: '
 lines=[prefix+lo+'–'+hi+' cm.'for lo,hi in sorted(values)]
 tolerance=evidence.get('tolerance','')
 match=re.search(r'approximat(?:e(?:ly)?)\s*(\d+(?:\.\d+)?)\s*cm',tolerance,re.I) if isinstance(tolerance,str) else None
 if match:
  amount=match.group(1)
  if values or not 0<float(amount)<=10:raise ValueError('尺码原始测量误差无效或冲突')
  lines.append('Approximate measurement tolerance: '+amount+' cm.')
 if evidence.get('sleeveMeasurementOriginUnspecified') is True:
  lines.append('Supplier did not specify sleeve measurement points.')
 if any('shoulder' in str(column).lower() for column in chart.get('columns',[])) and re.search(
     r'shoulder.+measurement span is unspecified',str(evidence.get('notes','')),re.I):
  lines.append('Shoulder: supplier label; measurement span unspecified.')
 return lines
