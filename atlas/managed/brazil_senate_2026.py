"""Official 2026 Brazil Senate returns. One contest per state or Federal District."""
import csv
import hashlib
from html import escape
import json
from pathlib import Path
import re

from brazil_2026_states import AREAS

ROUTE = '/countries/bra/senate-2026'
DATE = '2026-10-04'
TSE = 'https://dadosabertos.tse.jus.br/pt_BR/dataset/resultados-2026'
SENATE = ('https://www12.senado.leg.br/noticias/materias/2026/10/04/'
          'conheca-os-54-senadores-eleitos-neste-domingo')
DATA = Path(__file__).with_name('brazil-senate-2026.json')
FIELDS = dict(selections='tv', valid='vv', blank='vb', null='tvn',
              annulled='van', annulled_under_review='vansj', technical_null_included='vnt')
BUCKETS = {'Válido': 'valid', 'Anulado': 'annulled', 'Anulado sub judice': 'annulled_under_review'}
DOMESTIC = tuple(a.upper() for a in AREAS if a != 'zz')


def source(area):
    a = area.lower()
    return f'https://resultados.tse.jus.br/oficial/ele2026/6259/dados/{a}/{a}-c0005-e006259-u.json'


def extract(raw_dir):
    areas = []
    for area in DOMESTIC:
        url = source(area)
        raw = (raw_dir / url.rsplit('/', 1)[-1]).read_bytes()
        d = json.loads(raw)
        office, = d['carg']
        if (d['cdabr'].upper(), d['tpabr'], d['ele'], d['t'], d['f'], d['tf'], d['and'],
                d['s']['pst'], office['cd'], d['v']['vsan']) != (
                area, 'uf', '6259', '1', 'o', 's', 'f', '100,00', '5', '0'):
            raise ValueError(f'Not final official Senate data: {area}')
        candidates = [
            dict(candidate_id=c['sqcand'], number=c['n'], candidate=c['nmu'], party=p['sg'],
                 votes=int(c['vap']), status=BUCKETS[c['dvt']], elected=c['st'] == 'Eleito')
            for g in office['agr'] for p in g['par'] for c in p['cand']
        ]
        areas.append(dict(area=area, source=url, sha256=hashlib.sha256(raw).hexdigest(),
            voters=int(d['e']['esa']), participated=int(d['e']['c']), abstained=int(d['e']['a']),
            **{k: int(d['v'][v]) for k, v in FIELDS.items()},
            candidates=sorted(candidates, key=lambda c: (c['status'] != 'valid', -c['votes'], c['candidate_id']))))
    return {'areas': areas}


def validate(raw):
    areas = raw['areas']
    if tuple(a['area'] for a in areas) != DOMESTIC:
        raise ValueError('Incorrect Senate geographic roster')
    for a in areas:
        area = a['area']
        c = a['candidates']
        valid = [r for r in c if r['status'] == 'valid']
        if (a['source'] != source(area) or not re.fullmatch(r'[0-9a-f]{64}', a['sha256']) or
                any(type(a[key]) is not int or a[key] < 0 for key in (*FIELDS, 'voters', 'participated', 'abstained')) or
                a['participated'] + a['abstained'] != a['voters'] or 2 * a['participated'] != a['selections'] or
                a['selections'] != sum(a[k] for k in ('valid', 'blank', 'null', 'annulled', 'annulled_under_review')) or
                a['technical_null_included'] > a['null'] or not a['valid'] or
                any(type(r['votes']) is not int or r['votes'] < 0 or r['status'] not in BUCKETS.values()
                    or type(r['elected']) is not bool for r in c) or
                len({r['candidate_id'] for r in c}) != len(c) or
                any(sum(r['votes'] for r in c if r['status'] == key) != a[key] for key in BUCKETS.values()) or
                len(valid) < 3 or valid != sorted(valid, key=lambda r: (-r['votes'], r['candidate_id'])) or
                [r for r in c if r['elected']] != valid[:2] or valid[1]['votes'] <= valid[2]['votes']):
            raise ValueError(f'Senate totals or elected status do not reconcile: {area}')
    return dict(country='BRA', office='federal_senator', date=DATE, seats_elected=54,
                source_archive=TSE, source_roster=SENATE,
                areas=[dict(a, name=AREAS[a['area'].lower()], seats_elected=2) for a in areas])


def build_brazil_senate(target, shell, nav, assets):
    data = validate(json.loads(DATA.read_text(encoding='utf-8')))
    root = target / ROUTE.lstrip('/')
    root.parent.mkdir(parents=True, exist_ok=True)
    summary, details = [], []
    for a in data['areas']:
        area, name = a['area'], escape(a['name'])
        def elected_label(c):
            return f'{escape(c["candidate"])} ({escape(c["party"])})'
        first, second, third = a['candidates'][:3]
        margin = second['votes'] - third['votes']
        summary.append(f'<tr><th scope="row"><a href="#state-{area}">{name}</a></th>'
                       f'<td>{elected_label(first)}</td><td>{elected_label(second)}</td><td>{margin:,}</td></tr>')
        rows = []
        for c in a['candidates']:
            share = f'{100 * c["votes"] / a["valid"]:.2f}%' if c['status'] == 'valid' else 'Not counted'
            status = {'valid': 'Elected' if c['elected'] else 'Not elected', 'annulled': 'Annulled',
                      'annulled_under_review': 'Annulled under review'}[c['status']]
            rows.append(f'<tr><th scope="row">{escape(c["candidate"])}</th><td>{escape(c["party"])}</td>'
                        f'<td>{c["votes"]:,}</td><td>{share}</td><td>{status}</td></tr>')
        details.append(f'<details><summary>{name} candidate totals</summary>'
            f'<p id="state-{area}">{a["participated"]:,} voters participated · {a["selections"]:,} Senate selections · '
            f'{a["valid"]:,} valid · {a["blank"]:,} blank · {a["null"]:,} null · {a["annulled"]:,} annulled · '
            f'{a["annulled_under_review"]:,} annulled under review</p>'
            f'<div class="ct-table-wrap" tabindex="0" role="region" aria-label="{name} Senate results"><table>'
            f'<caption>{name} Senate candidate totals</caption><thead><tr><th scope="col">Candidate</th>'
            '<th scope="col">Party</th><th scope="col">Selections</th><th scope="col">Valid share</th>'
            f'<th scope="col">Result</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
            f'<p><a href="{a["source"]}">Official TSE results file: {name}</a></p></details>')
    body = f"""<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Brazil · National legislature</p>
<h1>2026 Senate election results</h1><p class="sub">54 seats across 26 states and the Federal District · 4 October 2026.</p>
</header>{nav}<p><a href="{ROUTE}.csv" download>Download CSV</a> · <a href="{ROUTE}.json">Download JSON</a></p>
<section class="ct-section"><h2>Elected senators by state</h2><div class="ct-table-wrap" tabindex="0" role="region"
aria-label="Senate seats by state"><table><caption>Two seats per state or Federal District</caption><thead><tr>
<th scope="col">Area</th><th scope="col">First elected</th><th scope="col">Second elected</th>
<th scope="col">Second seat margin</th></tr></thead><tbody>{''.join(summary)}</tbody></table></div></section>
<section class="ct-section"><h2>Candidate totals</h2>{''.join(details)}</section>
<section class="ct-section"><h2>Sources and scope</h2>
<p>This is the federal Senate, not an election for state assemblies. Voters had two Senate selections, so valid shares
are shares of valid selections, not shares of people. The second-seat margin is the vote gap between the second and
third valid candidates. The other 27 Senate seats were not contested in this election.</p>
<p><a href="{TSE}">Official TSE results archive</a> · <a href="{SENATE}">Federal Senate elected roster</a></p>
</section></div>"""
    css = '<link rel="stylesheet" href="/countries/profile-v2.css">' + assets
    root.with_suffix('.html').write_text(shell('Brazil 2026 Senate election results · Election Atlas',
        'Official results for 54 Brazilian Senate seats across 27 jurisdictions.', ROUTE, body, css), encoding='utf-8')
    root.with_suffix('.json').write_text(json.dumps(data, ensure_ascii=False) + '\n', encoding='utf-8')
    with root.with_suffix('.csv').open('w', encoding='utf-8', newline='') as f:
        cols = ('date', 'area', 'name', 'candidate_id', 'number', 'candidate', 'party', 'votes', 'status', 'elected',
                'voters', 'participated', 'abstained', *FIELDS, 'source', 'sha256')
        writer = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
        writer.writeheader()
        for a in data['areas']:
            for c in a['candidates']:
                writer.writerow(dict(a, date=DATE, **c))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw_dir', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    raw = extract(args.raw_dir)
    validate(raw)
    args.output.write_text('{"areas": [\n' +
        ',\n'.join(json.dumps(a, ensure_ascii=False, separators=(',', ':')) for a in raw['areas']) +
        '\n]}\n', encoding='utf-8')
