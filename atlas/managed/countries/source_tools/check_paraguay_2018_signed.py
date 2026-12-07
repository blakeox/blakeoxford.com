"""Compare reviewed 2018 departmental returns with signed TSJE table transcriptions.

This check is partial: the fixture explicitly lists its reviewed departments.
It does not establish accuracy for unchecked rows or the seat roster.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
fixture = json.loads((HERE / 'paraguay-2018-signed-checks.json').read_text(encoding='utf-8'))
returns = json.loads((HERE.parent / 'paraguay-departments.json').read_text(encoding='utf-8'))
for check in fixture['checks']:
    matches = [r for r in returns if r['date'] == '2018-04-22'
               and r['department_id'] == check['department_id'] and r['office'] == check['office']]
    if len(matches) != 1:
        raise ValueError(f'Missing or duplicate contest: {check["department_id"]} {check["office"]}')
    result = matches[0]
    actual = {row['number']: row['votes'] for row in result['lists']}
    supplemental = check.get('supplemental_lists', {})
    if set(check['lists']) & set(supplemental):
        raise ValueError('A list cannot be both signed and supplemental')
    expected = {**check['lists'], **supplemental}
    if len(actual) != len(result['lists']) or actual != expected:
        raise ValueError(f'List votes differ from signed table: {check["department_id"]} {check["office"]}')
    if any(result[key] != check[key] for key in ('blank', 'invalid', 'cast')):
        raise ValueError(f'Ballot totals differ from signed table: {check["department_id"]} {check["office"]}')
supplemental = sum(bool(c.get('supplemental_lists')) for c in fixture['checks'])
print(f'Compared {len(fixture["checks"])} contests; {supplemental} uses a separately identified yearbook row.')
