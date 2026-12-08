"""Portugal constituency returns from the CNE's official election tables."""
import csv
from html import escape
import json
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / 'sources' / 'portugal-2024-2025.json'
EXPECTED = {2024: (10813643, 6476952, 89847, 192396, 6194709),
            2025: (10848816, 6319969, 87654, 172994, 6059321)}
FIELDS = ('registered', 'voters', 'blank', 'invalid', 'valid')


def load_data():
    data = json.loads(DATA.read_text(encoding='utf-8'))
    if data['country'] != 'PRT' or data['included_in_latin_america_totals'] is not False:
        raise ValueError('Incorrect Portugal scope')
    if [e['year'] for e in data['elections']] != [2024, 2025]:
        raise ValueError('Unexpected elections')
    names = None
    for election in data['elections']:
        districts = election['constituencies']
        if len(districts) != 22 or [d['id'] for d in districts] != list(range(1, 23)):
            raise ValueError('Unexpected constituencies')
        if names is not None and names != [d['name'] for d in districts]:
            raise ValueError('Constituency names differ')
        names = [d['name'] for d in districts]
        for district in districts:
            if district['overseas'] != (district['id'] >= 21):
                raise ValueError('Incorrect overseas flag')
            if any(type(district[k]) is not int or district[k] < 0 for k in FIELDS):
                raise ValueError('Invalid turnout figures')
            if district['voters'] != district['valid'] + district['blank'] + district['invalid'] or district['voters'] > district['registered']:
                raise ValueError('Turnout does not reconcile')
            choices = district['lists']
            if len({c['code'] for c in choices}) != len(choices):
                raise ValueError('Duplicate list')
            for choice in choices:
                if choice['status'] == 'reported':
                    if any(type(choice[k]) is not int or choice[k] < 0 for k in ('votes', 'seats')):
                        raise ValueError('Invalid list figures')
                elif choice['status'] not in ('rejected', 'not_reported') or choice['votes'] is not None or choice['seats'] is not None:
                    raise ValueError('Invalid missing list figures')
            if sum(c['votes'] or 0 for c in choices) != district['valid'] or sum(c['seats'] or 0 for c in choices) != district['seat_total']:
                raise ValueError('List results do not reconcile')
        national = election['national']
        if tuple(national[k] for k in FIELDS) != EXPECTED[election['year']]:
            raise ValueError('Unexpected national results')
        for key in (*FIELDS, 'seat_total'):
            if sum(d[key] for d in districts) != national[key]:
                raise ValueError(f'Constituency {key} does not reconcile')
        if national['seat_total'] != 230:
            raise ValueError('Unexpected seat total')
    return data


def election_details(election, district):
    year = election['year']
    rows = []
    for choice in sorted((c for c in district['lists'] if c['status'] == 'reported'), key=lambda c: -c['votes']):
        rows.append(f'<tr><th scope="row">{escape(choice["code"])}<small>{escape(choice["label"])}</small></th>'
                    f'<td>{choice["votes"]:,}</td><td>{100 * choice["votes"] / district["valid"]:.2f}%</td><td>{choice["seats"]}</td></tr>')
    rejected = ', '.join(escape(c['code']) for c in district['lists'] if c['status'] == 'rejected')
    note = f'<p>Rejected candidacy: {rejected}.</p>' if rejected else ''
    return (f'<details class="prt-result"><summary><strong>{year}</strong> · {district["seat_total"]} seats · {district["valid"]:,} valid votes</summary>'
            f'<div class="prt-scroll"><table><caption>{escape(district["name"])} · {year} legislative election</caption>'
            '<thead><tr><th scope="col">List</th><th scope="col">Votes</th><th scope="col">Valid share</th><th scope="col">Seats</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>{note}</details>')


def build_portugal(folder, page_shell, nav, assets):
    data = load_data()
    target = folder / 'prt'
    target.mkdir(exist_ok=True)
    (target / 'constituencies.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with (target / 'constituencies.csv').open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['election_date', 'constituency_id', 'constituency', 'overseas', 'valid_votes', 'list_code', 'list_label', 'status', 'votes', 'seats'])
        for election in data['elections']:
            for district in election['constituencies']:
                for choice in district['lists']:
                    writer.writerow([election['date'], district['id'], district['name'], district['overseas'], district['valid'], choice['code'], choice['label'], choice['status'], choice['votes'], choice['seats']])
    elections = data['elections']
    menu = ''.join(f'<li><a href="#district-{d["id"]}">{escape(d["name"])}</a></li>' for d in elections[0]['constituencies'])
    cards = []
    for old, new in zip(elections[0]['constituencies'], elections[1]['constituencies']):
        cards.append(f'<section class="panel ib-entry prt-district" id="district-{old["id"]}"><h2>{escape(old["name"])}</h2>'
                     f'{"<p>Overseas constituency</p>" if old["overseas"] else ""}'
                     f'<div class="prt-years">{election_details(elections[1], new)}{election_details(elections[0], old)}</div></section>')
    sources = ''.join(f'<li>{e["year"]}: <a href="{e["official_map"]}">Official results and notes</a> · <a href="{e["archive"]}">CNE spreadsheet</a> · <a href="{e["correction"]}">Correction</a></li>' for e in elections)
    body = f'''<div class="ib-page">{nav}
<header class="ib-intro"><p class="eyebrow">Portugal · Outside Latin America totals</p><h1>Constituency results</h1>
<p class="sub">Explore votes and seats in all 22 constituencies for the 2024 and 2025 parliamentary elections, including voters abroad.</p></header>
<nav class="ib-nav" aria-label="Portugal results"><a href="/iberia/prt">Portugal profile</a><a href="/iberia/prt/compare">Compare national seats</a><a href="/coverage">Coverage</a><a href="#sources">Sources and scope</a></nav>
<section><h2>Choose a constituency</h2><p>Follow a link, then open either election to see its lists. Vote shares use valid votes in that constituency.</p><ul class="prt-menu">{menu}</ul></section>
{''.join(cards)}
<section class="panel ib-entry" id="sources"><h2>Sources and scope</h2>
<p>Official CNE parliamentary results for 10 March 2024 and 18 May 2025. The commission corrected the valid-vote total in Aveiro in 2024 and the voter total in Viana do Castelo in 2025; its notes also explain the registered voter figures for outside Europe. The published corrections concern elected members’ names, not the vote or seat totals shown here.</p>
<p>Lists are shown separately for each election. Alliance composition and names changed, so matching codes do not necessarily represent the same alliance. Dashes in the source are omitted rather than treated as zero; rejected candidacies are identified. This is a table of constituencies, not a boundary map.</p><ul>{sources}</ul>
<p><a href="/iberia/prt/constituencies.json">Download JSON</a> · <a href="/iberia/prt/constituencies.csv">Download CSV</a></p></section></div>'''
    route = '/iberia/prt/constituencies'
    (target / 'constituencies.html').write_text(page_shell('Portugal constituency results · Election Atlas', 'Explore Portugal parliamentary results in every constituency for 2024 and 2025.', route, body, assets + '<link rel="stylesheet" href="/portugal-constituencies-v1.css">'), encoding='utf-8')
    (folder.parent / 'portugal-constituencies-v1.css').write_text((HERE / 'portugal-constituencies-v1.css').read_text(encoding='utf-8'), encoding='utf-8')
