import unittest
from copy import deepcopy
from unittest.mock import patch

from iberia import portugal


class PortugalReturnsTest(unittest.TestCase):
    def setUp(self):
        self.data = portugal.load_data()
        self.old, self.new = self.data['elections']

    def test_independently_checked_constituency_figures(self):
        for election, votes, seats in ((self.old, 73122, 3), (self.new, 85834, 4)):
            aveiro = election['constituencies'][0]
            chega = next(c for c in aveiro['lists'] if c['code'] == 'CH')
            self.assertEqual((chega['votes'], chega['seats']), (votes, seats))
        self.assertEqual(self.old['constituencies'][0]['valid'], 412176)
        self.assertEqual(self.new['constituencies'][0]['valid'], 403926)
        self.assertEqual([d['name'] for d in self.new['constituencies'][-2:]], ['Europa', 'Fora da Europa'])

    def test_rejected_is_not_zero_and_coalitions_are_year_specific(self):
        lisboa = self.old['constituencies'][10]
        rejected = next(c for c in lisboa['lists'] if c['code'] == 'MAS')
        self.assertEqual((rejected['status'], rejected['votes'], rejected['seats']), ('rejected', None, None))
        old_codes = {c['code']: c['label'] for c in self.old['constituencies'][0]['lists']}
        new_codes = {c['code']: c['label'] for c in self.new['constituencies'][0]['lists']}
        self.assertNotEqual(old_codes['PPD/PSD.CDS-PP.PPM'], new_codes['PPD/PSD.CDS-PP.PPM'])

    def test_inconsistent_results_are_rejected(self):
        bad = deepcopy(self.data)
        bad['elections'][0]['constituencies'][0]['valid'] += 1
        with patch.object(portugal.json, 'loads', return_value=bad):
            with self.assertRaises(ValueError):
                portugal.load_data()


if __name__ == '__main__':
    unittest.main()
