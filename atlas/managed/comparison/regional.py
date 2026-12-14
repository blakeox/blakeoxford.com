"""Static national same-stage comparisons and coverage limits."""
from collections import Counter
from collections.abc import Sequence
from datetime import date
from html import escape
import json
import math
from pathlib import Path
from shutil import copyfile
from typing import Literal, NotRequired, TypedDict, TypeGuard

from countries import href_map, pres_key, valid_url

CODEBOOK = 'https://ppeg.wzb.eu/www/codebook_ppeg_pres_2025v1.pdf'
PPEG = 'https://doi.org/10.7910/DVN/5OAH7P'
ECU_2023 = 'https://www.cancilleria.gob.ec/wp-content/uploads/sites/119/2024/01/PLE-CNE-1-31-10-2023.pdf#page=6'
ECU_2025 = 'https://esacc.corteconstitucional.gob.ec/storage/api/v1/10_DWL_FL/eyJjYXJwZXRhIjoicm8iLCJ1dWlkIjoiNGMzYWVjZmItZWVmMC00MDQwLTlmZGYtOGQ1ZWRjNGE2NGRjLnBkZiJ9'
ECU_2025_DETAIL = 'https://www.eeas.europa.eu/sites/default/files/2025/documents/Final%20Report%20EU%20EOM%20Ecuador%202025%20EN%20Total%20-%20Cover.pdf'
PER_2016 = 'https://portal.jne.gob.pe/portal_documentos/files/procesoselectorales/Informacion%20Electoral/Elecciones%20Generales%202016/AcuerdosResoluciones/RES%201011-2016-JNE.pdf#page=2'
PER_2021 = 'https://portal.jne.gob.pe/portal_documentos/files/34f6d6f6-bc29-412c-bf32-955e41a7d81b.pdf'
BOL_2019 = 'https://web.oep.org.bo/wp-content/uploads/2020/01/LEY_1266.pdf'
GTM_1990 = 'https://www.tse.org.gt/comunicacion/memorias-electorales'
ASSETS = '<link rel="stylesheet" href="/regional-compare-v1.css">'
STAGES = {'first': 'First or only round', 'runoff': 'Runoff'}
SKIP = {'ARG', 'MEX'}
DENOMINATOR = 'Sum of candidate or ticket votes included in the reconciled national return, including any source-provided “Other” group. This is not the number of ballots cast or registered voters.'
UNAVAILABLE = {
    'BLZ': 'Belize elects its House of Representatives but does not hold a direct presidential election.',
    'CUB': 'The National Assembly elects Cuba’s president. Its reported votes are not a national popular presidential vote.',
    'GUY': 'Guyana’s presidency is determined through votes for National Assembly lists. Those list returns are not a separate presidential ballot.',
    'HTI': 'This Atlas has one indexed national presidential result for Haiti. A comparison requires at least two reconciled results from the same stage.',
    'SUR': 'Suriname’s president is elected indirectly. Its National Assembly results are not a direct presidential ballot.',
}
NOTES = {
    'PAN': 'The 2024 result uses the tribunal’s official candidate totals, including advance votes. Circuit groupings and the separate archive map may use different boundaries.',
    'CHL': 'First-round and runoff results use the election tribunal’s certified counts, including votes abroad. The 2021 first-round decision’s prose reports 7,082,345 valid votes, while its table and workbook reconcile to 7,028,345. Voting was voluntary in 2021 and compulsory within Chile in 2025. A first-round leader may not win the runoff.',
    'GTM': 'Guatemala’s 2023 comparison uses final TSE counts; candidate names are supplied by the EU observation mission. The archive map uses different counts. The EU report excludes 56,832 separately listed invalid votes from its first-round ballots-cast denominator; these comparisons use valid candidate votes and do not calculate turnout.',
    'PRY': 'The 2023 presidential comparison uses all 13 lists in the signed national count. Labels identify lists, as printed by the tribunal; blank and invalid ballots are excluded.',
    'URY': 'The 2024 first-round comparison uses official party totals, including votes cast only for a party; referendum-only ballots are excluded. The separate archive map omits Partido Avanzar Republicano.',
    'BRA': 'The 2022 first-round comparison uses the complete TSE candidate return. The separate archive map omits Léo Péricles; use the official source for complete totals.',
    'BOL': 'The October 2019 election was annulled under Law 1266 and is excluded from the comparable series.',
    'VEN': 'The comparisons reflect recorded tallies, not an assessment of electoral conditions or a substitute for disputed and unindexed later returns.',
    'NIC': 'The comparisons reflect recorded tallies, not an assessment of competition, participation, or whether parties were able to contest the ballot.',
    'HND': 'The 2025 declaration counted 18,820 of 19,167 voting records (98.18%); it is not a complete count. Shares are recalculated from the five published candidate totals; the declaration truncates its printed percentages. Comparisons do not resolve disputes over the conduct of elections.',
    'PER': 'The 2026 first round identifies political organizations rather than candidates; the JNE assigned votes for the excluded PTE-Perú ticket to invalid ballots. Its national and geographic counts include overseas votes. The runoff is a separate contest.',
    'CRI': 'The 2022 first-round return identifies parties rather than candidates; 2026 identifies candidates. The 2022 first round led to a runoff; in 2026 Pueblo Soberano exceeded the 40% threshold. Both counts include votes abroad.',
    'ECU': 'The 2023 first round uses the CNE proclamation; its embedded report is labeled preliminary. The 2025 first round uses the EU mission’s complete candidate table, corroborated by the CNE’s top-two proclamation and a CNE-sourced academic table. The EU report lists a turnout total 4,078 higher than that table; these comparisons sum candidate votes and do not calculate turnout. Ecuador’s 2023 runoff was a snap election. Both runoffs featured the same two leading candidates, but Daniel Noboa’s 2023 electoral alliance and 2025 ticket are not identical party labels.',
}


class Source(TypedDict):
    label: str
    url: str
    type: str


class Candidate(TypedDict):
    candidate: str
    party: str
    votes: int
    share_pct: float


class NationalBallot(TypedDict):
    country: str
    date: str
    stage: Literal['first', 'runoff']
    candidate_vote_denominator: int
    source: Source
    candidates: list[Candidate]
    map_href: NotRequired[str]
    additional_sources: NotRequired[list[Source]]


def iso_day(value: object) -> TypeGuard[str]:
    if not isinstance(value, str):
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def ballot(code: str, when: object, stage: Literal['first', 'runoff'],
           rows: Sequence[tuple[str, str | None, float, int]], label: str, url: object,
           source_type: str, href: str | None = None,
           extra_sources: Sequence[Source] = ()) -> NationalBallot | None:
    source_url = valid_url(url)
    if not iso_day(when) or source_url is None or len(rows) < 2:
        return None
    # Refuse incomplete candidate lists or incompatible shares; never infer missing votes or turnout.
    if any(len(row) != 4 or not isinstance(row[0], str) or not row[0].strip()
           or type(row[3]) is not int or row[3] < 0
           or type(row[2]) not in (float, int) or not math.isfinite(row[2])
           or not 0 <= row[2] <= 100 for row in rows):
        return None
    total = sum(row[3] for row in rows)
    if not total or abs(sum(row[2] for row in rows) - 100) > .1:
        return None
    # Reported shares may be rounded to two decimal places. A larger
    # discrepancy indicates that the listed candidates are not a safe
    # denominator, even if their reported shares nearly add up to 100%.
    if any(abs(row[2] - 100 * row[3] / total) > .0051 for row in rows):
        return None
    candidates: list[Candidate] = [{'candidate': name.strip(), 'party': party.strip() if isinstance(party, str) else '',
                   'votes': votes, 'share_pct': round(100 * votes / total, 6)}
                  for name, party, _, votes in sorted(rows, key=lambda row: -row[3])]
    result: NationalBallot = {
        'country': code, 'date': when, 'stage': stage, 'candidate_vote_denominator': total,
        'source': {'label': label, 'url': source_url, 'type': source_type}, 'candidates': candidates,
    }
    if href:
        result['map_href'] = href.replace('&amp;', '&')
    if extra_sources:
        result['additional_sources'] = list(extra_sources)
    return result


def bolivia_2025_ballots():
    """Complete official first-round and runoff presidential totals."""
    from bolivia_runoff import load_bolivia, NATIONAL
    data = load_bolivia()
    first = [(name, party, round(100 * votes / 5356534, 3), votes) for name, party, votes in data['first_candidates']]
    runoff_names = [(data['first_candidates'][0][0], data['first_candidates'][0][1], NATIONAL[0]), (data['first_candidates'][1][0], data['first_candidates'][1][1], NATIONAL[1])]
    runoff = [(name, party, round(100 * votes / NATIONAL[2], 3), votes) for name, party, votes in runoff_names]
    results = [ballot('BOL', '2025-08-17', 'first', first, 'Bolivia electoral tribunal', data['first_source'], 'official_proclamation'),
               ballot('BOL', '2025-10-19', 'runoff', runoff, 'Bolivia electoral tribunal', data['runoff_source'], 'official_proclamation')]
    if not all(results):
        raise ValueError('Bolivia official results failed comparison validation')
    return results


def honduras_2025_ballot():
    """Declared candidate totals, explicitly limited to the records counted."""
    candidates = [('Nasry Juan Asfura Zablah', 'Partido Nacional de Honduras', 1479822),
                  ('Salvador Alejandro César Nasralla Salum', 'Partido Liberal de Honduras', 1452796),
                  ('Rixi Ramona Moncada Godoy', 'Partido Libertad y Refundación', 705428),
                  ('Jorge Nelson Ávila Gutiérrez', 'Partido Innovación y Unidad Social Demócrata', 29988),
                  ('Mario Enrique Rivera Callejas', 'Partido Demócrata Cristiano de Honduras', 6442)]
    total = sum(votes for _, _, votes in candidates)
    rows = [(name, party, round(100 * votes / total, 3), votes) for name, party, votes in candidates]
    result = ballot('HND', '2025-11-30', 'first', rows, 'Honduras CNE declaration',
                    'https://www.tsc.gob.hn/web/leyes/Certificacion-3014-2025.pdf', 'official_proclamation',
                    extra_sources=({'label': 'EU election observation report',
                        'url': 'https://www.eeas.europa.eu/sites/default/files/2026/documents/EU%20EOM%20HND%202025%20FR%20-%20EN.pdf'},))
    if not result or total != 3674476:
        raise ValueError('Honduras declared candidate totals failed validation')
    result['count_status'] = 'Declared from 18,820 of 19,167 voting records (98.18%); incomplete count'
    return result


def panama_2024_ballot():
    """The signed proclamation and tribunal tables reconcile to candidate totals."""
    from panama_presidential import load_data
    data = load_data()
    rows = [(name, '', round(100 * votes / data['national']['valid'], 3), votes)
            for name, votes in zip(data['candidates'], data['national']['votes'], strict=True)]
    item = ballot('PAN', data['date'], 'first', rows, 'Panama electoral tribunal', data['pdf'],
                  'election_authority', extra_sources=({'label': 'National proclamation',
                  'url': 'https://jnepanama.com/wp-content/uploads/2024/05/Acta-de-Proclamacion-del-Presidente.pdf'},))
    if not item:
        raise ValueError('Panama presidential return failed comparison validation')
    return item


def chile_ballots():
    """Certified first rounds and independently indexed runoff totals."""
    from chile_first_rounds import load_data
    first = []
    for cycle in load_data()['cycles']:
        count = len(cycle['names'])
        total = cycle['national'][count+2]
        candidates = [(name, '', round(100 * votes / total, 3), votes)
                      for name, votes in zip(cycle['names'], cycle['national'][:count], strict=True)]
        item = ballot('CHL', cycle['date'], 'first', candidates, 'Chile election tribunal',
                      cycle['decision'], 'official_proclamation',
                      extra_sources=({'label': 'Official regional workbook', 'url': cycle['source']},))
        if not item:
            raise ValueError('Chile first-round return failed comparison validation')
        first.append(item)
    data = json.loads((Path(__file__).parent.parent / 'chile-runoffs.json').read_text(encoding='utf-8'))
    expected = {'2021-12-19': (4621231, 3650662), '2025-12-14': (5222558, 7263236)}
    runoff = []
    for cycle in data['cycles']:
        other, kast, null, blank, cast, registered = cycle['areas']['national']['totals']
        if ((other, kast) != expected.get(cycle['date']) or other + kast + null + blank != cast or cast > registered):
            raise ValueError('Chile runoff national totals do not reconcile')
        total = other + kast
        rows = [(cycle['opponent'], '', round(100 * other / total, 3), other),
                ('José Antonio Kast', '', round(100 * kast / total, 3), kast)]
        item = ballot('CHL', cycle['date'], 'runoff', rows, 'Chile election tribunal', cycle['source'],
                      'official_proclamation', href='/countries/chl/runoffs')
        if not item:
            raise ValueError('Chile runoff return failed comparison validation')
        runoff.append(item)
    if len(runoff) != 2 or {r['date'] for r in runoff} != set(expected):
        raise ValueError('Missing Chile runoff')
    return first, runoff


def ecuador_first_rounds():
    """Use complete first-round candidate tables with their source limitations."""
    data = json.loads((Path(__file__).parent / 'sources' / 'ecuador-2023-2025-first.json').read_text(encoding='utf-8'))
    elections = data['elections']
    expected = [('2023-08-20', 8, 9864640), ('2025-02-09', 16, 10251189)]
    if data['country'] != 'ECU' or len(elections) != len(expected):
        raise ValueError('Invalid Ecuador first-round supplements')
    results = []
    for election, (date, count, total) in zip(elections, expected):
        candidates = election['candidates']
        if (election['date'] != date or election['candidate_votes'] != total or len(candidates) != count
                or len({row['name'] for row in candidates}) != count
                or any(type(row['votes']) is not int or row['votes'] <= 0 for row in candidates)
                or sum(row['votes'] for row in candidates) != total):
            raise ValueError('Invalid Ecuador first-round candidate totals')
        extra = ()
        if date == '2025-02-09':
            extra = ({'label': 'CNE proclamation of top-two totals', 'url': election['proclamation']},
                     {'label': 'CNE-sourced academic results table', 'url': election['corroborating_table']})
            if any(not valid_url(source['url']) for source in extra):
                raise ValueError('Invalid Ecuador supporting source')
        rows = [(row['name'], '', row['reported_share'], row['votes']) for row in candidates]
        result = ballot('ECU', date, 'first', rows, election['source_label'], election['source'],
                        election['source_type'], extra_sources=extra)
        if not result:
            raise ValueError('Ecuador first-round return failed comparison validation')
        results.append(result)
    return results


def ecuador_ballots():
    inputs = [
        ('2023-10-15', ECU_2023, 'CNE 2023 definitive proclamation, annex',
         [('Daniel Noboa', 'ADN (PID–MOVER alliance)', 51.83, 5251695),
          ('Luisa González', 'Revolución Ciudadana', 48.17, 4880531)], ()),
        ('2025-04-13', ECU_2025, 'CNE 2025 definitive proclamation, official gazette',
         [('Daniel Noboa', 'Acción Democrática Nacional', 55.63, 5870618),
          ('Luisa González', 'Revolución Ciudadana', 44.37, 4683260)],
         ({'label': 'EU Election Observation Mission final report, national count', 'url': ECU_2025_DETAIL},)),
    ]
    ballots = [ballot('ECU', when, 'runoff', candidates, label, url, 'official_proclamation',
                      extra_sources=extra)
               for when, url, label, candidates, extra in inputs]
    assert all(ballots)
    return ballots


def peru_ballots():
    inputs = [
        ('2016-06-05', PER_2016, 'JNE definitive proclamation 1011-2016',
         [('Pedro Pablo Kuczynski', 'Peruanos por el Kambio', 50.120, 8596937),
          ('Keiko Fujimori', 'Fuerza Popular', 49.880, 8555880)]),
        ('2021-06-06', PER_2021, 'JNE definitive proclamation 0750-2021',
         [('Pedro Castillo', 'Perú Libre', 50.126, 8836380),
          ('Keiko Fujimori', 'Fuerza Popular', 49.874, 8792117)]),
    ]
    ballots = [ballot('PER', when, 'runoff', candidates, label, url, 'official_proclamation')
               for when, url, label, candidates in inputs]
    assert all(ballots)
    return ballots


def peru_2026_ballots():
    from peru_2026 import load_peru_2026, RUNOFF_SOURCE
    d = load_peru_2026()
    total = sum(d['national'])
    rows = [(name, '', round(100 * votes / total, 3), votes)
            for name, votes in zip(d['parties'], d['national'], strict=True)]
    first = ballot('PER', d['date'], 'first', rows, 'JNE signed first-round proclamation', d['source'],
                   'official_proclamation')
    runoff = ballot('PER', '2026-06-07', 'runoff',
                    [('Keiko Fujimori', 'Fuerza Popular', 50.135, 9223396),
                     ('Roberto Sánchez', 'Juntos por el Perú', 49.865, 9173755)],
                    'JNE Resolution 1625-2026', RUNOFF_SOURCE, 'official_proclamation')
    if not first or not runoff:
        raise ValueError('Peru 2026 returns failed validation')
    first['detail_href'] = '/countries/per/presidential-2026'
    runoff['detail_href'] = '/countries/per/presidential-2026#runoff'
    return first, runoff



def brazil_2022_ballot():
    """Use TSE's complete national return; leave the incomplete archive untouched."""
    path = Path(__file__).parent / 'sources' / 'brazil-2022-first.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    candidates = data['candidates']
    total = data['valid_votes']
    if (data['country'] != 'BRA' or data['date'] != '2022-10-02' or data['stage'] != 'first'
            or type(total) is not int or total != 118229719 or len(candidates) != 11
            or len({r['number'] for r in candidates}) != 11
            or any(type(r['votes']) is not int or r['votes'] <= 0 for r in candidates)
            or sum(r['votes'] for r in candidates) != total):
        raise ValueError('Invalid Brazil 2022 official candidate supplement')
    rows = [(r['name'], r['party'], round(100 * r['votes'] / total, 3), r['votes']) for r in candidates]
    result = ballot('BRA', data['date'], data['stage'], rows, 'Brazil TSE', data['source'], 'election_authority')
    if not result:
        raise ValueError('Brazil 2022 official return failed comparison validation')
    return result



def brazil_2026_ballots():
    from brazil_2026 import ROUTE, load_data
    result = []
    for item, stage, anchor in zip(load_data()['rounds'], ('first', 'runoff'), ('first-round', 'runoff'), strict=True):
        rows = [(r['name'], r['party'], round(100 * r['votes'] / item['valid_votes'], 3), r['votes']) for r in item['rows']]
        record = ballot('BRA', item['date'], stage, rows, 'Brazil TSE', item['source'], 'election_authority')
        if not record:
            raise ValueError('Brazil 2026 official return failed comparison validation')
        record['detail_href'] = f'{ROUTE}#{anchor}'
        record['detail_scope'] = 'national'
        result.append(record)
    return result


def guatemala_2023_ballots():
    """Pair the TSE's complete first-round lists with EU candidate identities."""
    data = json.loads((Path(__file__).parent / 'sources' / 'guatemala-2023-first.json').read_text(encoding='utf-8'))
    candidates = data['candidates']
    total = data['valid_votes']
    if (data['country'] != 'GTM' or data['date'] != '2023-06-25' or data['stage'] != 'first'
            or type(total) is not int or total != 4212460 or len(candidates) != 22
            or len({row['name'] for row in candidates}) != 22
            or any(not row['name'].strip() or not row['party'].strip()
                   or type(row['votes']) is not int or row['votes'] <= 0 for row in candidates)
            or sum(row['votes'] for row in candidates) != total or not valid_url(data['candidate_source'])):
        raise ValueError('Invalid Guatemala 2023 first-round supplement')
    rows = [(row['name'], row['party'], round(100 * row['votes'] / total, 3), row['votes']) for row in candidates]
    first = ballot('GTM', data['date'], 'first', rows, 'Guatemala TSE final declaration', data['source'],
                   'official_proclamation', extra_sources=({'label': 'EU mission candidate names and ballot accounting',
                                                           'url': data['candidate_source']},))
    runoff_source = 'https://www.tse.org.gt/images/Acuerdos2023/1659-2023.pdf#page=2'
    runoff = ballot('GTM', '2023-08-20', 'runoff',
                    [('César Bernardo Arévalo', 'Movimiento Semilla', 60.91, 2442718),
                     ('Sandra Torres', 'UNE', 39.09, 1567664)],
                    'EU mission final runoff table', data['candidate_source'].replace('#page=98', '#page=99'), 'observation_report',
                    extra_sources=({'label': 'TSE declaration of winning ticket and votes', 'url': runoff_source},))
    if not first or not runoff:
        raise ValueError('Guatemala 2023 return failed comparison validation')
    return first, runoff


def paraguay_2023_ballot():
    """Use every list in the signed national presidential return."""
    data = json.loads((Path(__file__).parent / 'sources' / 'paraguay-2023-first.json').read_text(encoding='utf-8'))
    lists = data['lists']
    total = data['valid_list_votes']
    if (data['country'] != 'PRY' or data['date'] != '2023-04-30' or data['stage'] != 'first'
            or type(total) is not int or total != 2939087 or len(lists) != 13
            or len({row['number'] for row in lists}) != 13
            or any(type(row['votes']) is not int or row['votes'] <= 0 for row in lists)
            or sum(row['votes'] for row in lists) != total
            or data['blank'] != 68288 or data['invalid'] != 13694
            or data['ballots_cast'] != total + data['blank'] + data['invalid']):
        raise ValueError('Invalid Paraguay 2023 official list supplement')
    rows = [(row['name'], '', round(100 * row['votes'] / total, 3), row['votes']) for row in lists]
    result = ballot('PRY', data['date'], data['stage'], rows, 'Paraguay TSJE definitive count',
                    data['source'], 'official_proclamation')
    if not result:
        raise ValueError('Paraguay 2023 official return failed comparison validation')
    return result


def uruguay_2024_ballot():
    """Use the complete official national party totals for the presidential tickets."""
    path = Path(__file__).parent / 'sources' / 'uruguay-2024-first.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    candidates = data['candidates']
    total = data['valid_party_votes']
    if (data['country'] != 'URY' or data['date'] != '2024-10-27' or data['stage'] != 'first'
            or type(total) is not int or total != 2324147 or len(candidates) != 11
            or len({r['party'] for r in candidates}) != 11 or len({r['candidate'] for r in candidates}) != 11
            or any(type(r['votes']) is not int or r['votes'] <= 0 for r in candidates)
            or sum(r['votes'] for r in candidates) != total):
        raise ValueError('Invalid Uruguay 2024 official party supplement')
    rows = [(r['candidate'], r['party'], round(100 * r['votes'] / total, 3), r['votes']) for r in candidates]
    extra = ({'label': 'Electoral court final party totals', 'url': data['court_return']},
             {'label': 'Official presidential candidate record', 'url': data['candidate_source']})
    if any(not valid_url(source['url']) for source in extra):
        raise ValueError('Invalid Uruguay 2024 supporting source')
    result = ballot('URY', data['date'], data['stage'], rows, 'Uruguay INE / Electoral Court', data['source'],
                    'official_statistics', extra_sources=extra)
    if not result:
        raise ValueError('Uruguay 2024 official return failed comparison validation')
    return result


def structure_comparison(code, country):
    groups = {round_name: [] for round_name in STAGES}
    for record in country['pres']:
        if code == 'BOL' and record.get('date') == '2019-10-20':
            continue
        label = record.get('src')
        url = (PPEG if label == 'PPEG' else valid_url(record.get('url'))
               if label == 'Dominican Republic JCE' else None)
        if not url:
            continue
        for stage, date_field, vote_field in [('first', 'date', 'first'), ('runoff', 'runDate', 'run')]:
            when = record.get(date_field)
            if code == 'PER' and stage == 'runoff' and when in {'2016-06-09', '2016-06-05', '2021-06-06'}:
                continue
            extra = ()
            if code == 'GTM' and stage == 'first' and when in {'1990-11-16', '1990-11-11'}:
                when = '1990-11-11'
                extra = ({'label': 'Guatemala TSE electoral memory (polling date)', 'url': GTM_1990},)
            if stage == 'runoff' and when == record.get('date'):
                continue
            item = ballot(code, when, stage, record.get(vote_field, []), label, url,
                          'research_archive' if label == 'PPEG' else 'election_authority',
                          href_map(code, 'pres', pres_key(record), '#details'), extra)
            if item:
                groups[stage].append(item)
    if code == 'CHL':
        first, runoff = chile_ballots()
        for stage, records in (('first', first), ('runoff', runoff)):
            dates = {r['date'] for r in records}
            groups[stage] = [r for r in groups[stage] if r['date'] not in dates] + records
    if code == 'HND' and not any(r.get('date', '') > '2025-11-30' for r in country['pres']):
        groups['first'] = [r for r in groups['first'] if r['date'] != '2025-11-30'] + [honduras_2025_ballot()]
    if code == 'BOL' and any(r.get('date') == '2025-08-17' for r in country['pres']):
        first, runoff = bolivia_2025_ballots()
        groups['first'] = [r for r in groups['first'] if r['date'] != first['date']] + [first]
        groups['runoff'] = [r for r in groups['runoff'] if r['date'] != runoff['date']] + [runoff]
    if code == 'PAN' and any(r.get('date') == '2024-05-05' for r in country['pres']):
        groups['first'] = [r for r in groups['first'] if r['date'] != '2024-05-05'] + [panama_2024_ballot()]
    if code == 'BRA' and any(r.get('date') == '2022-10-02' for r in country['pres']):
        # The archive omits one candidate; use the complete TSE return for this stage.
        groups['first'] = [r for r in groups['first'] if r['date'] != '2022-10-02']
        groups['first'].append(brazil_2022_ballot())
    if code == 'BRA':
        for item in brazil_2026_ballots():
            groups[item['stage']] = [r for r in groups[item['stage']] if r['date'] != item['date']] + [item]
    if code == 'URY' and any(r.get('date') == '2024-10-27' for r in country['pres']):
        # The archive omits one party; use complete official party totals for this stage.
        groups['first'] = [r for r in groups['first'] if r['date'] != '2024-10-27']
        groups['first'].append(uruguay_2024_ballot())
    if code == 'PRY' and any(r.get('date') == '2023-04-30' for r in country['pres']):
        groups['first'] = [r for r in groups['first'] if r['date'] != '2023-04-30']
        groups['first'].append(paraguay_2023_ballot())
    if code == 'GTM' and any(r.get('date') == '2023-06-25' for r in country['pres']):
        first, runoff = guatemala_2023_ballots()
        groups['first'] = [r for r in groups['first'] if r['date'] != first['date']] + [first]
        groups['runoff'] = [r for r in groups['runoff'] if r['date'] != runoff['date']] + [runoff]
    if code == 'ECU':
        official_first = ecuador_first_rounds()
        official_dates = {row['date'] for row in official_first}
        groups['first'] = [row for row in groups['first'] if row['date'] not in official_dates]
        groups['first'].extend(official_first)
        groups['runoff'].extend(ecuador_ballots())
    if code == 'PER':
        groups['runoff'].extend(peru_ballots())
        first, runoff = peru_2026_ballots()
        groups['first'] = [r for r in groups['first'] if r['date'] != first['date']] + [first]
        groups['runoff'] = [r for r in groups['runoff'] if r['date'] != runoff['date']] + [runoff]
    if code == 'CRI':
        from costa_rica_2022 import load_costa_rica_2022
        from costa_rica_2026 import load_costa_rica_2026
        import unicodedata
        old = load_costa_rica_2022()
        if any(r.get('date') == old['date'] for r in country['pres']):
            total = old['national']['valid']
            rows = [(name, '', round(100 * votes / total, 3), votes)
                    for name, votes in zip(old['parties'], old['national']['votes'], strict=True)]
            item = ballot('CRI', old['date'], 'first', rows, 'Costa Rica TSE vote report', old['report'], 'election_authority')
            if not item:
                raise ValueError('Costa Rica 2022 return failed comparison validation')
            item['detail_href'] = '/countries/cri/presidential-2022'
            groups['first'] = [r for r in groups['first'] if r['date'] != old['date']] + [item]
        records = [r for r in country['pres'] if r.get('date') == '2026-02-01' and r.get('src') == 'Costa Rica TSE, definitive scrutiny']
        if len(records) == 1:
            current = load_costa_rica_2026()
            normalize = lambda s: ''.join(c for c in unicodedata.normalize('NFKD', s.casefold()) if not unicodedata.combining(c))
            official = {normalize(name): votes for name, votes in zip(current['parties'], current['national']['votes'], strict=True)}
            record = records[0]
            if {normalize(row[1]): row[3] for row in record['first']} != official or len(record['first']) != len(official):
                raise ValueError('Costa Rica 2026 candidates do not match certified party totals')
            item = ballot('CRI', record['date'], 'first', record['first'], record['src'], record['url'], 'election_authority')
            if not item:
                raise ValueError('Costa Rica 2026 return failed comparison validation')
            item['detail_href'] = '/countries/cri/presidential-2026'
            groups['first'] = [r for r in groups['first'] if r['date'] != record['date']] + [item]
    pairs = []
    included = {}
    for stage, selected in groups.items():
        occurrences = Counter(row['date'] for row in selected)
        unique = sorted((row for row in selected if occurrences[row['date']] == 1),
                        key=lambda row: row['date'])
        if len(unique) < 2:
            continue
        included[stage] = unique
        for older, newer in zip(unique, unique[1:]):
            margin = lambda row: row['candidates'][0]['share_pct'] - row['candidates'][1]['share_pct']
            pairs.append({'stage': stage, 'older': older['date'], 'newer': newer['date'],
                          'leader_margin_change_pp': round(margin(newer) - margin(older), 4)})
    pairs.sort(key=lambda x: (x['newer'], x['older']), reverse=True)
    return {'name': country['name'], 'country': code, 'scope': 'national_presidential_returns',
            'status': 'available' if pairs else 'not_comparable', 'pair_count': len(pairs),
            'reason': None if pairs else UNAVAILABLE.get(code, 'The Atlas does not yet have two methodologically compatible national returns from the same stage.'),
            'denominator_note': DENOMINATOR, 'ballots': included, 'pairs': pairs,
            'note': NOTES.get(code),
            **({'context_sources': [{'label': 'Law 1266, Órgano Electoral Plurinacional', 'url': BOL_2019}]} if code == 'BOL' else {})}


def source_link(source):
    return f'<a href="{escape(source["url"], quote=True)}">{escape(source["label"])}</a>'


def fmt_delta(value):
    return f'{0.0 if abs(value) < .005 else value:+.2f} pp'


def ballot_html(row):
    leader = row['candidates'][0]
    second = row['candidates'][1]
    margin = leader['share_pct'] - second['share_pct']
    links = [source_link(row['source'])]
    links.extend(source_link(source) for source in row.get('additional_sources', []))
    if row.get('map_href'):
        links.append(f'<a href="{escape(row["map_href"], quote=True)}">Open archive result</a>')
    if row.get('detail_href'):
        if row.get('detail_scope') == 'national':
            label = 'View national runoff results' if row['stage'] == 'runoff' else 'View national first-round results'
        else:
            label = 'Explore runoff areas' if row['stage'] == 'runoff' else 'Explore first-round areas'
        links.append(f'<a href="{escape(row["detail_href"], quote=True)}">{label}</a>')
    when = row['date']
    status = f'<p>{escape(row["count_status"])}</p>' if row.get('count_status') else ''
    return f'''<div class="rc-ballot">
<h3><time datetime="{when}">{date.fromisoformat(when):%d %b %Y}</time></h3>
{status}
<p><strong>{escape(leader['candidate'])}</strong> <span>{leader['share_pct']:.2f}%</span><br>{escape(leader['party'])}</p>
<p>Second: {escape(second['candidate'])} ({second['share_pct']:.2f}%)</p>
<p>Lead over second: {margin:.2f} pp · Candidate votes: {row['candidate_vote_denominator']:,}</p>
<p class="rc-source">{' · '.join(links)}</p></div>'''


def page_body(data, country_views):
    code = data['country']
    name = escape(data['name'])
    slug = code.lower()
    views = country_views(code, data['name'], 'compare') if country_views else ''
    note = f'<p>{escape(data["note"])}</p>' if data.get('note') else ''
    top = f'''<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/countries">Countries</a>
<a href="/countries/{slug}">{name}</a><span aria-current="page">Compare</span></nav>
<header><p class="eyebrow">National presidential returns</p><h1>Compare elections in {name}</h1>
<p class="sub">Compare the lead, top tickets, and candidate votes in national results from the same stage.</p></header>{views}'''
    note += ''.join(f'<p>{source_link(source)}</p>' for source in data.get('context_sources', []))
    if data['status'] == 'not_comparable':
        chamber_link = ''
        if data.get('legislative_comparison_href'):
            chamber_link = f'<p><a href="{escape(data["legislative_comparison_href"], quote=True)}">Compare legislative seats instead</a></p>'
        return top + f'''<section class="panel rc-panel"><h2>No presidential comparison available</h2>
<p>{escape(data['reason'])}</p>{chamber_link}<p><a href="/timelines/{slug}">Election timeline</a> ·
<a href="/timelines/{slug}/congress">Congressional elections</a> · <a href="/compare/{slug}.json">Coverage JSON</a></p></section>'''
    sections = []
    for stage, label in STAGES.items():
        rows = data['ballots'].get(stage)
        if not rows:
            continue
        by_date = {row['date']: row for row in rows}
        links = []
        for pair in (x for x in data['pairs'] if x['stage'] == stage):
            old, new = by_date[pair['older']], by_date[pair['newer']]
            desc = f"{old['date'][:4]} vs. {new['date'][:4]}"
            controls = ' open' if not links else ''
            links.append(f'''<details class="panel rc-panel"{controls}>
<summary>{desc} · Change in lead: {fmt_delta(pair['leader_margin_change_pp'])}</summary>
<div class="rc-pair">{ballot_html(old)}{ballot_html(new)}</div></details>''')
        sections.append(f'<section class="rc-stage" aria-labelledby="rc-{stage}"><h2 id="rc-{stage}">{label}</h2>{"".join(links)}</section>')
    return top + f'''{note}{''.join(sections)}
<section class="panel rc-panel" aria-labelledby="rc-method"><h2 id="rc-method">Sources and method</h2>
<p>{DENOMINATOR} Turnout is not calculated on this page. Stages are kept separate, and each pair is adjacent among compatible records of that stage, not necessarily adjacent among all elections held. A first-round leader may not be the eventual president.</p>
<p>Change in lead is the newer top-two margin minus the older margin. It does not track the same party, coalition or individual, and does not measure individual changes in voter choice. Boundary-level changes are not inferred.</p>
<p>For most countries, the inputs are the Atlas’s transcription of the <a href="{PPEG}">PPEG election archive</a>, not separately certified results. See the <a href="{CODEBOOK}">PPEG codebook</a> for the archival method and underlying source hierarchy. Candidate shares are recomputed only when all supplied counts and shares reconcile.</p>
<p><a href="/compare/{slug}.json">Download comparison data (JSON)</a></p></section>'''


def build_regional_comparisons(target, overlay, page_shell, country_views=None, view_assets='', *, chamber_peers=()):
    target = Path(target)
    votes = json.loads((Path(overlay) / 'regional-votes.json').read_text(encoding='utf-8'))
    output = target / 'compare'
    output.mkdir(exist_ok=True)
    for code, country in votes.items():
        if code in SKIP:
            continue
        slug = code.lower()
        data = structure_comparison(code, country)
        if slug in chamber_peers:
            data['legislative_comparison_href'] = f'/compare/{slug}/congress'
        path = f'/compare/{slug}'
        page = page_shell(f'Compare elections in {data["name"]} · Election Atlas',
                          f'Same-stage national presidential comparisons for {data["name"]}.',
                          path, page_body(data, country_views), ASSETS + view_assets)
        (output / f'{slug}.html').write_text(page, encoding='utf-8')
        (output / f'{slug}.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n',
                                             encoding='utf-8')
    copyfile(Path(__file__).with_name('regional-compare-v1.css'), target / 'regional-compare-v1.css')
