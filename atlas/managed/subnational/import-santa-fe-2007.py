"""Reproduce the 2007 governor results from the Tribunal's general-election workbook."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

URI = 'https://www.santafe.gov.ar/tribunalelectoral/wp-content/uploads/sites/84/2022/10/regr2007.ods'
HASH = '7794d3fe41daaf4a7c647de4ae79bfd5b6f3457d50e5089b7d7531cd402627fa'
CONTROLS = {'0501': 864524, '0500': 688197, '0003': 36916, '0505': 9503, '0022': 9274,
            '0014': 8805, '0038': 6345, '0172': 5620, '0174': 4835, '0037': 4022,
            '0036': 3321, '[': 133376, '{': 16436}
SPLITS = {'10': ('LA CAPITAL (CAMPA¥A)', 'LA CAPITAL'), '15': ('ROSARIO (CAMPA¥A)', 'ROSARIO')}
T = '{urn:oasis:names:tc:opendocument:xmlns:table:1.0}'


def fields(row, limit):
    values = []
    for cell in row:
        values.extend([''.join(cell.itertext()).strip()] *
                      min(int(cell.get(T + 'number-columns-repeated', '1')), limit - len(values)))
        if len(values) == limit:
            break
    return values


def result(votes):
    lists = {code: votes[code] for code in CONTROLS if code not in ('[', '{')}
    affirmative = sum(lists.values())
    valid = affirmative + votes['[']
    return {'list_votes': lists, 'affirmative': affirmative, 'blank': votes['['],
            'valid_source': valid, 'annulled': votes['{'], 'cast': valid + votes['{']}


def load_workbook(path):
    if sha256(path.read_bytes()).hexdigest() != HASH:
        raise ValueError('Official workbook hash changed; revalidate source before importing')
    with ZipFile(path) as book:
        root = ET.fromstring(book.read('content.xml'))
    rows = iter(root.findall('.//' + T + 'table-row'))
    expected = ['nrodpto', 'dpto', 'nroloca', 'loca', 'part', 'totgob', 'totdip', 'totsen', 'totint', 'totcon']
    if fields(next(rows), 10) != expected:
        raise ValueError('Unexpected workbook columns')
    keys, labels = set(), {}
    sections, departments = defaultdict(set), defaultdict(Counter)
    province = Counter()
    for row in rows:
        cols = fields(row, 6)
        if not any(cols):
            continue
        section, label, locality, _, code, votes = cols
        key = section, locality, code
        if key in keys or labels.setdefault(section, label) != label:
            raise ValueError(f'Duplicate locality/list or inconsistent section name: {key}')
        keys.add(key)
        raw, area = SPLITS.get(section, (label, label))
        count = int(votes)
        if raw != label or count < 0 or (count and code not in CONTROLS):
            raise ValueError(f'Unexpected row: {key}')
        sections[area].add(section)
        if count:
            departments[area][code] += count
            province[code] += count
    if (len(keys), len(labels), len(departments)) != (4090, 21, 19) or province != CONTROLS:
        raise ValueError('Workbook does not match source controls')
    return {'source_url': URI, 'sha256': HASH, 'province': result(province),
            'departments': {area: {**result(votes), 'source_sections': sorted(sections[area])}
                            for area, votes in sorted(departments.items())}}


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python3 import-santa-fe-2007.py regr2007.ods')
    print(json.dumps(load_workbook(Path(sys.argv[1])), ensure_ascii=False, sort_keys=True, separators=(',', ':')))
