"""Reproduce the Atlas 2011 governor totals from the Tribunal's regr2011.ods."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

URI = 'https://www.santafe.gov.ar/tribunalelectoral/wp-content/uploads/sites/84/2022/10/regr2011.ods'
REGISTER = ('https://www2.congreso.gob.pe/sicr/cendocbib/con4_uibd.nsf/'
            '34FA262C857088E905257CD1007114D3/%24FILE/1_pdfsam_Libro-Boleta-Unica.pdf#page=85')
HASH = '8213905032f00665841c161a308b03d358f362436ee09ad473cb06c9e3cdc08c'
CONTROLS = {'9000': 676805, '9006': 615368, '9001': 388231, '0014': 11161,
            '0704': 9001, '0036': 4963, '[': 41974, '{': 77460}
SPLITS = {'10': ('LA CAPITAL (CAMPAÑA)', 'LA CAPITAL'), '15': ('ROSARIO (CAMPAÑA)', 'ROSARIO')}
T = '{urn:oasis:names:tc:opendocument:xmlns:table:1.0}'


def fields(row, limit):
    values = []
    for cell in row:
        values.extend([''.join(cell.itertext())] *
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
    if fields(next(rows), 10) != ['secc', 'cirn', 'cirl', 'departmento', 'localidad',
                                  'tipo', 'part', 'partido', 'sorp', 'total gobernador']:
        raise ValueError('Unexpected workbook columns')
    keys, raw_labels = set(), {}
    section_codes, departments = defaultdict(list), defaultdict(Counter)
    province = Counter()
    for row in rows:
        c = fields(row, 10)
        if not c or not any(c):
            continue
        section, circuit, letter, label, _, _, code, _, _, votes = c
        key = section, circuit, letter, code
        if key in keys or raw_labels.setdefault(section, label) != label:
            raise ValueError(f'Duplicate record or conflicting section label: {key}')
        keys.add(key)
        raw, area = SPLITS.get(section, (label, label))
        if raw != label:
            raise ValueError(f'Unexpected split section label for {section}')
        if section not in section_codes[area]:
            section_codes[area].append(section)
        n = int(votes)
        if n < 0 or (n and code not in CONTROLS):
            raise ValueError(f'Unexpected governor votes for {key}: {n}')
        if n:
            departments[area][code] += n
            province[code] += n
    if (len(keys), len(raw_labels), len(departments)) != (4079, 21, 19) or province != CONTROLS:
        raise ValueError('Workbook does not match the independent province controls')
    return {'source_url': URI, 'sha256': HASH, 'registration_source': REGISTER,
            'province': result(province),
            'departments': {area: {**result(votes), 'source_sections': sorted(section_codes[area])}
                            for area, votes in sorted(departments.items())}}


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python3 import-santa-fe-2011.py regr2011.ods')
    print(json.dumps(load_workbook(Path(sys.argv[1])), ensure_ascii=False, sort_keys=True, separators=(',', ':')))
