import unittest

import product_library


class DiscoveryReviewTests(unittest.TestCase):
    def setUp(self):
        self.asins = ['B000000001', 'B000000002', 'B000000003']
        self.original = {
            'market': 'US', 'input': '\n'.join(self.asins), 'samples': [],
            'sources': [{'asin': asin, 'status': 'empty', 'count': 0, 'pages': 2} for asin in self.asins],
        }
        self.search = {'keyword': 'hooded knit cardigan', 'url': 'https://www.amazon.com/s?k=hooded+knit+cardigan'}
        self.image = 'https://m.media-amazon.com/images/I/reference.jpg'
        self.target, self.parent = 'B000000010', 'B000000020'
        self.product = {
            'selectionResearch': {
                'sourceMonth': 'cyclic-discovery', 'reference': {'market': 'US', 'asin': self.target},
                'rankedCompetitors': [{'asin': asin, 'parent_asin': f'B00000003{i}', 'search': self.search}
                                      for i, asin in enumerate(self.asins)],
            },
            'editorAsinReference': {'market': 'US', 'asin': self.target, 'parentAsin': self.parent,
                                    'title': 'Hooded knit cardigan', 'referenceImages': [self.image]},
            'competitorResearch': {'US': {'source': 'sellersprite', 'input': self.original['input'],
                                         'keywords': [{'phrase': 'knit cardigan'}]}},
        }

    def test_saved_supplement_still_validates_original_sources_and_sample_asin(self):
        extra = 'B000000011'
        report = {**self.original, 'samples': [{'id': 'R1', 'asin': extra, 'text': 'The buttons feel secure.'}],
                  'analysis': {'themes': [{'evidenceIds': ['R1']}]},
                  'supplement': {'asin': extra, 'parentAsin': 'B000000021', 'rank': 12345,
                                 'market': 'US', 'structureEvidence': 'Same buttons and hood'}}
        self.product['reviewResearch'] = {'US': report}
        snapshot = product_library.discovery_snapshot(self.product)
        self.assertEqual(snapshot['reviewResearch']['US'], report)
        report['samples'][0]['asin'] = self.asins[0]
        with self.assertRaisesRegex(ValueError, '评论正文不匹配'):
            product_library.discovery_snapshot(self.product)
