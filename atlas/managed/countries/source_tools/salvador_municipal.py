"""Rebuild the municipal fixtures from pdftotext -layout output of TSE Annex X/12-B and amended Decree 762."""
import argparse
import json
import re
import unicodedata
from pathlib import Path


def municipal_tables(path):
    contests, departments = [], {}
    for line in path.read_text(encoding='utf-8').splitlines():
        if match := re.fullmatch(r'\s*DEPARTAMENTO:\s+(\d+)\s+(\S.*?)\s*', line):
            dept = int(match[1])
            departments[dept] = match[2]
        elif match := re.fullmatch(
            r'\s*(\d+)\s+(.+?)\s+TOTAL VOTOS:\s+([\d,]+)\s+REGIDORES PROPIETARIOS:\s+(\d+)'
            r'\s+REGIDORES SUPLENTES:\s*(\d+)\s*', line,
        ):
            contests.append([dept, int(match[1]), match[2].title(), int(match[3].replace(',', '')),
                             int(match[4]), int(match[5]), []])
        elif match := re.fullmatch(r'\s*(\S(?:.*?\S)?)\s{2,}([\d,]+)\s+\d+\.\d+\s+((?:\d+\s+){7}\d+)\s*', line):
            numbers = list(map(int, match[3].split()))
            contests[-1][-1].append([match[1], int(match[2].replace(',', '')),
                                    numbers[0], numbers[1], numbers[4], numbers[7]])
    return contests, departments


def key(text):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFD', text.upper())
                           if not unicodedata.combining(c)).split())


def crosswalk(law, old, new, departments):
    aliases = {(1, 'SAN SALVADOR Y CAPITAL DE LA REPUBLICA'): 'SAN SALVADOR',
               (6, 'NAHULINGO'): 'NAHUILINGO', (7, 'SAN JOSE LA FUENTE'): 'SAN JOSE LAS FUENTES',
               (9, 'SAN JOSE LAS FLORES'): 'LAS FLORES'}
    old_ids, new_ids = ({(r[0], key(r[2])): r[1] for r in rows} for rows in (old, new))
    dept_ids = {key(label): ident for ident, label in departments.items()}
    joins = {}
    for line in law.read_text(encoding='utf-8').splitlines():
        for prefix in ('DEPARTAMENTO DE ', 'MUNICIPIO DE ', 'Distrito de '):
            if not line.strip().startswith(prefix):
                continue
            label = key(re.sub(r'\s*\(\d+\)$', '', line.strip()[len(prefix):]))
            if prefix == 'DEPARTAMENTO DE ':
                dept = dept_ids[label]
            elif prefix == 'MUNICIPIO DE ':
                current = new_ids[dept, label]
            else:
                previous = (dept, old_ids[dept, aliases.get((dept, label), label)])
                if previous in joins:
                    raise ValueError(f'Duplicate former municipality: {previous}')
                joins[previous] = current
    if len(joins) != 262 or {(d, n) for (d, _), n in joins.items()} != {(r[0], r[1]) for r in new}:
        raise ValueError('Incomplete legal boundary crosswalk')
    return [r[:-1] + [joins[r[0], r[1]], r[-1]] for r in old]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('annex21', 'annex24', 'decree', 'output'):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    old, departments = municipal_tables(a.annex21)
    new, _ = municipal_tables(a.annex24)
    for year, rows, chunk in ((2021, crosswalk(a.decree, old, new, departments), 2), (2024, new, 1)):
        serialized = [json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in rows]
        grouped = [', '.join(serialized[i:i+chunk]) for i in range(0, len(serialized), chunk)]
        (a.output / f'salvador-municipal-{year}.json').write_text('[\n' + ',\n'.join(grouped) + '\n]\n', encoding='utf-8')


if __name__ == '__main__':
    main()
