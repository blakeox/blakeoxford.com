"""Normalize INE's 64 federal-entity JSON files. Usage: python aggregate_mexico.py raw/."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

YEARS = ('2018', '2024')
TICKETS = {
    '2018': {
        'PAN_PRD_MC': ('Ricardo Anaya Cortés', 'PAN–PRD–MC'),
        'PRI_PVEM_NA': ('José Antonio Meade Kuribreña', 'PRI–PVEM–Nueva Alianza'),
        'PT_MORENA_PES': ('Andrés Manuel López Obrador', 'Morena–PT–PES'),
        'CI_76991': ('Jaime Rodríguez Calderón', 'Independent'),
    },
    '2024': {
        'MC': ('Jorge Álvarez Máynez', 'Movimiento Ciudadano'),
        'PAN_PRI_PRD': ('Xóchitl Gálvez Ruiz', 'PAN–PRI–PRD'),
        'PVEM_PT_MORENA': ('Claudia Sheinbaum Pardo', 'Morena–PT–PVEM'),
    },
}
MORENA = {'2018': 'PT_MORENA_PES', '2024': 'PVEM_PT_MORENA'}


def state_url(year, entity):
    return f'https://computos{year}.ine.mx/assets/JSON/PRESIDENTE/ESTATAL/Presidente_ESTATAL_{entity}.json'


def normalize(raw):
    result = {}
    for entity in range(1, 33):
        row = {}
        for year in YEARS:
            file_ = raw / year / f'Presidente_ESTATAL_{entity}.json'
            content = file_.read_bytes()
            inp = json.loads(content)
            assert inp['idNodo'] == entity and inp['nivelNodo'] == 'ESTATAL'
            tallies = {v['siglasPartido']: v['total'] for v in inp['votosCandidatoPartidoCoalicion']}
            assert tallies.keys() == TICKETS[year].keys() | {'VN', 'CNR'} | ({'CI_39987'} if year == '2018' else set()), (year, entity, tallies)
            ballots, registered = inp['totalVotos'], inp['listaNominal']
            assert sum(tallies.values()) == ballots and 0 < ballots <= registered
            assert abs(100 * ballots / registered - inp['porcentajeParticipacionCiudadana']) < 0.00011
            assert inp['actasContabilizadas']['total'] == inp['totalActas']
            name = inp['nombreNodo'].strip()
            row[year] = dict(name=name, registered=registered, ballots=ballots, tallies=tallies,
                             sha256=sha256(content).hexdigest())
        result[str(entity)] = row
    return result


if __name__ == '__main__':
    data = normalize(Path(sys.argv[1]))
    print(json.dumps(data, ensure_ascii=False, indent=2))
