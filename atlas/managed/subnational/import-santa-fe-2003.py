"""Reproduce Atlas results from the Santa Fe Tribunal's 2003 general-election workbooks."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from xml.etree import ElementTree
from zipfile import ZipFile

BASE = 'https://www.santafe.gov.ar/tribunalelectoral/wp-content/uploads/sites/84/2022/10/'
HASHES = {'resu2003.ods': '66113b33cbf324bceedd88c5218122ad532319d6ee07906747f5d9ee7e7f00cc',
          'cand2003.ods': '61c491350e563a4b133a267c789c201b64b46880fdff69a902ae720d948df5b5',
          'gana2003.ods': '9f7eed8ef7cf8eac749e7d035623d89a65ce443254d7d03a4b0125bb24a28a3e'}
NS = '{urn:oasis:names:tc:opendocument:xmlns:table:1.0}'
LEMAS = {'I': 'Partido Justicialista', 'Y': 'Partido Socialista', 'C': 'Partido Demócrata Progresista',
         'E': 'Izquierda Unida', 'T': 'Partido Humanista', 'P': 'Partido Obrero',
         'M': 'Círculo de Integración Republicana'}
CONTROLS = dict(zip('IYCETPM[{', (721394, 639440, 34388, 9220, 5256, 4648, 1311, 254696, 20394)))
SPLITS = {'10': ('LA CAPITAL (CAMPA¥A)', 'LA CAPITAL'), '15': ('ROSARIO (CAMPA¥A)', 'ROSARIO')}
LAW = 'https://www.santafe.gob.ar/normativa/getFile.php?cod=7660b6ee77c7e9e2ff91f922464aab37&id=222545&item=106990#page=1'
AMENDMENT = 'https://www.santafe.gov.ar/boletinoficial/ver.php?seccion=04-12-2002ley12079.htm'
YEARBOOK = 'https://www.santafe.gov.ar/index.php/web/content/download/40114/204150/file/c0308002.xls'


def rows(path, width):
    if sha256(path.read_bytes()).hexdigest() != HASHES[path.name]:
        raise ValueError(f'Workbook hash changed: {path.name}')
    with ZipFile(path) as book:
        doc = ElementTree.fromstring(book.read('content.xml'))
    for row in doc.findall('.//' + NS + 'table-row'):
        result = []
        for cell in row:
            result += [''.join(cell.itertext()).strip()] * min(
                int(cell.get(NS + 'number-columns-repeated', '1')), width - len(result))
            if len(result) == width:
                break
        if any(result):
            yield result


def verified(directory):
    roster = rows(directory / 'cand2003.ods', 12)
    assert next(roster)[8:12] == ['NOMCARGO,C,34', 'SITUACIO,C,22', 'ORDEN,C,2', 'NOMBRE,C,39']
    tickets = defaultdict(dict)
    for row in roster:
        office = row[8].lower()
        if office in ('gobernador', 'vicegobernador'):
            assert office not in tickets[row[4], row[6]]
            tickets[row[4], row[6]][office] = row[11]
    grouped_by_id = {}
    for (lema, code), offices in sorted(tickets.items()):
        key = (lema, offices['gobernador'], offices['vicegobernador'])
        grouped_by_id.setdefault(key, []).append(code)
    groups = {f'{lema}:{codes[0]}': {'lema': lema, 'governor': gov, 'vice_governor': vice, 'sublemas': codes}
              for (lema, gov, vice), codes in grouped_by_id.items()}
    ticket_ids = {(row['lema'], code): key for key, row in groups.items() for code in row['sublemas']}
    assert len(tickets) == 32 and len(groups) == 13, (len(tickets), len(groups))
    tally = rows(directory / 'resu2003.ods', 9)
    assert next(tally) == ['nrodpto','dpto','nroloca','loca','lema','nomblema','sublema','nombsubl','totgob']
    areas, sections, labels = defaultdict(Counter), defaultdict(set), {}
    keys, total = set(), Counter()
    for section, label, locality, _, lema, _, sub, _, votes in tally:
        key = (section, locality, lema, sub)
        assert key not in keys and labels.setdefault(section, label) == label
        raw, department = SPLITS.get(section, (label,label))
        n = int(votes)
        assert raw == label and n >= 0
        if n:
            assert lema in CONTROLS
            assert (lema, sub) in ticket_ids or sub == '999'
            areas[department][lema, sub] += n
            total[lema, sub] += n
        keys.add(key)
        sections[department].add(section)
    assert (len(keys),len(labels),len(areas)) == (8712,21,19)

    def summarize(counts):
        by_lema, by_ticket, unattributed = Counter(), Counter(), Counter()
        for (lema, sub), count in counts.items():
            by_lema[lema] += count
            ticket = ticket_ids.get((lema, sub))
            if ticket:
                by_ticket[ticket] += count
            elif lema in LEMAS:
                unattributed[lema] += count
        affirmative = sum(by_lema[k] for k in LEMAS)
        assert sum(by_ticket.values()) + sum(unattributed.values()) == affirmative
        return {'lema_votes':{k:by_lema[k] for k in LEMAS}, 'ticket_votes':{k:by_ticket[k] for k in groups},
                'unattributed_lema_votes':dict(unattributed), 'affirmative':affirmative,
                'blank':by_lema['['], 'annulled':by_lema['{'], 'cast':sum(by_lema.values())}

    province = summarize(total)
    assert (province['lema_votes'] | {'[':province['blank'], '{':province['annulled']}) == CONTROLS
    elect = rows(directory / 'gana2003.ods', 11)
    assert next(elect)[8:11] == ['nomcargo','situacio','nombre']
    elected = [r for r in elect if r[8].lower() in ('gobernador','vicegobernador')]
    assert {(r[4],r[8].lower(),r[10]) for r in elected} == {
        ('I','gobernador','OBEID JORGE ALBERTO'), ('I','vicegobernador','BIELSA MARIA EUGENIA')}
    winner = max((k for k in groups if groups[k]['lema'] == max(LEMAS,key=province['lema_votes'].get)),
                 key=province['ticket_votes'].get)
    assert winner == 'I:001' and max(groups,key=province['ticket_votes'].get) == 'Y:030'
    return {'date':'2003-09-07','office':'Provincial governor and vice governor','voting_system':'ley_de_lemas',
            'elected_ticket':winner,'lemas':LEMAS,'tickets':groups,'province':province,
            'departments':{k:{**summarize(v),'source_sections':sorted(sections[k])} for k,v in sorted(areas.items())},
            'sources':{k:{'url':BASE+k,'sha256':digest} for k,digest in HASHES.items()},
            'law':LAW,'law_amendment':AMENDMENT,'yearbook':YEARBOOK,'registered_province':None}


if __name__ == '__main__':
    print(json.dumps(verified(Path(sys.argv[1])), ensure_ascii=False, sort_keys=True, separators=(',', ':')))
