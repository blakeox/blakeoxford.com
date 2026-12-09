"""Extract certified 2024 Panama presidential totals from the pinned tribunal CSV."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

DIGEST = 'a43a4c23759c761380e41505718d6854d4d992e02ac3dee0d09cd8447116bc4a'
SOURCE = 'https://www.datosabiertos.gob.pa/dataset/d6cec812-c682-42ff-9e9e-0bc9960a2cc7/resource/8de5b05e-37b5-456d-8164-22892ce05f48/download/cuadro-02-presidente-3-1.csv'
PDF = 'https://www.datosabiertos.gob.pa/dataset/d6cec812-c682-42ff-9e9e-0bc9960a2cc7/resource/956c63fd-5539-4be4-874d-42282db97fd2/download/cuadro-02-presidente-3-1.pdf'
NAMES = ['José Gabriel Carrizo Jaén', 'José Raúl Mulino Quintero', 'Rómulo Alberto Roux Moses', 'Ricardo Lombana', 'Martín Torrijos', 'Melitón Alejandro Arrocha', 'Zulay Leyset Rodríguez Lu', 'Maribel Gordon Calderón']


def extract(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError('Unexpected Panama source digest')
    rows = csv.reader(raw.decode('cp437').splitlines(), delimiter=';')
    groups, national, current = [], None, None
    for r in rows:
        if len(r) < 26 or not r[0].strip() or not r[1].replace(',', '').isdigit(): continue
        values = [int(r[i].replace(',', '')) for i in (1, 2, 6, 10, 14, 16, 18, 22, 24)]
        if values[0] != sum(values[1:]): raise ValueError('Candidate total mismatch')
        entry = {'name': r[0].strip(), 'valid': values[0], 'votes': values[1:]}
        if r[0] == 'Total': national = entry
        elif r[0].startswith(' '):
            if current is None: raise ValueError('Circuit without parent')
            current['circuits'].append(entry)
        else:
            current = {**entry, 'circuits': []}; groups.append(current)
    return {'country': 'PAN', 'date': '2024-05-05', 'source': SOURCE, 'pdf': PDF, 'sha256': DIGEST,
            'candidates': NAMES, 'national': national, 'groups': groups}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('source'); parser.add_argument('--out', required=True)
    args = parser.parse_args(); data = extract(args.source)
    Path(args.out).write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
