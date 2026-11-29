"""Rebuild from the two DINE GENERAL ZIPs specified in README.md; no network required."""
import csv
import io
import json
import sys
from collections import Counter, defaultdict
from hashlib import file_digest
from pathlib import Path
from zipfile import ZipFile

def aggregate(path, year):
    tallies = defaultdict(Counter)
    stations = {}
    names = {}
    with ZipFile(path) as archive:
        filename, = [n for n in archive.namelist() if 'resultadoelectorales' in n.lower() or 'resultadoselectorales' in n.lower()]
        with archive.open(filename) as stream:
            rows = csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8-sig', newline=''))
            for row in rows:
                if row['cargo_id'] != '1' or row['padron_tipo'] != 'NORMAL' or row['mesa_tipo'] != 'NATIVOS':
                    continue
                district = int(row['distrito_id'])
                if not 1 <= district <= 24:
                    continue
                assert row['eleccion_tipo'] == 'GENERAL' and row['recuento_tipo'] == 'PROVISORIO'
                assert int(next(iter(row.values()))) == year
                names[district] = row['distrito_nombre']
                key = district, row['seccion_id'], row['circuito_id'], row['mesa_id']
                eligible = int(row['mesa_electores'])
                assert stations.setdefault(key, eligible) == eligible
                kind = row['votos_tipo']
                party = row['agrupacion_nombre'].strip() if kind == 'POSITIVO' else None
                tallies[district][kind, party] += int(row['votos_cantidad'])
    counts = Counter()
    for (district, *_), eligible in stations.items():
        counts[district] += eligible
    out = {}
    for district, tally in sorted(tallies.items()):
        parties = {party: votes for (kind, party), votes in sorted(tally.items()) if kind == 'POSITIVO'}
        assert all(parties) and sum(parties.values()) > 0
        cast = tally.total()
        assert 0 < cast <= counts[district], (district, cast, counts[district])
        out[district] = dict(name=names[district], registeredReported=counts[district], ballots=cast,
                             positive=sum(parties.values()), parties=parties,
                             other={kind: votes for (kind, party), votes in sorted(tally.items()) if party is None})
    assert set(out) == set(range(1, 25)), (year, set(out))
    with path.open('rb') as f:
        checksum = file_digest(f, 'sha256').hexdigest()
    return dict(sha256=checksum, districts=out)

if __name__ == '__main__':
    first, second = map(Path, sys.argv[1:])
    compact = lambda obj: json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    print('{')
    for i, (year, path) in enumerate(((2019, first), (2023, second))):
        result = aggregate(path, year)
        print(f'  "{year}": {{"sha256":"{result["sha256"]}", "districts": {{')
        entries = [f'    "{key}":{compact(row)}' for key, row in result['districts'].items()]
        print(',\n'.join(', '.join(entries[n:n + 6]) for n in range(0, len(entries), 6)))
        print('  }}' + (',' if i == 0 else ''))
    print('}')
