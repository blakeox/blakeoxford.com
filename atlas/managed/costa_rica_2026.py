"""Certified Costa Rica 2026 presidential votes through administrative districts."""
import csv
from html import escape
import json
from pathlib import Path

DATA = Path(__file__).parent / 'costa-rica/presidential-2026.json'
PROVINCES = ('SAN JOSÉ', 'ALAJUELA', 'CARTAGO', 'HEREDIA', 'GUANACASTE', 'PUNTARENAS', 'LIMÓN')
FIELDS = ('boards', 'electors', 'cast', 'valid', 'invalid', 'blank')


def load_costa_rica_2026():
    d = json.loads(DATA.read_text(encoding='utf-8'))
    if (d['country'] != 'CRI' or d['date'] != '2026-02-01' or len(d['parties']) != 20
            or len(set(d['parties'])) != 20 or tuple(p['name'] for p in d['provinces']) != PROVINCES
            or len([c for p in d['provinces'] for c in p['cantons']]) != 84
            or sum(len(c['districts']) for p in d['provinces'] for c in p['cantons']) != 492):
        raise ValueError('Invalid Costa Rica 2026 coverage')
    def check(row):
        votes = row['votes']
        if (len(votes) != 20 or any(type(v) is not int or v < 0 for v in votes + [row[k] for k in FIELDS])
                or sum(votes) != row['valid'] or row['valid'] + row['invalid'] + row['blank'] != row['cast']
                or row['cast'] > row['electors']):
            raise ValueError('Invalid Costa Rica election accounting')
    def reconcile(parent, children):
        if not children or any(sum(child[k] for child in children) != parent[k] for k in FIELDS):
            raise ValueError('Costa Rica geographic totals do not reconcile')
        if [sum(child['votes'][i] for child in children) for i in range(20)] != parent['votes']:
            raise ValueError('Costa Rica geographic party votes do not reconcile')
    check(d['national']); check(d['abroad'])
    for province in d['provinces']:
        check(province)
        if len({c['number'] for c in province['cantons']}) != len(province['cantons']):
            raise ValueError('Duplicate canton')
        for canton in province['cantons']:
            check(canton)
            if len({x['number'] for x in canton['districts']}) != len(canton['districts']):
                raise ValueError('Duplicate administrative district')
            for district in canton['districts']:
                check(district)
            reconcile(canton, canton['districts'])
        reconcile(province, province['cantons'])
    reconcile(d['national'], d['provinces'] + [d['abroad']])
    if (d['national']['valid'], d['national']['cast'], d['national']['invalid'], d['national']['blank'],
            d['national']['votes'][16], d['national']['votes'][11]) != (2561343, 2583185, 12824, 9018, 1243141, 861879):
        raise ValueError('Costa Rica national declaration does not match')
    return d


def build_costa_rica_2026(target, shell, nav, assets):
    d = load_costa_rica_2026()
    target = Path(target)
    dest = target / 'countries/cri'
    dest.mkdir(parents=True, exist_ok=True)
    (dest / 'presidential-2026.json').write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    with (dest / 'presidential-2026.csv').open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['date', 'level', 'province', 'canton_number', 'canton', 'district_number', 'district', 'party', 'votes', 'valid_votes', 'invalid', 'blank', 'ballots_cast', 'electors', 'source'])
        def write(level, province, canton, district, area):
            for party, votes in zip(d['parties'], area['votes'], strict=True):
                writer.writerow([d['date'], level, province, canton.get('number', ''), canton.get('name', ''),
                                 district.get('number', ''), district.get('name', ''), party, votes,
                                 area['valid'], area['invalid'], area['blank'], area['cast'], area['electors'], d['workbook']])
        write('national', '', {}, {}, d['national'])
        for p in d['provinces']:
            write('province', p['name'], {}, {}, p)
            for c in p['cantons']:
                write('canton', p['name'], c, {}, c)
                for x in c['districts']:
                    write('district', p['name'], c, x, x)
        write('abroad', '', {}, {}, d['abroad'])
    def table(area, caption):
        choices = sorted(zip(d['parties'], area['votes'], strict=True), key=lambda x: -x[1])
        rows = ''.join(f'<tr><th scope="row">{escape(party)}</th><td>{votes:,}</td><td>{100 * votes / area["valid"]:.2f}%</td></tr>' for party, votes in choices)
        return (f'<p>{area["valid"]:,} valid · {area["invalid"]:,} invalid · {area["blank"]:,} blank · {area["cast"]:,} ballots received</p>'
                f'<div class="ct-table-wrap" role="region" tabindex="0" aria-label="{escape(caption, quote=True)} party votes">'
                f'<table><caption>{escape(caption)} · presidential votes</caption><thead><tr><th scope="col">Party</th><th scope="col">Votes</th><th scope="col">Share of valid votes</th></tr></thead><tbody>{rows}</tbody></table></div>')
    provinces = []
    for p in d['provinces']:
        cantons = []
        for c in p['cantons']:
            districts = ''.join(f'<details class="cri-district"><summary>{escape(x["name"])} · {x["valid"]:,} valid votes</summary>{table(x, x["name"] + ", " + c["name"] + ", " + p["name"])}</details>' for x in c['districts'])
            cantons.append(f'<details class="cri-canton"><summary>{escape(c["name"])} · {c["valid"]:,} valid votes</summary>{table(c, c["name"] + ", " + p["name"])}<h4>Administrative districts</h4>{districts}</details>')
        provinces.append(f'<details class="panel cri-province"><summary>{escape(p["name"])} · {p["valid"]:,} valid votes</summary>{table(p, p["name"])}<h3>Cantons</h3>{"".join(cantons)}</details>')
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Costa Rica · Presidential election</p><h1>2026 presidential votes by area</h1>
<p class="sub">Explore the tribunal’s certified presidential returns by province, canton and administrative district.</p>{nav}</header>
<section class="ct-section"><h2>National result · 1 February</h2><p>Laura Fernández’s Pueblo Soberano won 1,243,141 votes; Álvaro Ramos’s Liberación Nacional won 861,879. The national total includes votes abroad.</p>
<p>2,561,343 valid · 12,824 invalid · 9,018 blank · 2,583,185 ballots received</p><p><a href="/countries/cri/presidential-2026.csv">Download all areas as CSV</a> · <a href="/countries/cri/presidential-2026.json">Download JSON</a> · <a href="/countries/cri/presidential-2022">Explore 2022 areas</a> · <a href="/compare-countries?first=CRI">Compare Costa Rica</a></p></section>
<section class="ct-section"><h2>Provinces, cantons and districts</h2><p>Open a province, then a canton and an administrative district to see votes for all 20 parties. Shares use valid votes.</p>{''.join(provinces)}</section>
<section class="ct-section"><h2>Votes abroad</h2><p>Overseas ballots are a separate category and are included in the national total.</p>{table(d['abroad'], 'Votes abroad')}</section>
<section class="ct-section"><h2>Sources and limitations</h2><p>The <a href="{escape(d['declaration'], quote=True)}">TSE declaration</a> provides the certified national, provincial and overseas totals. The <a href="{escape(d['workbook'], quote=True)}">TSE vote workbook</a> provides canton and administrative-district results. Each district reconciles to its canton, each canton to its province, and the provinces and overseas votes to the declaration.</p>
<p>The workbook’s Heredia administrative-district summary sheet has inconsistent Esperanza Nacional figures in several rows. This view uses the workbook’s electoral-district sheet for those totals; canton values also match its separate canton table. The workbook notes later electoral-register corrections and lists 3,731,792 electors, while the declaration lists 3,731,788. Ballot totals agree; turnout is not compared here.</p>
<p>Districts are administrative districts, not individual polling places. Overseas votes are shown as a total, not by country or consulate.</p></section></div>'''
    page = shell('Costa Rica 2026 presidential votes by area · Election Atlas', 'Certified Costa Rica 2026 presidential votes by province, canton and administrative district.', '/countries/cri/presidential-2026', body, assets + '<link rel="stylesheet" href="/countries/profile-v2.css"><link rel="stylesheet" href="/costa-rica-2026.css">')
    (dest / 'presidential-2026.html').write_text(page, encoding='utf-8')
    (target / 'costa-rica-2026.css').write_text((Path(__file__).parent / 'costa-rica/areas.css').read_text(), encoding='utf-8')
