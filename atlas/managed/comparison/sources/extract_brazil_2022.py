"""Reconcile the pinned TSE candidate archive against the published supplement."""
import csv
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile


def verify(archive, expected):
    if sha256(archive.read_bytes()).hexdigest() != expected['archive_sha256']:
        raise ValueError('TSE archive changed; review the new source before updating the pin')
    votes = Counter()
    names = {}
    regions = set()
    with ZipFile(archive) as z, z.open(expected['archive_member']) as raw:
        rows = csv.DictReader(io.TextIOWrapper(raw, encoding='latin-1', newline=''), delimiter=';')
        for row in rows:
            if (row['NR_TURNO'], row['CD_ELEICAO'], row['CD_CARGO']) != ('1', '544', '1'):
                continue
            if row['DT_ELEICAO'] != '02/10/2022':
                raise ValueError('Unexpected election date')
            regions.add(row['SG_UF'])
            if row['NM_TIPO_DESTINACAO_VOTOS'] != 'Válido':
                raise ValueError('Unexpected vote destination')
            number = row['NR_CANDIDATO']
            label = (row['NM_URNA_CANDIDATO'], row['SG_PARTIDO'])
            if number in names and names[number] != label:
                raise ValueError('Candidate labels differ across zones')
            names[number] = label
            votes[number] += int(row['QT_VOTOS_NOMINAIS_VALIDOS'])
    actual = {number: (names[number][0], names[number][1], count) for number, count in votes.items()}
    recorded = {row['number']: (row['name'], row['party'], row['votes']) for row in expected['candidates']}
    expected_regions = set('AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO ZZ'.split())
    if regions != expected_regions or actual != recorded or sum(votes.values()) != expected['valid_votes']:
        raise ValueError('Candidate results do not match the supplement')


if __name__ == '__main__':
    data = json.loads(Path(__file__).with_name('brazil-2022-first.json').read_text(encoding='utf-8'))
    verify(Path(sys.argv[1]), data)
    print('TSE first-round candidate votes and denominator match the pinned supplement.')
