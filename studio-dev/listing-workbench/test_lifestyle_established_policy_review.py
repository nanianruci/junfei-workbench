import unittest

from lifestyle_established_policy_review import DRAWING_AIM, normalized_brief


class EstablishedPolicyReviewTests(unittest.TestCase):
    def test_only_exact_agent_added_drawing_aim_can_be_clarified(self):
        brief='Keep actual source colour and person. '+DRAWING_AIM+' Keep original C46 layout.'
        fixed=normalized_brief(brief,['The tank occupies15%, below the requested35%.'])
        self.assertIn('Keep actual source colour and person.',fixed)
        self.assertIn('Keep original C46 layout.',fixed)
        self.assertNotIn(DRAWING_AIM,fixed)
        self.assertIn('unchanged byte-bound detector',fixed)
        for issues in [[],['Wrong neckline'],['Below35%.','Changed colour']]:
            with self.assertRaises(ValueError):normalized_brief(brief,issues)
        with self.assertRaises(ValueError):normalized_brief('Some other request',['Below35%.'])


if __name__=='__main__':unittest.main()
