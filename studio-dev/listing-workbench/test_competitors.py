import unittest
from unittest.mock import patch
import competitors
from pathlib import Path
import importer


class CompetitorTests(unittest.TestCase):
    def test_public_sources_use_requested_market_domain(self):
        for market, domain in importer.MARKET_DOMAINS.items():
            with self.subTest(market=market), patch('competitors.importer.fetch', return_value='captcha') as fetch, patch('competitors.provider.research_json') as model:
                result = competitors.analyse({'market': market, 'asins': 'B0FVS1X3SP'})
                expected = f'https://www.amazon.{domain}/dp/B0FVS1X3SP'
                fetch.assert_called_once_with(expected)
                self.assertEqual(result['sources'][0]['url'], expected)
                model.assert_not_called()

    def test_listing_research_view_reads_the_selected_market_without_fetching(self):
        js = (Path(__file__).parent / 'competitors.js').read_text(encoding='utf-8')
        self.assertIn('p.competitorResearch?.[site.value]', js)
        self.assertIn('drawResearch(report,p,site.value)', js)
        self.assertNotIn('/api/competitors/analyse', js)

    def test_sections_nested_html(self):
        page = '<span id="productTitle">Fleece Jacket</span><div id="feature-bullets"><ul><li><span>Soft fleece</span></li><li>Hooded design</li></ul></div><div id="productDescription"><p>Everyday jacket</p></div>'
        result = importer.parse_amazon(page)
        self.assertIn('Soft fleece', result['bullets'])
        self.assertEqual(result['description'], 'Everyday jacket')

    def test_keywords_require_source_evidence(self):
        with patch('competitors.importer.fetch', return_value='<span id="productTitle">Mens Fleece Jacket</span>'), patch('competitors.provider.research_json', return_value={'keywords': [{'phrase': 'fleece jacket'}, {'phrase': 'waterproof coat'}], 'structure': 'title only'}):
            result = competitors.analyse({'market': 'UK', 'asins': 'B0FVS1X3SP', 'facts': {}})
        self.assertEqual([k['phrase'] for k in result['keywords']], ['fleece jacket'])
        self.assertEqual(result['keywords'][0]['sourceAsins'], ['B0FVS1X3SP'])

    def test_blocked_pages_do_not_call_model(self):
        with patch('competitors.importer.fetch', return_value='captcha'), patch('competitors.provider.research_json') as model:
            result = competitors.analyse({'market': 'UK', 'asins': 'B0FVS1X3SP'})
            self.assertEqual(result['keywords'], [])
            model.assert_not_called()

    def test_invalid_asin_rejected(self):
        with self.assertRaises(ValueError):
            competitors.analyse({'market': 'UK', 'asins': 'https://example.com'})

    def test_translation_preserves_keys(self):
        import provider
        with patch('provider.research_json',return_value={'keywords':[], 'translations':{'title':'外套'}}):
            self.assertEqual(provider.translate_text({'texts':{'title':'Jacket'}})['translations']['title'],'外套')
        with patch('provider.research_json',return_value={'keywords':[], 'translations':{}}):
            with self.assertRaises(ValueError):
                provider.translate_text({'texts':{'title':'Jacket'}})
