import io,copy,unittest
from PIL import Image,ImageDraw
import size_chart_layouts as layout
import shared_size_chart as shared

class SizeLayoutTests(unittest.TestCase):
 def test_data_only_layout_retains_every_source_value_without_product_preview(self):
  chart=self.chart();original=copy.deepcopy(chart);raw,receipt=layout.measurement_table(chart)
  self.assertEqual(chart,original);self.assertEqual(receipt['chartRows'],chart['rows']);self.assertEqual(receipt['chartColumns'],chart['columns'])
  self.assertEqual(receipt['units'],'cm');self.assertFalse(receipt['productPreviewIncluded']);self.assertFalse(receipt['garmentPixelsRepainted'])
  self.assertEqual(Image.open(io.BytesIO(raw)).size,(2000,2000))
 def test_data_only_layout_rejects_incomplete_rows_instead_of_filling(self):
  with self.assertRaises(ValueError):layout.measurement_table({**self.chart(),'rows':[['S','80']]})
 def test_full_width_layout_keeps_all_seven_two_piece_columns(self):
  chart={'columns':['Size','Top Length','Bust','Shoulder','Waist','Hip','Pants Length'],
         'rows':[['L','60','112','57','74','114','104']], 'units':'cm',
         'measurementNotes':['Manual measurement tolerance: 1–3 cm.']}
  raw,receipt=layout.measurement_table(chart)
  self.assertEqual(Image.open(io.BytesIO(raw)).size,(2000,2000))
  self.assertEqual(receipt['chartColumns'],chart['columns'])
  self.assertEqual(receipt['chartRows'],chart['rows'])
  self.assertEqual(receipt['measurementNotes'],chart['measurementNotes'])
 def test_two_source_qualifications_fit_without_changing_measurements(self):
  chart=self.chart()
  evidence={'tolerance':'Supplier chart approximately 3 cm','sleeveMeasurementOriginUnspecified':True}
  from size_measurement_notes import notes
  qualifications=notes({'sourceEvidence':evidence})
  self.assertEqual(qualifications,['Approximate measurement tolerance: 3 cm.',
                                   'Supplier did not specify sleeve measurement points.'])
  _,receipt=layout.measurement_table({**chart,'measurementNotes':qualifications})
  self.assertEqual(receipt['measurementNotes'],qualifications)
  self.assertEqual(receipt['chartRows'],chart['rows'])
 def chart(self):return {'columns':['Size','Chest','Length','Sleeve length'],'units':'cm','rows':[['M','82','59','71'],['L','86','60','71.5'],['XL','90','61','72'],['2XL','94','62','72.5']]}
 def test_exact_four_source_rows_and_units_remain_in_the_rendered_layout(self):
  image=Image.new('RGB',(600,800),'white');ImageDraw.Draw(image).rectangle((150,100,450,800),fill='pink')
  chart=self.chart();raw,receipt=layout.editorial(image,chart)
  self.assertEqual(Image.open(io.BytesIO(raw)).size,(2000,2000))
  self.assertEqual(receipt['chartRows'],chart['rows']);self.assertEqual(receipt['chartColumns'],chart['columns']);self.assertEqual(receipt['units'],'cm')
  self.assertLessEqual(receipt['photoCropPixels'][0],150);self.assertGreaterEqual(receipt['photoCropPixels'][2],450)
  self.assertFalse(receipt['garmentPixelsRepainted'])
 def test_size_data_are_not_truncated_or_filled_when_invalid(self):
  for chart in [{**self.chart(),'rows':[['M','82']]},{**self.chart(),'columns':['onlyone']}]:
   with self.assertRaises(ValueError):layout.editorial(Image.new('RGB',(200,200),'pink'),chart)
 def test_new_and_legacy_chart_styles_are_explicit_and_reusable(self):
  chart={'source':'https://supplier.test','units':'cm','measurementMethod':'Original garment chart','columns':self.chart()['columns'],'rows':[{'size':r[0],**dict(zip(self.chart()['columns'][1:],r[1:]))} for r in self.chart()['rows']]}
  def cache(im):return {'url':'asset-'+str(im.size)}
  classic=shared.render_candidate(chart,Image.new('RGB',(400,600),'pink'),0,cache)
  self.assertEqual(classic['sizeLayout']['style'],'classic-v1')
  modern=shared.render_candidate({**chart,'style':'editorial-split-v1'},Image.new('RGB',(400,600),'pink'),0,cache)
  self.assertTrue(modern['sharedAcrossAllVariants']);self.assertEqual(modern['sizeLayout']['style'],'editorial-split-v1')
 def test_fixed_chart_plan_has_the_same_layout_authority_as_the_renderer(self):
  chart={'style':'editorial-split-v1','source':'https://supplier.test','units':'cm'}
  plan=shared.size_plan({'sizeChart':chart,'primaryReferenceIndex':0,'count':1})
  self.assertIn('deterministic',plan['planSource']);self.assertIn('not an AI storyboard',plan['planSource'])
  self.assertIn('Right 50 percent is a warm ivory panel',plan['shots'][0]['scene'])
  self.assertEqual(plan['shots'][0]['copy'],['SIZE & FIT','Garment measurements / cm'])
 def test_new_design_declares_its_version_and_preserves_a_distinct_right_panel(self):
  raw,receipt=layout.editorial(Image.new('RGB',(300,500),'pink'),self.chart())
  image=Image.open(io.BytesIO(raw));self.assertEqual(receipt['rendererVersion'],3)
  self.assertEqual(image.getpixel((1990,10)),(247,241,232));self.assertEqual(image.getpixel((10,10)),(255,255,255))

if __name__=='__main__':unittest.main()
