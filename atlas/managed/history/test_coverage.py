"""Smoke-check sourced distinctions in the generated country timelines."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from history.timelines import coverage_rows  # noqa: E402

PUBLIC = HERE.parent / 'public' / 'timelines'
EXPECTED = {'election_interruption', 'restricted_ballot', 'archive_gap'}

for code, resumption in [('ARG', '1983-10-30'), ('CHL', '1989-12-14')]:
    slug = code.lower()
    data = json.loads((PUBLIC / f'{slug}.json').read_text())
    page = (PUBLIC / f'{slug}.html').read_text()
    congress = (PUBLIC / slug / 'congress.html').read_text()
    assert set(data['coverage_categories']) == EXPECTED
    contextual = [e for e in data['events'] if e['type'] in EXPECTED]
    assert {e['type'] for e in contextual} == EXPECTED and len(contextual) == 3
    for event in contextual:
        assert event['source'] and event['url'].startswith('https://')
        assert f'data-event="{event["type"]}"' in page
        assert f'data-event="{event["type"]}"' not in congress
    interruption, = (e for e in contextual if e['type'] == 'election_interruption')
    assert interruption['date'] < interruption['end'] == resumption
    # Lower-house coverage does not imply that the presidential returns are indexed.
    assert any(e['type'] == 'archive_gap' for e in coverage_rows(code, [
        {'type': 'legislative', 'date': resumption}
    ]))
    assert all(e['type'] != 'archive_gap' for e in coverage_rows(code, [
        {'type': 'presidential', 'date': resumption}
    ]))

assert coverage_rows('MEX', []) == []
print('Sourced historical statuses, endpoints, and archive-gap suppression passed.')
