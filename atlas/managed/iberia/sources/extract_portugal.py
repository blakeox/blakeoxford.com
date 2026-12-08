"""Regenerate Portugal's constituency data from pinned CNE spreadsheet archives.

Usage: python3 extract_portugal.py /path/to/2024.zip /path/to/2025.zip
Requires openpyxl only for source regeneration; published builds read the JSON.
"""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
SOURCES = [
    {'year': 2024, 'date': '2024-03-10',
     'archive': 'https://www.cne.pt/sites/default/files/dl/eleicoes/2024_ar/docs_geral/2024_ar_quadro_resultados.zip',
     'sha256': '147c007403fce428832913c7b7bca39a981b399bbbb49ebff1ca6b4fee52ebed',
     'workbook': '2024_ar_quadro_resultados.xlsx',
     'official_map': 'https://www.cne.pt/sites/default/files/dl/2024_ar_mapa_oficial_dr.pdf',
     'correction': 'https://www.cne.pt/sites/default/files/dl/eleicoes/2024_ar/docs_geral/2024_ar_mapa_oficial_retificacao_dr.pdf'},
    {'year': 2025, 'date': '2025-05-18',
     'archive': 'https://www.cne.pt/sites/default/files/dl/eleicoes/2025_ar/docs_geral/2025_ar_mapa_resultados.zip',
     'sha256': 'ae6d865df87289413783be298b23fbef719d6f198bc09dfde8c25c383526754b',
     'workbook': '2025_ar_mapa_resultados.xlsx',
     'official_map': 'https://www.cne.pt/sites/default/files/dl/eleicoes/2025_ar/2025_ar_mapa_oficial_dr.pdf',
     'correction': 'https://www.cne.pt/sites/default/files/dl/eleicoes/2025_ar/2025_ar_mapa_oficial_dr_retificacao.pdf'},
]
NAMES = ['Aveiro', 'Beja', 'Braga', 'Bragança', 'Castelo Branco', 'Coimbra', 'Évora', 'Faro',
         'Guarda', 'Leiria', 'Lisboa', 'Portalegre', 'Porto', 'Santarém', 'Setúbal',
         'Viana do Castelo', 'Vila Real', 'Viseu', 'RA Açores', 'RA Madeira', 'Europa', 'Fora da Europa']


def extract(path, source):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != source['sha256']:
        raise ValueError(f"CNE {source['year']} source digest changed; review before regenerating")
    with ZipFile(BytesIO(raw)) as archive:
        workbook = load_workbook(BytesIO(archive.read(source['workbook'])), data_only=True)
    sheet = workbook.active
    if [sheet.cell(3, col).value for col in range(3, 25)] != NAMES:
        raise ValueError('Unexpected constituency order')
    legend = {}
    for row in range(84, 108):
        value = sheet.cell(row, 1).value
        if isinstance(value, str) and ' - ' in value:
            code, label = value.split(' - ', 1)
            legend[code] = label.strip()
    parties = []
    for row in range(14, 77, 3):
        code = sheet.cell(row, 1).value
        if sheet.cell(row, 2).value != 'Número' or sheet.cell(row + 2, 2).value != 'md' or code not in legend:
            raise ValueError(f'Unexpected source party row {row}: {code}')
        parties.append((row, code, legend[code]))
    districts = []
    for index, name in enumerate(NAMES, 1):
        col = index + 2
        choices = []
        for row, code, label in parties:
            votes, seats = sheet.cell(row, col).value, sheet.cell(row + 2, col).value
            if type(votes) is int and type(seats) is int and votes >= 0 and seats >= 0:
                status = 'reported'
            elif votes == 'c.r.' and seats == '-':
                status, votes, seats = 'rejected', None, None
            elif votes == '-' and seats == '-':
                status, votes, seats = 'not_reported', None, None
            else:
                raise ValueError(f'Unexpected cell for {source["year"]} {name} {code}: {votes!r}, {seats!r}')
            choices.append({'code': code, 'label': label, 'status': status, 'votes': votes, 'seats': seats})
        districts.append({'id': index, 'name': name, 'overseas': index >= 21,
                          'registered': sheet.cell(4, col).value, 'voters': sheet.cell(5, col).value,
                          'blank': sheet.cell(8, col).value, 'invalid': sheet.cell(10, col).value,
                          'valid': sheet.cell(12, col).value,
                          'seat_total': sum(c['seats'] or 0 for c in choices), 'lists': choices})
    national = {key: sheet.cell(row, 25).value for key, row in
                [('registered', 4), ('voters', 5), ('blank', 8), ('invalid', 10), ('valid', 12)]}
    national['seat_total'] = 230
    return {**source, 'national': national, 'constituencies': districts}


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    data = {'country': 'PRT', 'scope': 'constituency_legislative_returns',
            'included_in_latin_america_totals': False,
            'elections': [extract(path, source) for path, source in zip(sys.argv[1:], SOURCES)]}
    # Keep each constituency on its own line for review and bounded diffs.
    header = json.dumps({k: v for k, v in data.items() if k != 'elections'}, ensure_ascii=False)[:-1]
    elections = []
    for election in data['elections']:
        metadata = json.dumps({k: v for k, v in election.items() if k != 'constituencies'}, ensure_ascii=False)[:-1]
        districts = ',\n'.join('    ' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) for d in election['constituencies'])
        elections.append('  ' + metadata + ',\n   \"constituencies\": [\n' + districts + '\n   ]}')
    output = header + ',\n \"elections\": [\n' + ',\n'.join(elections) + '\n ]}\n'
    (HERE / 'portugal-2024-2025.json').write_text(output, encoding='utf-8')
