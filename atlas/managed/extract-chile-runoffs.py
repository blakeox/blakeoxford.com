"""Rebuild Chile runoff data from the two pinned TRICEL xlsx files (requires openpyxl)."""
import argparse
import hashlib
import json
from pathlib import Path

from openpyxl import load_workbook

BASE = 'https://tribunalcalificador.cl/wp-content/uploads/'
SOURCE = 'https://tribunalcalificador.cl/resultados_de_elecciones/'
REGIONS = dict(enumerate((
    'Tarapacá', 'Antofagasta', 'Atacama', 'Coquimbo', 'Valparaíso', 'O’Higgins',
    'Maule', 'Biobío', 'La Araucanía', 'Los Lagos', 'Aysén', 'Magallanes',
    'Santiago Metropolitan', 'Los Ríos', 'Arica y Parinacota', 'Ñuble',
), 1))
CYCLES = (
    ('2021-12-19', 'Voluntary', 'Gabriel Boric', 15,
     '2022/01/Resultados-definitivos-eleccion-Presidencial-2021.xlsx',
     'a82930109dc0e65af4e0c889a987d9fa552d222436a63a1a76c543c38a4b8fcc',
     [4621231, 3650662, 68616, 23972, 8364481, 15030974]),
    ('2025-12-14', 'Compulsory in Chile', 'Jeannette Jara', 13,
     '2026/02/Resultados-definitivos-eleccion-Presidencial-2025-Segunda-Vuelta.xlsx',
     '8b68510c6d2a4e6682e50e890ea7b62fe09bbaad45c0f273f834fadaa1c8056f',
     [5222558, 7263236, 783816, 165344, 13434954, 15779102]),
)
FIELDS = ['opponent', 'kast', 'null', 'blank', 'cast', 'registered']


def regionless_footer(row, vote_column, national):
    return all(x is None for x in row[:6]) and list(row[vote_column:vote_column+6]) in ([None] * 6, national)


def load(path, cycle):
    date, rule, opponent, ix, filename, checksum, national = cycle
    if hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
        raise ValueError(f'{path}: workbook checksum changed')
    workbook = load_workbook(path, read_only=True, data_only=True)
    groups = {}

    def accumulate(key, votes, **meta):
        if key not in groups:
            groups[key] = {**meta, 'totals': [0] * len(FIELDS)}
        data = groups[key]
        if any(data[k] != v for k, v in meta.items()):
            raise ValueError(f'Conflicting metadata for {key}')
        data['totals'] = [a + b for a, b in zip(data['totals'], votes, strict=True)]

    rows = workbook['Mesa a mesa'].iter_rows(values_only=True)
    header = next(rows)
    if header[:6] != ('Número Región', 'Región', 'Número Provincia', 'Provincia', 'Número Comuna', 'Comuna') or header[ix+1] != 'JOSE ANTONIO KAST RIST':
        raise ValueError(f'{date}: unexpected worksheet headers')
    for row in rows:
        if regionless_footer(row, ix, national):
            continue
        region, region_label, province, province_label, commune, commune_label = row[:6]
        votes = tuple(0 if v is None and i < 4 else v for i, v in enumerate(row[ix:ix+6]))
        if (any(type(v) is not int or v < 0 for v in votes)
                or sum(votes[:4]) != votes[4] or votes[4] > votes[5]):
            raise ValueError(f'{date}: invalid vote row')
        accumulate('national', votes, name='National total', level='national')
        if commune is None:
            if region_label not in {'ÁFRICA', 'AMÉRICA', 'ASIA', 'EUROPA', 'OCEANÍA', 'EXTRANJERO'}:
                raise ValueError(f'{date}: missing domestic commune')
            accumulate('abroad', votes, name='Abroad', level='abroad')
            continue
        accumulate(f'r{region}', votes, name=REGIONS[region], level='region', region=region)
        accumulate(f'p{province}', votes, name=province_label.title(), level='province', region=region, province=province)
        accumulate(f'c{commune}', votes, name=commune_label.title(), level='commune', region=region, province=province)
    workbook.close()
    if groups['national']['totals'] != national:
        raise ValueError(f'{date}: national totals do not reconcile')
    if sum(group['level'] == 'region' for group in groups.values()) != 16:
        raise ValueError(f'{date}: missing region')
    return {'date': date, 'rule': rule, 'opponent': opponent, 'source': BASE + filename,
            'sha256': checksum, 'areas': groups}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runoff_2021', type=Path)
    parser.add_argument('runoff_2025', type=Path)
    parser.add_argument('--out', type=Path, default=Path(__file__).with_name('chile-runoffs.json'))
    args = parser.parse_args()
    result = [load(path, cycle) for path, cycle in zip((args.runoff_2021, args.runoff_2025), CYCLES, strict=True)]
    args.out.write_text(json.dumps({'sourceIndex': SOURCE, 'fields': FIELDS, 'cycles': result},
                                   ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n', encoding='utf-8')
