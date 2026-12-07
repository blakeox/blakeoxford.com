"""Verify Angola's source-backed national totals and generated public profile."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from world import build_world

HERE = Path(__file__).resolve().parent


class AngolaTest(unittest.TestCase):
    def test_generated_profile_and_export(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp)
            build_world(target, lambda title, desc, route, body, assets: assets + body)
            data = json.loads((target / 'world/ago-2022.json').read_text())
            self.assertEqual(sum(row['votes'] for row in data['parties']), 6272104)
            self.assertEqual(sum(row['seats'] for row in data['parties']), 220)
            self.assertEqual(data['valid'] + data['blank'] + data['invalid'], data['ballots'])
            page = (target / 'world/ago.html').read_text()
            self.assertIn('not a separate presidential ballot', page)
            self.assertIn('SADC election observation report', page)
            self.assertIn('3,209,429', page)
            self.assertIn('commission\'s 0.42%', page)
            self.assertIn('href="/world/ago-2022.json"', page)

    def test_cabo_verde_seat_allocation(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp)
            build_world(target, lambda title, desc, route, body, assets: assets + body)
            data = json.loads((target / 'world/cpv-2026.json').read_text())
            self.assertEqual(sum(row['votes'] for row in data['parties']), 188727)
            self.assertEqual([sum(row['seats'][i] for row in data['constituencies']) for i in range(3)], [37, 33, 2])
            self.assertEqual(len(data['constituencies']), 13)
            page = (target / 'world/cpv.html').read_text()
            self.assertIn('193,335', page)
            self.assertIn('193,329', page)
            self.assertIn('follows the published bulletin', page)
            self.assertEqual(sum(row['ballots'] for row in data['constituencies']), 193329)
            self.assertEqual([sum(row['votes'][i] for row in data['constituencies'] if row['votes'][i] is not None) for i in range(5)], [90660, 84458, 9812, 3268, 529])
            self.assertIn('Santiago Sul: votes by party', page)
            self.assertIn('Blank source cells are shown as not reported', page)
            self.assertIsNone(data['constituencies'][0]['votes'][3])


    def test_mozambique_result_and_seat_geography(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp)
            build_world(target, lambda title, desc, route, body, assets: assets + body)
            data = json.loads((target / 'world/moz-2024.json').read_text())
            self.assertEqual(sum(c['votes'] for c in data['candidates']), 6777113)
            self.assertEqual([sum(d['seats'][i] for d in data['constituencies']) for i in range(4)], [171, 43, 28, 8])
            self.assertEqual(len(data['constituencies']), 13)
            page = (target / 'world/moz.html').read_text()
            self.assertIn('Opposition parties rejected', page)
            self.assertIn('not party vote totals', page)
            self.assertIn('4,416,306', page)
            self.assertIn('Rest of world abroad', page)

    def test_guinea_bissau_constituencies_and_discrepancies(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp)
            build_world(target, lambda title, desc, route, body, assets: assets + body)
            data = json.loads((target / 'world/gnb-2023.json').read_text())
            self.assertEqual([(p['votes'], p['seats']) for p in data['parties']], [(264240, 54), (163509, 29), (100429, 12), (54784, 6), (29787, 1)])
            self.assertEqual(len(data['constituencies']), 29)
            self.assertEqual(sum(d['seats'] for d in data['constituencies']), 102)
            self.assertEqual(sum(d['voters'] for d in data['constituencies']), 710233)
            page = (target / 'world/gnb.html').read_text()
            self.assertIn('825 fewer', page)
            self.assertIn('not a complete national vote table', page)
            self.assertIn('Constituency 11 has one unaccounted', page)
            self.assertIn('constituency 16’s list votes exceed', page)
            self.assertIn('22 · África · Overseas', page)
            self.assertIn('23 · Europa · Overseas', page)
            self.assertIn('2025 election process was interrupted', page)

    def test_sao_tome_votes_and_seat_geography(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp)
            build_world(target, lambda title, desc, route, body, assets: assets + body)
            data = json.loads((target / 'world/stp-2026.json').read_text())
            self.assertEqual([p['votes'] for p in data['parties']], [18639, 18168, 4626, 4224, 1826, 1449, 845])
            self.assertEqual(sum(p['votes'] for p in data['parties']), 49777)
            self.assertEqual([sum(d['seats'][i] for d in data['constituencies']) for i in range(4)], [24, 23, 6, 2])
            page = (target / 'world/stp.html').read_text()
            self.assertIn('handwritten percentages', page)
            self.assertIn('4,224 votes for MCI/PS-PUN', page)
            self.assertIn('reports 4,222', page)
            self.assertIn('court image linked above contains only national votes', page)
            self.assertIn('Europe (overseas)', page)
            self.assertIn('Africa (overseas)', page)

    def test_equatorial_guinea_scope_and_discrepancies(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp)
            build_world(target, lambda title, desc, route, body, assets: assets + body)
            data = json.loads((target / 'world/gnq-2022.json').read_text())
            self.assertEqual([p['votes'] for p in data['candidates']], [405910, 9684, 2855])
            self.assertEqual(sum(p['votes'] for p in data['candidates']), 418449)
            self.assertEqual(data['combined']['voters'], 420531)
            self.assertEqual(data['government_summary']['voters'], 413148)
            self.assertEqual(sum(data['diplomatic']['candidate_votes']), 7386)
            page = (target / 'world/gnq.html').read_text()
            self.assertIn('94.9%', page)
            self.assertIn('97.00%', page)
            self.assertIn('scope unclear', page)
            self.assertIn('exceed its diplomatic valid total by 20', page)
            self.assertIn('alleged fraud', page)
            self.assertIn('ruling party rejected', page)
            self.assertIn('additional appointed members', page)

    def test_timor_leste_official_national_result(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp)
            build_world(target, lambda title, desc, route, body, assets: assets + body)
            data = json.loads((target / 'world/tls-2023.json').read_text())
            self.assertEqual(len(data['parties']), 17)
            self.assertEqual(sum(row['votes'] for row in data['parties']), 692521)
            self.assertEqual(sum(row['seats'] for row in data['parties']), 65)
            self.assertEqual(sum(data[k] for k in ('valid', 'blank', 'invalid', 'rejected', 'abandoned')), data['voters'])
            page = (target / 'world/tls.html').read_text()
            self.assertIn('not a direct presidential ballot', page)
            self.assertIn('Municipal and overseas returns are not yet indexed', page)
            self.assertIn('288,289', page)
            self.assertIn('26 abandoned', page)
            self.assertIn('href="/world/tls-2023.json"', page)


if __name__ == '__main__':
    unittest.main()
