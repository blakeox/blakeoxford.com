"""Check certified allocation matching and static comparison routes."""
import json
from pathlib import Path
import tempfile
import unittest

from iberia.comparison import comparison_data
from iberia.pages import build_iberia


class IberianComparisonTest(unittest.TestCase):
    def test_scope_and_partition(self):
        peers = json.loads(Path(__file__).with_name('peers.json').read_text())
        for slug, peer in peers.items():
            with self.subTest(slug=slug):
                data = comparison_data(slug, peer)
                self.assertFalse(data['included_in_latin_america_totals'])
                self.assertEqual(data['metric'], 'allocated_seats_at_election')
                self.assertNotEqual(data['later']['date'], '2026-11-29')
                self.assertTrue(all(n['chamber_share_change_pp'] == round(n['chamber_share_change_pp'], 6)
                                    for n in data['matched']))
                for stage in ('earlier', 'later'):
                    election = data[stage]
                    count = sum(item[stage]['seats'] for item in data['matched'])
                    count += sum(item['seats'] for item in data['unmatched_by_date'][election['date']])
                    self.assertEqual(count, election['total_seats'])
                    self.assertTrue(election['source']['url'].startswith('https://'))
        esp = comparison_data('esp', peers['esp'])
        prt = comparison_data('prt', peers['prt'])
        self.assertEqual(next(n['seat_change'] for n in esp['matched'] if n['label'] == 'PP'), 48)
        self.assertEqual(next(n['seat_change'] for n in prt['matched'] if n['label'] == 'Chega'), 10)
        for vote in prt['unmatched_by_date'].values():
            self.assertIn('AD and allied lists', {row['label'] for row in vote})

    def test_links_and_outputs(self):
        def shell(title, description, route, body, assets):
            return f'<title>{title}</title>{assets}{body}'
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)
            build_iberia(target, shell)
            for slug in ('esp', 'prt'):
                route = f'/iberia/{slug}/compare'
                self.assertIn(f'href="{route}"', (target / f'iberia/{slug}.html').read_text())
                path = target / route[1:]
                self.assertTrue(path.with_suffix('.json').is_file())
                text = path.with_suffix('.html').read_text()
                self.assertIn('scope="row"', text)
                self.assertIn(f'href="{route}.json"', text)
                self.assertIn('Other parties and alliances', text)


if __name__ == '__main__':
    unittest.main()
