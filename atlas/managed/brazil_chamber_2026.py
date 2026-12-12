"""Build the 2026 federal Chamber archive from TSE returns and the Amapá totalization."""
from collections import Counter
import csv
import hashlib
from html import escape
import json
from pathlib import Path
import re

from brazil_2026_states import AREAS

ROUTE = '/countries/bra/chamber-2026'
DATE = '2026-10-04'
DATA = Path(__file__).with_name('brazil-chamber-2026.json')
TSE = 'https://dadosabertos.tse.jus.br/pt_BR/dataset/resultados-2026'
ROSTER = ('https://www.camara.leg.br/internet/agencia/infograficos-html5/'
          'eleicoes2026/deputados-eleitos-estado.html')
AP_REPORT = ('https://cdn.tse.jus.br/estatistica/sead/odsele/relatorio_resultado_totalizacao/'
             'Relatorio_Resultado_Totalizacao_2026_AP.zip')
AP_SHA = '6389c901fe52bda337d1663f014efb278b9b45448fe2bec4c2fca73a25bbd2c3'
DOMESTIC = tuple(a.upper() for a in AREAS if a != 'zz')
FIELDS = dict(cast='tv', valid='vv', nominal='vnom', list_votes='vl', blank='vb',
              null='tvn', annulled='van', annulled_under_review='vansj')
VOTES = {'Válido': 'valid', 'Válido (legenda)': 'counted_as_list',
         'Anulado': 'annulled', 'Anulado sub judice': 'annulled_under_review'}
RESULTS = {'Eleito por QP': 'quotient', 'Eleito por média': 'average', 'Suplente': 'alternate',
           'Não eleito': 'not_elected', '': 'not_stated'}
ELECTED = {'quotient', 'average'}


def source(area):
    a = area.lower()
    return f'https://resultados.tse.jus.br/oficial/ele2026/6259/dados/{a}/{a}-c0006-e006259-u.json'


def extract(raw_dir, ap_winners):
    areas = []
    for area in DOMESTIC:
        url = source(area)
        raw = (raw_dir / url.rsplit('/', 1)[-1]).read_bytes()
        d = json.loads(raw)
        office, = d['carg']
        flags = ('p', 'n') if area == 'AP' else ('f', 's')
        if (d['cdabr'].upper(), d['tpabr'], d['ele'], d['t'], d['f'], d['s']['pst'],
                office['cd'], d['v']['vsan'], (d['and'], d['tf'])) != (
                area, 'uf', '6259', '1', 'o', '100,00', '6', '0', flags):
            raise ValueError(f'Unexpected Chamber snapshot: {area}')
        candidates, parties, seen_ap = [], [], set()
        for group in office['agr']:
            federation = group['com'] if group['tp'] == 'f' else ''
            for p in group['par']:
                parties.append(dict(party=p['sg'], federation=federation, list_votes=int(p['tvtl']), all_list_votes=int(p['tval'])))
                for c in p['cand']:
                    cid = c['sqcand']
                    status = RESULTS[c['st']]
                    rank_source = 'ea20'
                    if area == 'AP':
                        rank_source = ''
                        status = 'not_stated'
                        if cid in ap_winners:
                            r = ap_winners[cid]
                            if (r['number'], r['party'], r['votes']) != (c['n'], p['sg'], int(c['vap'])):
                                raise ValueError(f'Amapá report does not match EA20 candidate {cid}')
                            status = RESULTS[r['status']]
                            rank_source = 'sistot'
                            seen_ap.add(cid)
                    candidates.append(dict(candidate_id=cid, number=c['n'], candidate=c['nmu'],
                        party=p['sg'], federation=federation, votes=int(c['vap']),
                        vote_status=VOTES[c['dvt']], result=status, result_source=rank_source))
        if area == 'AP' and seen_ap != set(ap_winners):
            raise ValueError('Amapá report roster not matched')
        areas.append(dict(area=area, seats=int(office['nv']), source=url,
            sha256=hashlib.sha256(raw).hexdigest(), ea20_status='reprocessing' if area == 'AP' else 'final',
            ballot_source=url, seat_source=AP_REPORT if area == 'AP' else url,
            registered=int(d['e']['esa']), abstained=int(d['e']['a']),
            **{k: int(d['v'][v]) for k, v in FIELDS.items()}, parties=parties,
            candidates=sorted(candidates, key=lambda c: (c['result'] not in ELECTED, -c['votes'], c['candidate_id']))))
    return {'areas': areas}


def validate(raw):
    areas = raw['areas']
    if tuple(a['area'] for a in areas) != DOMESTIC:
        raise ValueError('Incorrect Chamber geographic roster')
    party_seats, federation_seats = Counter(), Counter()
    for a in areas:
        area = a['area']
        candidates = a['candidates']
        winners = [r for r in candidates if r['result'] in ELECTED]
        members = {p['party']: p['federation'] for p in a['parties']}
        ap = area == 'AP'
        if (a['source'] != source(area) or a['ballot_source'] != a['source'] or
                a['seat_source'] != (AP_REPORT if ap else a['source']) or
                a['ea20_status'] != ('reprocessing' if ap else 'final') or
                not re.fullmatch(r'[0-9a-f]{64}', a['sha256']) or
                any(type(a[k]) is not int or a[k] < 0 for k in (*FIELDS, 'seats', 'registered', 'abstained')) or
                a['cast'] + a['abstained'] != a['registered'] or
                a['cast'] != sum(a[k] for k in ('valid', 'blank', 'null', 'annulled', 'annulled_under_review')) or
                a['valid'] != a['nominal'] + a['list_votes'] or
                sum(p['list_votes'] for p in a['parties']) != a['list_votes'] or
                len(members) != len(a['parties']) or len({r['candidate_id'] for r in candidates}) != len(candidates) or
                len(winners) != a['seats'] or not winners or
                any(type(r['votes']) is not int or r['votes'] < 0 or r['vote_status'] not in VOTES.values() or
                    r['result'] not in RESULTS.values() or members.get(r['party']) != r['federation'] or
                    r['result_source'] != (('sistot' if r['result'] in ELECTED else '') if ap else 'ea20') for r in candidates) or
                any(r['vote_status'] != 'valid' for r in winners) or
                any(r['result'] != 'not_stated' for r in candidates if ap and r['result'] not in ELECTED)):
            raise ValueError(f'Chamber totals or seat provenance do not reconcile: {area}')
        nominal = Counter()
        for row in candidates:
            nominal[row['vote_status']] += row['votes']
        # Aggregate annulled buckets also include rejected votes cast directly for a party list.
        rejected_list = {k: a[k] - nominal[k] for k in ('annulled', 'annulled_under_review')}
        expected_list = sum(p['all_list_votes'] for p in a['parties']) + nominal['counted_as_list']
        if (nominal['valid'] != a['nominal'] or min(rejected_list.values()) < 0 or
                expected_list != a['list_votes'] + sum(rejected_list.values())):
            raise ValueError(f'Chamber candidate and list totals do not reconcile: {area}')
        party_seats.update(r['party'] for r in winners)
        federation_seats.update(r['federation'] for r in winners if r['federation'])
    if sum(party_seats.values()) != 513:
        raise ValueError('Chamber seat count is not 513')
    return dict(country='BRA', office='federal_deputy', date=DATE, seats_elected=513,
                source_archive=TSE, source_roster=ROSTER,
                ap_report=dict(url=AP_REPORT, page=84, pdf_sha256=AP_SHA, report_date='2026-10-20'),
                totals={k: sum(a[k] for a in areas) for k in FIELDS},
                party_seats=dict(sorted(party_seats.items(), key=lambda p: (-p[1], p[0]))),
                federation_seats=dict(sorted(federation_seats.items(), key=lambda p: (-p[1], p[0]))),
                areas=[dict(a, name=AREAS[a['area'].lower()]) for a in areas])


def build_brazil_chamber(target, shell, nav, assets):
    data = validate(json.loads(DATA.read_text(encoding='utf-8')))
    root = target / ROUTE.lstrip('/')
    root.parent.mkdir(parents=True, exist_ok=True)
    summary, details = [], []
    for a in data['areas']:
        area, name = a['area'], escape(a['name'])
        summary.append(f'<tr><th scope="row"><a href="#state-{area}">{name}</a></th><td>{a["seats"]:,}</td>'
                       f'<td>{a["valid"]:,}</td><td>{a["nominal"]:,}</td><td>{a["list_votes"]:,}</td></tr>')
        rows = []
        for c in a['candidates']:
            if c['result'] not in ELECTED:
                continue
            method = {'quotient': 'Electoral quotient', 'average': 'Highest averages'}[c['result']]
            rows.append(f'<tr><th scope="row">{escape(c["candidate"])}</th><td>{escape(c["party"])}</td>'
                        f'<td>{escape(c["federation"]) or "None"}</td><td>{c["votes"]:,}</td><td>{method}</td></tr>')
        provenance = (f'<a href="{AP_REPORT}">Official TSE totalization report, PDF p. 84 (ZIP)</a> for seat outcomes; '
                      f'<a href="{a["source"]}">TSE EA20 snapshot</a> for the vote breakdown. '
                      'EA20 marks the contest as awaiting reprocessing; it is not the source for the eight winners.'
                      if area == 'AP' else f'<a href="{a["source"]}">Final TSE EA20 results</a>')
        details.append(f'<details><summary>{name}: {a["seats"]} elected</summary>'
                       f'<p id="state-{area}">{a["cast"]:,} ballots · {a["valid"]:,} valid votes.</p>'
                       f'<div class="ct-table-wrap" role="region" tabindex="0" aria-label="{name} elected deputies">'
                       f'<table><caption>{name}: elected federal deputies</caption><thead><tr>'
                       '<th scope="col">Candidate</th><th scope="col">Party</th><th scope="col">Federation</th>'
                       '<th scope="col">Candidate votes</th><th scope="col">Allocation</th>'
                       f'</tr></thead><tbody>{"".join(rows)}</tbody></table></div><p>{provenance}</p></details>')
    party_rows = ''.join(f'<tr><th scope="row">{escape(k)}</th><td>{n}</td></tr>'
                         for k, n in data['party_seats'].items())
    body = f"""<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Brazil · National legislature</p>
<h1>2026 Chamber of Deputies results</h1><p class="sub">513 federal seats across 26 states and the Federal District · 4 October 2026.</p>
</header>{nav}<p><a href="{ROUTE}.csv" download>Download candidate CSV</a> · <a href="{ROUTE}.json">Download results JSON</a></p>
<section class="ct-section"><h2>Seats by party</h2><p>Parties at the election, not current caucus membership.
Federations can earn seats together; each deputy is counted once below under their own party.</p>
<div class="ct-table-wrap" role="region" tabindex="0" aria-label="Chamber seats by party">
<table><caption>Federal seats won by party</caption><thead><tr><th scope="col">Party</th><th scope="col">Seats</th></tr>
</thead><tbody>{party_rows}</tbody></table></div></section>
<section class="ct-section"><h2>Results by state</h2>
<div class="ct-table-wrap" role="region" tabindex="0" aria-label="Chamber seats and votes by state">
<table><caption>State and Federal District totals</caption><thead><tr><th scope="col">Area</th><th scope="col">Seats</th>
<th scope="col">Valid votes</th><th scope="col">Candidate votes</th><th scope="col">List votes</th></tr></thead>
<tbody>{''.join(summary)}</tbody></table></div></section>
<section class="ct-section"><h2>Elected deputies</h2>{''.join(details)}</section>
<section class="ct-section"><h2>How to read these results</h2>
<p>Brazil uses open-list proportional representation. Candidate votes and votes cast for party lists help determine how
many seats a party or federation receives in each jurisdiction. The highest-polling candidates statewide do not necessarily win seats.</p>
<p>These are federal deputies, not state legislators or senators. The downloads include candidate vote statuses as reported;
for Amapá only the eight elected outcomes are supplied, from the official totalization report.</p>
<p><a href="{TSE}">Official TSE results archive</a> · <a href="{ROSTER}">Chamber of Deputies elected roster</a></p>
</section></div>"""
    css = '<link rel="stylesheet" href="/countries/profile-v2.css">' + assets
    root.with_suffix('.html').write_text(shell('Brazil 2026 Chamber of Deputies results · Election Atlas',
        'Official results for all 513 Brazilian federal deputy seats.', ROUTE, body, css), encoding='utf-8')
    root.with_suffix('.json').write_text(json.dumps(data, ensure_ascii=False) + '\n', encoding='utf-8')
    with root.with_suffix('.csv').open('w', encoding='utf-8', newline='') as f:
        cols = ('date', 'area', 'name', 'candidate_id', 'number', 'candidate', 'party', 'federation', 'votes',
                'vote_status', 'result', 'result_source', 'ballot_source', 'seat_source', 'ea20_status', 'sha256')
        writer = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
        writer.writeheader()
        for a in data['areas']:
            for c in a['candidates']:
                writer.writerow(dict(a, date=DATE, **c))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw_dir', type=Path)
    parser.add_argument('ap_winners', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    ap_winners = json.loads(args.ap_winners.read_text(encoding='utf-8'))
    raw = extract(args.raw_dir, {c['candidate_id']: c for c in ap_winners})
    validate(raw)
    args.output.write_text('{"areas": [\n' +
        ',\n'.join(json.dumps(a, ensure_ascii=False, separators=(',', ':')) for a in raw['areas']) +
        '\n]}\n', encoding='utf-8')
