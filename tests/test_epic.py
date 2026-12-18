import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import collect


class EpicTests(unittest.TestCase):
    def setUp(self):
        self.window = dict(startDate='2026-12-17T16:00:00Z', endDate='2026-12-18T16:00:00Z',
                           discountSetting=dict(discountType='PERCENTAGE', discountPercentage=0))
        self.price = dict(currencyCode='CNY', originalPrice=0, discountPrice=0)
        self.item = dict(title='My Time at Sandrock', productSlug='my-time-at-sandrock',
                         categories=[dict(path='freegames/vaulted')], price=dict(totalPrice=self.price),
                         promotions=dict(promotionalOffers=[dict(promotionalOffers=[self.window])]))

    def rows(self, day=18):
        data = dict(data=dict(Catalog=dict(searchStore=dict(elements=[self.item]))))
        with patch.object(collect, 'datetime', wraps=datetime) as clock:
            clock.now.return_value = datetime(2026, 12, day, tzinfo=collect.TZ)
            return list(collect.epic(json.dumps(data)))

    def test_vaulted(self):
        row, = self.rows()
        self.assertEqual(row['end_cn'], '2026-12-19T00:00+08:00')
        self.assertTrue(row['url'].endswith('/p/my-time-at-sandrock'))
        self.assertEqual((row['price'], row['original'], row['off_pct']), (0, None, None))
        self.assertTrue(collect.matches(row, dict(mode='free')))
        self.assertFalse(collect.matches(row, dict(mode='deals')))

    def test_window(self):
        self.assertFalse(self.rows(17))
        self.assertFalse(self.rows(19))
        self.window['discountSetting']['discountPercentage'] = 50
        self.assertFalse(self.rows())

    def test_exclusions(self):
        for key, value in [('title', 'Mystery Game 3'), ('categories', []), ('promotions', None)]:
            with self.subTest(key=key), patch.dict(self.item, {key: value}):
                self.assertFalse(self.rows())
        for key, value in [('currencyCode', 'USD'), ('discountPrice', 1)]:
            with self.subTest(key=key), patch.dict(self.price, {key: value}):
                self.assertFalse(self.rows())

    def test_regular_giveaway(self):
        self.price['originalPrice'] = 9800
        row, = self.rows()
        self.assertEqual((row['original'], row['off_pct']), (98, 100))

    def test_preview_attribution(self):
        url = 'https://cdn1.epicgames.com/offer/gift'
        self.item['keyImages'] = [dict(type='VaultClosed', url=url)]
        mystery = dict(self.item, title='Mystery Game 3', keyImages=[
            *self.item['keyImages'], dict(type='OfferImageWide', url=url+'2'),
            dict(type='OfferImageTall', url='https://cdn1.epicgames.com.invalid/file')])
        data = dict(data=dict(Catalog=dict(searchStore=dict(elements=[self.item, mystery]))))
        result = collect.epic_preview(json.dumps(data), datetime(2026, 12, 17, tzinfo=collect.TZ))
        self.assertEqual(result['source_url'], collect.URL['epic'])
        named, hidden = result['upcoming']
        self.assertEqual(named['images'], [])
        self.assertEqual([(x['url'], x['shared']) for x in hidden['images']],
                         [(url, True), (url+'2', False)])
