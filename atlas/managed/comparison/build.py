"""Compile the public comparison page, CSV, and MCP asset from one source."""
import csv
import json
import unicodedata
from comparison.mexico import build_mexico
from countries import COUNTRY_VIEW_ASSETS, country_views
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = {
    '2019': {'date': '2019-10-27', 'url': 'https://datos.gob.ar/dataset/interior-resultados-provisionales-elecciones-2019'},
    '2023': {'date': '2023-10-22', 'url': 'https://datos.gob.ar/dataset/interior-resultados-provisionales-elecciones-2023'},
}
METRICS = {
    'turnout': 'Turnout at reported polling stations',
    'juntos': 'Juntos por el Cambio vote share',
}
NOTICE = 'DINE provisional returns from ordinary domestic polling stations in both years. Excludes overseas and special rolls. These are not certified totals.'
METHOD = 'Turnout is ballots cast divided by registered voters at reporting stations, not total district enrollment. Vote shares use positive votes for presidential tickets; blank and invalid ballots are excluded. Ordinary-station ballot totals include the categories reported on those station rows. Change is 2023 minus 2019 in percentage points. Juntos por el Cambio is matched by its ballot label, not by candidate or ideology. Renamed or new coalitions are shown separately in the results, not treated as zero or matched across years. The comparison does not follow individual voters.'
GEOMETRY = dict(enumerate((
    'buenosairesdfcapitalfederaldistrettofederaledistritofederalfederalcapital',
    'buenosaires', 'catamarca', 'cordoba', 'corrientes', 'chaco', 'chubut',
    'entrerios', 'formosa', 'jujuy', 'elpampaevaperln', 'larioja', 'mendoza',
    'misiones', 'neuquem', 'provinciaderionegro', 'provinciadesalta',
    'provinciadesanjuan', 'provinciadesanluis', 'provinciadesantacruz',
    'provinciadesantafe', 'provinciadesantiagodelestero', 'provinciadetucuman',
    'feuerlandterradelfuocoterredefeuterradofogotierradelfuegoantartidaeislasdelatlanticosur',
), 1))

def pct(n, d):
    return round(100 * n / d, 6)

def bins(change):
    return 'down2' if change < -5 else 'down1' if change < -1 else 'flat' if change <= 1 else 'up1' if change <= 5 else 'up2'

def canonical(name):
    return "".join(c for c in unicodedata.normalize("NFKD", name.casefold()) if c.isalnum())

def inputs():
    raw = json.loads((HERE / 'argentina-dine.json').read_text())
    districts = dict((int(x['id']), x['n']) for x in json.loads((HERE.parents[1] / 'styled/local/index.json').read_text()))
    assert set(districts) == set(GEOMETRY)
    result = []
    for code, name in sorted(districts.items(), key=lambda pair: pair[1]):
        row = {'id': str(code), 'name': name, 'years': {}, 'metrics': {}}
        for year in SOURCES:
            item = raw[year]['districts'][str(code)]
            expected = canonical(name)
            official = canonical(item['name'])
            aliases = {'1': {'ciudadautonomadebuenosaires', 'capitalfederal'}, '24': {'tierradelfuego', 'tierradelfuegoantartidaeislasdelatlanticosur'}}
            assert official == expected or official in aliases.get(str(code), set()), (year, code, name, item['name'])
            assert 0 < item['positive'] <= item['ballots'] <= item['registeredReported']
            assert sum(item['parties'].values()) == item['positive']
            assert sum(item['other'].values()) + item['positive'] == item['ballots']
            row['years'][year] = {
                **{k: item[k] for k in ('positive', 'registeredReported', 'ballots')},
                'tickets': [{'party': p, 'votes': v, 'sharePct': pct(v, item['positive'])}
                            for p, v in sorted(item['parties'].items(), key=lambda a: -a[1])],
            }
        a, b = row['years'].values()
        for metric, numerator, denominator in [('turnout', 'ballots', 'registeredReported'), ('juntos', 'juntos', 'positive')]:
            def count(observation):
                if numerator != 'juntos':
                    return observation[numerator]
                return next(ticket['votes'] for ticket in observation['tickets'] if ticket['party'].casefold() == 'juntos por el cambio')
            x, y = 100 * count(a) / a[denominator], 100 * count(b) / b[denominator]
            row['metrics'][metric] = {'2019': round(x, 6), '2023': round(y, 6), 'changePp': round(y - x, 6)}
        result.append(row)
    return {'country': 'Argentina', 'round': 'first', 'notice': NOTICE, 'method': METHOD,
            'sources': [{**meta, 'year': year, 'sha256': raw[year]['sha256']} for year, meta in SOURCES.items()],
            'metrics': METRICS, 'districts': result}

def display_pct(x):
    return f'{x:.2f}%'

def display_change(x):
    return f'{x:+.2f} pp' if abs(x) >= 0.005 else '0.00 pp'

def build_comparison(target, overlay, page_shell):
    build_mexico(target, page_shell, country_views("MEX", "Mexico", "compare"), COUNTRY_VIEW_ASSETS)
    data = inputs()
    rows = data['districts']
    (target / 'compare-argentina.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n')
    with (target / 'compare-argentina.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['district_id', 'district', 'series', 'value_2019_pct', 'value_2023_pct', 'change_pp', 'registered_2019', 'registered_2023', 'ballots_2019', 'ballots_2023', 'positive_2019', 'positive_2023', 'status'])
        for row in rows:
            a, b = row['years'].values()
            for metric, stats in row['metrics'].items():
                writer.writerow([row['id'], row['name'], metric, stats['2019'], stats['2023'], stats['changePp'],
                                 *[d[key] for key in ('registeredReported', 'ballots', 'positive') for d in (a, b)],
                                 'DINE provisional ordinary domestic polling stations'])
    geodata = json.loads((overlay / 'regional-geography.json').read_text())
    shape_by_key = {shape['n'][0]: shape['d'] for shape in geodata['districts']['ARG']}
    assert set(GEOMETRY.values()) <= shape_by_key.keys()
    x1, y1, x2, y2 = geodata['countries']['ARG']['box']
    shapes = []
    records = []
    panels = []
    for row in rows:
        id_, name = row['id'], escape(row['name'])
        v = row['metrics']['turnout']
        delta = display_change(v['changePp'])
        path = escape(shape_by_key[GEOMETRY[int(id_)]], quote=True)
        shapes.append(f'<a href="#district-{id_}" data-district="{id_}" aria-label="{name}: {delta}" tabindex="-1"><path class="{bins(v["changePp"])}" d="{path}"></path><title>{name}: {delta}</title></a>')
        records.append(f'<tr><th scope="row"><a data-district="{id_}" href="#district-{id_}">{name}</a></th><td>{display_pct(v["2019"])}</td><td>{display_pct(v["2023"])}</td><td>{delta}</td></tr>')
        blocks = []
        for year, ob in row['years'].items():
            parties = ''.join(f'<li><span>{escape(t["party"])}</span><strong>{display_pct(t["sharePct"])}</strong></li>' for t in ob['tickets'])
            blocks.append(f'<div><h3>{year} · First round</h3><p><strong>{ob["ballots"]:,}</strong> ballots · {ob["registeredReported"]:,} registered at reporting stations</p><p>{ob["positive"]:,} positive votes</p><ul>{parties}</ul></div>')
        panels.append(f'<article class="cmp-district panel" id="district-{id_}"><h2 tabindex="-1">{name}</h2><div class="cmp-years">{"".join(blocks)}</div><a href="/local?d={id_}">Open 2023 sections and voting circuits</a></article>')
    options = ''.join(f'<option value="{r["id"]}">{escape(r["name"])}</option>' for r in rows)
    svgbox = f'{x1-2:.2f} {y1-2:.2f} {x2-x1+4:.2f} {y2-y1+4:.2f}'
    body = f'''
<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/countries">Countries</a><a href="/countries/arg">Argentina</a><span aria-current="page">Compare elections</span></nav>
<header><p class="eyebrow">Argentina · Presidential first rounds</p><h1>Compare elections</h1>
<p class="sub">October 2019 vs. October 2023. See where participation and vote share changed across the 24 electoral districts.</p>
<p class="cmp-notice">{NOTICE} <a href="#compare-method">Sources and method</a> · <a href="/argentina-history">Explore Argentina’s earlier elections</a></p></header>
{country_views("ARG", "Argentina", "compare")}
<div class="cmp-controls panel" hidden><div class="cmp-field"><label for="cmp-metric">Map measure</label><select id="cmp-metric"><option value="turnout">{METRICS["turnout"]}</option><option value="juntos">{METRICS["juntos"]}</option></select></div>
<div class="cmp-field"><label for="cmp-district">Electoral district</label><select id="cmp-district"><option value="">Choose a district</option>{options}</select></div>
<a id="cmp-jump" href="#cmp-details" hidden>View district results</a><button type="button" id="cmp-copy" hidden>Copy view link</button><span id="cmp-status" role="status"></span></div>
<div class="cmp-layout">
<section class="panel cmp-map" aria-labelledby="cmp-map-heading">
<h2 id="cmp-map-heading">Turnout change</h2>
<p>2023 minus 2019, in percentage points. Select a district on the map or in the table.</p>
<ul class="cmp-key" aria-label="Change in percentage points"><li class="down2">Below −5</li><li class="down1">−5 to below −1</li><li class="flat">−1 to +1</li><li class="up1">Above +1 to +5</li><li class="up2">Above +5</li></ul>
<svg viewBox="{svgbox}" aria-label="Map of Argentina's electoral districts; exact values in the adjacent table">{"".join(shapes)}</svg>
<p><small>Reference boundaries: Natural Earth. District geography, not street blocks.</small></p>
</section>
<section class="panel cmp-table" aria-labelledby="cmp-table-heading"><h2 id="cmp-table-heading">District changes</h2>
<div class="cmp-scroll" tabindex="0" role="region" aria-label="Scrollable results"><table>
<caption id="cmp-caption">{METRICS["turnout"]}</caption><thead><tr><th scope="col">District</th><th scope="col">2019</th><th scope="col">2023</th><th scope="col" id="cmp-sort-heading"><span>Change</span><button type="button" id="cmp-sort" hidden>Change</button></th></tr></thead>
<tbody>{"".join(records)}</tbody></table></div></section>
</div>
<section id="cmp-details" aria-label="District details">{"".join(panels)}</section>
<section id="compare-method" class="panel cmp-method"><h2>Sources and method</h2><p>{METHOD}</p>
<ul><li><a href="{SOURCES["2019"]["url"]}">DINE · 2019 general election</a></li><li><a href="{SOURCES["2023"]["url"]}">DINE · 2023 general election</a></li></ul>
<p><a download href="/compare-argentina.csv">Download comparison CSV</a> · <a href="/compare-argentina.json">Full results JSON</a> · <a href="/connect">Connect AI with MCP</a> · <a href="/compare/mex">Compare Mexico</a></p></section>'''
    page = page_shell('Compare elections in Argentina · Election Atlas',
                      'Compare Argentina’s 2019 and 2023 first-round presidential elections by district.',
                      '/compare', body, '<link rel="stylesheet" href="/compare-v1.css"><script defer src="/compare-v1.js"></script>' + COUNTRY_VIEW_ASSETS)
    (target / 'compare.html').write_text(page)
