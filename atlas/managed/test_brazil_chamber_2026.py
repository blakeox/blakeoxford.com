"""Federal Chamber totals, elected roster, provenance and publication checks."""
from copy import deepcopy
import csv
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from brazil_chamber_2026 import AP_REPORT, DATA, ELECTED, ROUTE, build_brazil_chamber, validate


class BrazilChamberTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(DATA.read_text(encoding='utf-8'))
        cls.data = validate(cls.raw)

    def test_official_roster_and_ballot_controls(self):
        d = self.data
        self.assertEqual(len(d['areas']), 27)
        seats = sorted(':'.join((a['area'], c['candidate_id'], c['party'])) for a in d['areas']
                       for c in a['candidates'] if c['result'] in ELECTED)
        self.assertEqual(len(seats), 513)
        # Independent Chamber of Deputies roster, stable jurisdiction, TSE ID and party.
        self.assertEqual(hashlib.sha256('\n'.join(seats).encode()).hexdigest(),
                         '7849702a530c667a56bdd3adc93b57b9bf48ab7c37b67c03a40cbe0e7926ebb6')
        self.assertEqual(d['totals'], dict(cast=124768485, valid=113700862, nominal=110247973,
            list_votes=3452889, blank=6445372, null=4266954, annulled=47835, annulled_under_review=307462))
        self.assertEqual(d['party_seats']['PL'], 121)
        self.assertEqual(d['party_seats']['PT'], 70)
        self.assertEqual(d['federation_seats']['PCDOB / PT / PV'], 88)

    def test_ap_and_non_rank_allocation(self):
        areas = {a['area']: a for a in self.data['areas']}
        ap = areas['AP']
        self.assertEqual(ap['seat_source'], AP_REPORT)
        self.assertEqual(ap['ea20_status'], 'reprocessing')
        self.assertEqual(self.data['ap_report']['page'], 84)
        self.assertEqual(sum(c['result_source'] == 'sistot' for c in ap['candidates']), 8)
        self.assertEqual({c['result'] for c in ap['candidates'] if not c['result_source']}, {'not_stated'})
        go = {c['candidate']: c for c in areas['GO']['candidates']}
        aava = next(c for n, c in go.items() if 'AAVA SANTIAGO' in n)
        fabio = next(c for n, c in go.items() if 'FÁBIO SOUSA' in n or 'FABIO SOUSA' in n)
        self.assertEqual((aava['votes'], aava['result'] in ELECTED), (123311, False))
        self.assertEqual((fabio['votes'], fabio['result']), (43643, 'average'))

    def test_bad_provenance_and_balances_fail(self):
        for key, value in [('seat_source', 'https://example.com/'), ('valid', 1), ('seats', 9)]:
            bad = deepcopy(self.raw)
            next(a for a in bad['areas'] if a['area'] == 'AP')[key] = value
            with self.assertRaises(ValueError):
                validate(bad)

    def test_html_and_export_parity(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp)
            build_brazil_chamber(target, lambda title, desc, route, body, css: body, 'NAV', '')
            pub = target / ROUTE.lstrip('/')
            page = pub.with_suffix('.html').read_text(encoding='utf-8')
            self.assertEqual(page.count('<details>'), 27)
            for a in self.data['areas']:
                self.assertRegex(page, rf'<details><summary>[^<]*</summary><p id="state-{a["area"]}">')
                self.assertIn(f'href="#state-{a["area"]}"', page)
            self.assertIn(AP_REPORT, page)
            self.assertIn('awaiting reprocessing', page)
            self.assertEqual(json.loads(pub.with_suffix('.json').read_text(encoding='utf-8')), self.data)
            with pub.with_suffix('.csv').open(encoding='utf-8', newline='') as f:
                rows = list(csv.DictReader(f))
            expected = [(a['area'], c['candidate_id'], str(c['votes']), c['result'], c['result_source'])
                        for a in self.data['areas'] for c in a['candidates']]
            self.assertEqual(len(expected), 7247)
            self.assertEqual([(r['area'], r['candidate_id'], r['votes'], r['result'], r['result_source'])
                              for r in rows], expected)


if __name__ == '__main__':
    unittest.main()
