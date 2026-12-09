"""Certified Costa Rica 2022 presidential votes through administrative districts."""
import csv
from html import escape
import json
from pathlib import Path

DATA = Path(__file__).parent / 'costa-rica-2022/presidential.json'
PROVINCES = ('SAN JOSÉ', 'ALAJUELA', 'CARTAGO', 'HEREDIA', 'GUANACASTE', 'PUNTARENAS', 'LIMÓN')
FIELDS = ('boards', 'electors', 'cast', 'valid', 'invalid', 'blank')


def load_costa_rica_2022():
    d = json.loads(DATA.read_text(encoding='utf-8'))
    if (d['country'] != 'CRI' or d['date'] != '2022-02-06' or len(d['parties']) != 25
            or len(set(d['parties'])) != 25 or tuple(p['name'] for p in d['provinces']) != PROVINCES
            or len([c for p in d['provinces'] for c in p['cantons']]) != 82
            or sum(len(c['districts']) for p in d['provinces'] for c in p['cantons']) != 488):
        raise ValueError('Invalid Costa Rica 2022 coverage')
    def check(row):
        votes = row['votes']
        if (len(votes) != 25 or any(type(v) is not int or v < 0 for v in votes + [row[k] for k in FIELDS])
                or sum(votes) != row['valid'] or row['valid'] + row['invalid'] + row['blank'] != row['cast']
                or row['cast'] > row['electors']):
            raise ValueError('Invalid Costa Rica election accounting')
    def reconcile(parent, children):
        if not children or any(sum(child[k] for child in children) != parent[k] for k in FIELDS):
            raise ValueError('Costa Rica geographic totals do not reconcile')
        if [sum(child['votes'][i] for child in children) for i in range(25)] != parent['votes']:
            raise ValueError('Costa Rica geographic party votes do not reconcile')
    check(d['national']); check(d['abroad'])
    for province in d['provinces']:
        check(province)
        if len({c['number'] for c in province['cantons']}) != len(province['cantons']):
            raise ValueError('Duplicate canton')
        for canton in province['cantons']:
            check(canton)
            if len({x['name'] for x in canton['districts']}) != len(canton['districts']):
                raise ValueError('Duplicate administrative district')
            for district in canton['districts']:
                check(district)
            reconcile(canton, canton['districts'])
        reconcile(province, province['cantons'])
    reconcile(d['national'], d['provinces'] + [d['abroad']])
    if (d['national']['valid'], d['national']['cast'], d['national']['invalid'], d['national']['blank'],
            d['national']['votes'][10], d['national']['votes'][17]) != (2094816, 2123848, 17665, 11367, 571518, 351453):
        raise ValueError('Costa Rica 2022 national return does not match')
    return d


def build_costa_rica_2022(target, shell, nav, assets):
    d = load_costa_rica_2022()
    target = Path(target)
    dest = target / 'countries/cri'
    dest.mkdir(parents=True, exist_ok=True)
    (dest / 'presidential-2022.json').write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    with (dest / 'presidential-2022.csv').open('w', encoding='utf-8', newline='') as file:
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
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Costa Rica · Presidential election</p><h1>2022 first-round votes by area</h1>
<p class="sub">Explore the electoral tribunal’s first-round returns by province, canton and administrative district.</p>{nav}</header>
<section class="ct-section"><h2>National result · 6 February</h2><p>Liberación Nacional received 571,518 valid votes and Progreso Social Democrático received 351,453. Neither passed the 40% threshold; a runoff followed. The national total includes votes abroad.</p>
<p>2,094,816 valid · 17,665 invalid · 11,367 blank · 2,123,848 ballots received</p><p><a href="/countries/cri/presidential-2022.csv">Download all areas as CSV</a> · <a href="/countries/cri/presidential-2022.json">Download JSON</a> · <a href="/countries/cri/presidential-2026">Explore 2026 areas</a> · <a href="/compare/cri">Compare national elections</a></p></section>
<section class="ct-section"><h2>Provinces, cantons and districts</h2><p>Open a province, then a canton and an administrative district to see votes for all 25 parties. Shares use valid votes.</p>{''.join(provinces)}</section>
<section class="ct-section"><h2>Votes abroad</h2><p>Overseas ballots are a separate category and are included in the national total.</p>{table(d['abroad'], 'Votes abroad')}</section>
<section class="ct-section"><h2>Sources and limitations</h2><p>The TSE’s <a href="{escape(d['report'], quote=True)}">official 2022 vote report</a> and <a href="{escape(d['workbook'], quote=True)}">workbook</a> report the first-round geographic totals. Each district reconciles to its canton, each canton to its province, and the provinces and overseas votes to the national result. The results show party labels rather than candidate names.</p>
<p>The TSE corrected 240 unused ballots that had been counted as blank. Its administrative-district sheet retains the old blank count in the San José province and Desamparados canton summaries; this view uses the corrected summaries from the canton table, which agree with their district rows. Matambú district is missing from the Guanacaste administrative summary; its totals are taken from the workbook’s electoral-district sheet. The canton table leaves San Mateo’s Movimiento Libertario cell blank; the administrative-district sheet reports zero.</p>
<p>Administrative boundaries and the number of cantons and districts differ from 2026. The workbook reports registered-elector corrections and 172 transfers not applied; turnout is not compared here. Overseas votes are shown as a total, not by country or consulate.</p></section></div>'''
    page = shell('Costa Rica 2022 first-round votes by area · Election Atlas', 'Official Costa Rica 2022 presidential first-round votes by province, canton and administrative district.', '/countries/cri/presidential-2022', body, assets + '<link rel="stylesheet" href="/countries/profile-v2.css"><link rel="stylesheet" href="/costa-rica-2022.css">')
    (dest / 'presidential-2022.html').write_text(page, encoding='utf-8')
    (target / 'costa-rica-2022.css').write_text((Path(__file__).parent / 'costa-rica/areas.css').read_text(), encoding='utf-8')
