"""Rebuild first-round regional returns from pinned TRICEL workbooks (openpyxl required)."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import unicodedata
from openpyxl import load_workbook

BASE = 'https://tricel.cl/wp-content/uploads/'
REGIONS = ('Tarapacá', 'Antofagasta', 'Atacama', 'Coquimbo', 'Valparaíso', 'O’Higgins', 'Maule',
           'Biobío', 'La Araucanía', 'Los Lagos', 'Aysén', 'Magallanes', 'Santiago Metropolitan',
           'Los Ríos', 'Arica y Parinacota', 'Ñuble', 'Abroad')
CYCLES = (
    {'date': '2021-11-21', 'rule': 'Voluntary',
     'source': BASE + '2021/12/Resultados-Ofciales-Eleccion-Presidencial-21-de-noviembre-de-2021.xlsx',
     'sha256': '2adf8a2505f76453df63966a646b10b81dcef0e41c8ce8b22f7111f673acc049',
     'decision': BASE + '2023/01/2021-Primera-votacion-Presidente.pdf',
     'names': ['Gabriel Boric Font', 'José Antonio Kast Rist', 'Yasna Provoste Campillay',
               'Sebastián Sichel Ramírez', 'Eduardo Artés Brichetti', 'Marco Enríquez-Ominami Gumucio', 'Franco Parisi Fernández'],
     'national': [1815024, 1961779, 815563, 898635, 102897, 534383, 900064, 55480, 30493, 7028345, 7114318, 15030974]},
    {'date': '2025-11-16', 'rule': 'Compulsory in Chile',
     'source': BASE + '2026/02/Resultados-definitivos-eleccion-Presidencial-2025-Primera-Vuelta.xlsx',
     'sha256': 'd39e58a427adaf7f0befd10dd8f16d1767ca10983775e3bd66e45e4b64da0f91',
     'decision': 'https://www.bcn.cl/leychile/navegar?idNorma=1219231',
     'names': ['Franco Parisi Fernández', 'Jeannette Jara Román', 'Marco Antonio Enríquez-Ominami Gumucio',
               'Johannes Kaiser Barents-Von Hohenhagen', 'José Antonio Kast Rist', 'Eduardo Antonio Artés Brichetti',
               'Evelyn Matthei Fornet', 'Harold Mayne-Nicholls Sécul'],
     'national': [2557737, 3483490, 154698, 1808434, 3104458, 85392, 1617720, 163105, 361403, 141989, 12975034, 13478426, 15779102]},
)


def normalize(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', value) if not unicodedata.combining(c)).casefold()


def extract(path, cycle):
    if sha256(path.read_bytes()).hexdigest() != cycle['sha256']:
        raise ValueError(f"Unexpected workbook checksum for {cycle['date']}")
    workbook = load_workbook(path, read_only=True, data_only=True)
    year = int(cycle['date'][:4])
    sheets = workbook.worksheets[1:18] if year == 2021 else workbook.worksheets[:17]
    if len(sheets) != 17 or [s.title.split('.', 1)[0] for s in sheets] != [str(i) for i in range(1, 18)]:
        raise ValueError('Unexpected workbook region order')
    count, first, name_col, vote_col = (7, 9, 2, 4) if year == 2021 else (8, 11, 4, 5)
    rows = (16, 17, 18, 19, 20) if year == 2021 else (20, 21, 23, 24, 26)
    areas = []
    for i, sheet in enumerate(sheets):
        # Names are not perfectly accented across sheets. Compare normalized text.
        for n, expected in enumerate(cycle['names']):
            actual = sheet.cell(first+n, name_col).value
            if normalize(actual) != normalize(expected):
                raise ValueError(f"Unexpected candidate at {sheet.title}: {actual!r}")
        values = [sheet.cell(first+n, vote_col).value for n in range(count)] + [sheet.cell(row, vote_col).value for row in rows]
        if any(type(v) is not int or v < 0 for v in values):
            raise ValueError(f'Invalid figures in {sheet.title}')
        votes, null, blank, valid, cast, registered = values[:count], *values[count:]
        if sum(votes) != valid or valid + null + blank != cast or cast > registered:
            raise ValueError(f'Unreconciled figures in {sheet.title}')
        areas.append({'id': i+1, 'name': REGIONS[i], 'overseas': i == 16, 'values': values})
    total = [sum(area['values'][j] for area in areas) for j in range(count+5)]
    if total != cycle['national']:
        raise ValueError(f"National total mismatch in {cycle['date']}")
    workbook.close()
    return {**cycle, 'areas': areas}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('first_2021', type=Path)
    p.add_argument('first_2025', type=Path)
    p.add_argument('--out', type=Path, default=Path(__file__).with_name('chile-first-rounds.json'))
    args = p.parse_args()
    cycles = [extract(path, cycle) for path, cycle in zip((args.first_2021, args.first_2025), CYCLES, strict=True)]
    # One region per line keeps the source data reviewable without excessive diff size.
    output = '{"country":"CHL","fields":"candidate votes in ballot order; null, blank, valid, cast, registered",\n"cycles":[\n'
    chunks = []
    for cycle in cycles:
        meta = json.dumps({k: v for k, v in cycle.items() if k != 'areas'}, ensure_ascii=False)[:-1]
        chunks.append(meta + ',"areas":[\n' + ',\n'.join(json.dumps(a, ensure_ascii=False, separators=(',', ':')) for a in cycle['areas']) + '\n]}')
    args.out.write_text(output + ',\n'.join(chunks) + '\n]}\n', encoding='utf-8')
