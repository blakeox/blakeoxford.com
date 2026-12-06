"""Build the certified 2022 Cusco runoff province section and downloads."""
import csv
from html import escape
import json
from pathlib import Path

SOURCE = Path(__file__).with_name('peru-cusco-2022.json')
PARTIES = ('somos_peru', 'inka_pachakuteq')


def export_cusco(archive, summarize_ballots):
    data = json.loads(SOURCE.read_text(encoding='utf-8'))
    data['regional'] = summarize_ballots(data['regional'], *PARTIES)
    data['provinces'] = [summarize_ballots(row, *PARTIES) for row in data['provinces']]
    out = archive.with_name(archive.name + '-2022-cusco')
    out.with_suffix('.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with out.with_suffix('.csv').open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=['election_date', 'province_code_system', 'code', 'name',
            *PARTIES, 'null', 'blank', 'valid', 'cast', 'somos_peru_share_pct', 'inka_pachakuteq_share_pct',
            'proclamation_mirror'])
        writer.writeheader()
        for row in data['provinces']:
            writer.writerow(dict(row, election_date=data['election_date'], province_code_system=data['province_code_system'],
                                 proclamation_mirror=data['proclamation_mirror']))
    return data


def render_cusco(data, route):
    region = data['regional']
    rows = []
    for row in data['provinces']:
        votes = ''.join(f'<td>{row[key]:,} ({row[key + "_share_pct"]:.2f}%)</td>' for key in PARTIES)
        ballots = ''.join(f'<td>{row[key]:,}</td>' for key in ('valid', 'blank', 'null', 'cast'))
        rows.append(f'<tr><th scope="row">{escape(row["name"])}</th>{votes}{ballots}</tr>')
    total = ''.join(f'<td>{region[key]:,}</td>' for key in (*PARTIES, 'valid', 'blank', 'null', 'cast'))
    return f'''<section class="ct-section" aria-labelledby="cusco-2022">
<h2 id="cusco-2022">Cusco’s 2022 runoff by province</h2>
<p>Somos Perú won {region["somos_peru"]:,} votes ({region["somos_peru_share_pct"]:.2f}%) across the region. Inka Pachakuteq won Cusco province and La Convención. Cusco province is one of the region’s {len(rows)} provinces.</p>
<div class="ct-table-wrap ct-table" role="region" aria-label="Cusco province vote totals" tabindex="0"><table>
<caption>Certified votes, December 4, 2022. Percentages use valid votes, excluding blanks and nulls.</caption>
<thead><tr><th scope="col">Province</th><th scope="col">Somos Perú</th><th scope="col">Inka Pachakuteq</th>
<th scope="col">Valid</th><th scope="col">Blank</th><th scope="col">Null</th><th scope="col">Cast</th></tr></thead>
<tbody>{''.join(rows)}</tbody><tfoot><tr><th scope="row">Region total</th>{total}</tr></tfoot>
</table></div>
<p><a href="{escape(data['proclamation_mirror'], quote=True)}">Cusco electoral jury proclamation, §§6.1–6.2 (mirrored copy)</a> ·
<a href="{route}-2022-cusco.csv" download>Download province results CSV</a> ·
<a href="{route}-2022-cusco.json">View province data and sources (JSON)</a></p></section>'''
