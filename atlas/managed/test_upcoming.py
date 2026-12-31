"""Calendar data integrity tests independent of a browser runtime."""
import unittest

from upcoming import card, entries


class UpcomingCalendarTests(unittest.TestCase):
    def test_midoes_is_a_separate_official_parish_election(self):
        rows = entries()
        by_id = {row['id']: row for row in rows}
        self.assertEqual(len(rows), len(by_id))
        row = by_id['prt-midoes-parish-2027']
        self.assertEqual(
            (row['country_code'], row['region'], row['profile'], row['date'],
             row['through'], row['precision'], row['confidence']),
            ('PRT', 'Iberian peers', '/iberia/prt', '2027-02-28', None, 'day', 'scheduled'),
        )
        self.assertEqual(row['source_url'], 'https://www.cne.pt/content/af-de-midoes-tabuacoimbra')
        self.assertIn('15408/2026', row['authority'])
        self.assertIn('Tábua, Coimbra district', row['note'])
        self.assertIn('Not a national or general local election.', row['note'])
        self.assertIn('datetime="2027-02-28"', card(row))
        self.assertIn('Official schedule', card(row))
        self.assertEqual(by_id['slv-general']['date'], row['date'])
        self.assertEqual(by_id['slv-general']['country_code'], 'SLV')

    def test_prior_portugal_schedules_remain_distinct(self):
        by_id = {row['id']: row for row in entries()}
        january = by_id['prt-parish']
        self.assertEqual((january['date'], january['confidence']), ('2027-01-10', 'scheduled'))
        for parish in ('Ferreira do Alentejo', 'Paçô', 'Rapoula do Côa'):
            self.assertIn(parish, january['note'])
        self.assertEqual((by_id['prt-azores']['date'], by_id['prt-azores']['confidence']),
                         ('2028-09', 'preliminary'))
