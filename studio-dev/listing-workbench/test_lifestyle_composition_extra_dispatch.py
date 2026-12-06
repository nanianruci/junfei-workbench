import unittest
from unittest.mock import patch
import image_engine
import lifestyle_composition_extra as extra

class DispatchTests(unittest.TestCase):
    def test_authorized_new_stage_does_not_replay_consumed_source_stage(self):
        task={'id':'test','request':{},'status':'queued','lifestyleCompositionExtra':{'executionStarted':False},
              'sourceSuiteFidelityResume':{'started':True}}
        def finish(value,engine):value['status']='completed'
        with patch.object(image_engine,'get',return_value=task),patch.object(image_engine,'assert_assets'),patch.object(image_engine,'save'),patch('lifestyle_composition_extra.execute',side_effect=finish)as resumed:
            image_engine.process('test')
        resumed.assert_called_once();self.assertEqual(task['status'],'completed')

    def test_coat_profile_keeps_identity_and_full_edges(self):
        directive,framing=extra.composition_profile({'index':3,'shot':{'officialTemplate':{'id':'2095034508465090561'}}})
        self.assertIn('same selected man',directive.lower());self.assertIn('both sleeve ends and full hem',directive)
        with self.assertRaises(ValueError):extra.composition_profile({'index':3,'shot':{'officialTemplate':{'id':'other'}}})

    def test_size_repair_does_not_replay_consumed_source_stage(self):
        task={'id':'test','request':{},'status':'queued','sizeNoteRecovery':{'executionStarted':False},'sourceSuiteFidelityResume':{'started':True}}
        def finish(value,engine):value['status']='completed'
        with patch.object(image_engine,'get',return_value=task),patch.object(image_engine,'assert_assets'),patch.object(image_engine,'save'),patch('size_note_recovery.execute',side_effect=finish)as resumed:
            image_engine.process('test')
        resumed.assert_called_once();self.assertEqual(task['status'],'completed')

    def test_sourced_suffix_variation_and_conflict(self):
        from size_measurement_notes import notes
        chart={'sourceEvidence':{'notes':'Supplier allows 1–3 cm manual variation.'}}
        self.assertEqual(notes(chart),['Manual measurement tolerance: 1–3 cm.'])
        chart['measurementMethod']='Manual measurement tolerance 2–4 cm'
        with self.assertRaises(ValueError):notes(chart)

if __name__=='__main__':unittest.main()
