"""Nicaragua's official 2024 Caribbean regional council results."""
import csv
import json
from collections import Counter
from fractions import Fraction
from html import escape
from pathlib import Path

ROUTE = '/countries/nic/caribbean-councils'
PARTIES = ('PLC', 'A-FSLN', 'ALN', 'APRE', 'A-PLI')
NAMES = {'RACCN': 'North Caribbean Coast', 'RACCS': 'South Caribbean Coast'}
SOURCES = [
    ('2024 official vote tables (La Gaceta 43)', 'https://digesto.asamblea.gob.ni/consultas/util/pdf.php?rdd=Ls9rabDAly8%3D&type=rdd#page=40'),
    ('2024 definitive proclamation (La Gaceta 48)', 'https://www.pgr.gob.ni/PDF/2024/GACETA/GACETA_13_03_2024.pdf#page=12'),
    ('2019 official vote tables (La Gaceta 48)', 'https://cse.gob.ni/sites/default/files/documentos/resultados_elecciones_regionales_2019.pdf#page=6'),
    ('2019 definitive proclamation (La Gaceta 57)', 'https://www.cse.gob.ni/sites/default/files/documentos/2019_-_gdo_57_electos_regionales_2019.pdf#page=3'),
    ('Law 331, Articles 144–145', 'https://www.cse.gob.ni/sites/default/files/documentos/ley_331_ley_electoral_con_sus_reformas_incorporadas.pdf#page=39'),
    ('IACHR on the 2024 election and participation restrictions', 'https://www.oas.org/en/IACHR/jsForm/?File=/en/iachr/media_center/PReleases/2024/040.asp'),
]


def allocate(votes):
    quota = Fraction(sum(votes.values()), 3)
    seats = {label: int(count // quota) for label, count in votes.items()}
    while sum(seats.values()) < 3:
        averages = {label: Fraction(count, seats[label] + 1) for label, count in votes.items()}
        leaders = [label for label, count in averages.items() if count == max(averages.values())]
        if len(leaders) != 1:
            raise ValueError('Seat tie requires a verified electoral ruling')
        seats[leaders[0]] += 1
    return seats


def load_councils():
    with Path(__file__).with_suffix('.csv').open(newline='') as file:
        source = list(csv.DictReader(file))
    groups = {key: [] for key in NAMES}
    for raw in source:
        votes = {label: int(raw[label]) for label in PARTIES}
        valid = int(raw['valid'])
        if sum(votes.values()) != valid or any(n < 0 for n in votes.values()):
            raise ValueError('Council votes do not reconcile')
        seats = allocate(votes)
        if seats['A-FSLN'] != int(raw['allocated_A-FSLN_principals']):
            raise ValueError('Allocation does not match the proclamation')
        groups[raw['region']].append(dict(order=int(raw['official_table_order']), label=raw['constituency'],
                                          valid=valid, votes=votes, principalSeats=seats))
    for key, rows in groups.items():
        if sorted(row['order'] for row in rows) != list(range(1, 16)):
            raise ValueError(f'Incomplete published table for {key}')
    return groups


def table(headers, rows, caption):
    head = ''.join(f'<th scope="col">{escape(label)}</th>' for label in headers)
    body = ''.join(f'<tr><th scope="row">{escape(str(row[0]))}</th>'
                   + ''.join(f'<td>{escape(str(value))}</td>' for value in row[1:]) + '</tr>' for row in rows)
    return (f'<div class="ct-table-wrap" role="region" tabindex="0" aria-label="{escape(caption)}">'
            f'<table><caption>{escape(caption)}</caption><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')


def region_summary(rows):
    votes, seats = Counter(), Counter()
    for row in rows:
        votes.update(row['votes'])
        seats.update(row['principalSeats'])
    return sum(votes.values()), votes, seats


def render_region(key, rows):
    valid, votes, seats = region_summary(rows)
    overview = table(('Ballot label', 'Votes', 'Share of valid votes', 'Principal seats'),
                     [(label, f'{count:,}', f'{100 * count / valid:.2f}%', seats[label])
                      for label, count in votes.most_common()], f'{NAMES[key]} · council totals')
    details = table(('Constituency', 'Valid votes', *PARTIES, 'A-FSLN seats'),
                    [(row['label'], f'{row["valid"]:,}', *(f'{row["votes"][p]:,}' for p in PARTIES),
                      row['principalSeats']['A-FSLN']) for row in rows], f'{NAMES[key]} · constituency votes')
    return (f'<section class="ct-section"><h2 id="{key.lower()}">{NAMES[key]}</h2>{overview}'
            f'<details class="ct-data"><summary>Show all 15 constituencies</summary>{details}</details></section>')


def build_nicaragua_councils(target, page_shell, country_views, country_view_assets):
    groups = load_councils()
    regions = {key: {'name': NAMES[key], 'constituencies': rows} for key, rows in groups.items()}
    totals = {key: region_summary(rows) for key, rows in groups.items()}
    votes = sum(value[1]['A-FSLN'] for value in totals.values())
    valid = sum(value[0] for value in totals.values())
    mandates = sum(value[2]['A-FSLN'] for value in totals.values())
    sources = ''.join(f'<li><a href="{escape(url, quote=True)}">{escape(label)}</a></li>' for label, url in SOURCES)
    html = f'''
<div class="ct-page ni-councils">
<nav class="ct-breadcrumb" aria-label="Breadcrumb"><a href="/countries">Countries</a>
<span aria-hidden="true">›</span><a href="/countries/nic">Nicaragua</a>
<span aria-hidden="true">›</span><span aria-current="page">Regional councils</span></nav>
<header class="ct-hero"><p class="eyebrow">Nicaragua · Subnational elections</p>
<h1>Caribbean regional councils, 2024</h1><p class="sub">Official results for the North and South autonomous regions, elected on March 3, 2024.</p>
{country_views('NIC', 'Nicaragua', 'caribbean-councils', map_view=None)}
<div class="ct-actions"><a href="#raccn">North Coast</a><a href="#raccs">South Coast</a><a download href="{ROUTE}.csv">Download CSV</a>
<a download href="{ROUTE}.json">Download JSON</a></div></header>
<section class="ct-section"><h2>Official result</h2>
<p>A-FSLN won <strong>{mandates} of 90 directly elected seats</strong> and received {votes:,} of {valid:,} valid votes ({100 * votes / valid:.2f}%). Each council elected 45 principal members.</p>
<h3>Why 2019 and 2024 are not directly comparable</h3>
<p>The 2019 official proclamation lists elected councillors from YATAMA. The Inter-American Commission on Human Rights documented the cancellation of YATAMA’s legal status and its exclusion ahead of the 2024 election. Its absence in 2024 is not a zero vote tally.</p>
</section>
{''.join(render_region(key, rows) for key, rows in groups.items())}
<section class="ct-section"><h2>Sources &amp; methods</h2>
<p>Vote shares use valid votes for the five lists in the definitive tables, not all ballots cast. Eligible, cast, blank and null totals are not reported in these tables. The 90 seats count directly elected principal members, not substitutes or National Assembly deputies who join under the autonomy statute.</p>
<p>The order of constituencies is the order in the official table, not a verified boundary ID. The 2019 archives are linked for context; 2019 vote counts are not included here.</p><ul>{sources}</ul></section></div>'''
    folder = target / 'countries' / 'nic'
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'caribbean-councils.html').write_text(page_shell(
        'Nicaragua Caribbean regional councils · Election Atlas',
        'Explore the official 2024 list votes and directly elected council seats across 30 Caribbean constituencies.',
        ROUTE, html, country_view_assets + '<link rel="stylesheet" href="/countries/profile-v2.css">'
        '<link rel="stylesheet" href="/nicaragua-councils-v1.css">'))
    output = {'electionDate': '2024-03-03', 'status': 'official final', 'regions': regions, 'sources': SOURCES,
              'notes': {'seats': 'Directly elected principals only', 'denominator': 'Valid list votes',
                        'YATAMA': 'Excluded from the ballot. Missing is not zero.',
                        'order': 'Official table order, not a geographic ID'},
              'overall': {'validVotes': valid, 'aFslnVotes': votes, 'aFslnSeats': mandates}}
    (folder / 'caribbean-councils.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n')
    with (folder / 'caribbean-councils.csv').open('w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['date', 'region', 'official_table_order', 'constituency', 'valid', 'ballot_label', 'votes', 'principal_seats'])
        for key, rows in groups.items():
            for row in rows:
                for party in PARTIES:
                    writer.writerow([output['electionDate'], key, row['order'], row['label'], row['valid'],
                                     party, row['votes'][party], row['principalSeats'][party]])
