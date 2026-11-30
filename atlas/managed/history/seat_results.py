"""Election-time legislative seat allocations, separate from chamber membership."""
from datetime import date
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit

STATUSES = {
    'official_provisional': 'Official provisional distribution',
    'official_allocation': 'Official allocation',
}
SEAT_GAPS = {
    'CUB': 'The indexed 2023 Assembly ballot had one nominated candidate per seat; it is not comparable to a multiparty seat allocation.',
    'HTI': 'The indexed 2015 legislative cycle had disputed and incomplete rounds. The Atlas does not currently provide a reconciled nationwide party allocation.',
}
RESULTS = json.loads(Path(__file__).with_name('congress-seats.json').read_text(encoding='utf-8'))


def validate(congress):
    """Reject duplicate, unverified, or arithmetically incomplete allocations."""
    for code, entries in RESULTS.items():
        contests = {item['date']: item for item in congress[code]['contests']}
        seen = set()
        for result in entries:
            when, chamber = result['date'], result['chamber']
            key = (date.fromisoformat(when), chamber)
            seats, size = result['seats_at_stake'], result['chamber_size']
            parties = result['party_seats']
            if key in seen or chamber not in ('lower', 'upper') or contests[when].get(chamber) != seats:
                raise ValueError(f'{code} {key}: results must match a unique documented contest')
            seen.add(key)
            if (type(seats) is not int or type(size) is not int or not 0 < seats <= size
                or any(type(row['seats_won']) is not int or row['seats_won'] < 1 for row in parties)
                or sum(row['seats_won'] for row in parties) != seats
                or any(not row['party'].strip() for row in parties)
                or len({row['party'].strip().casefold() for row in parties}) != len(parties)):
                raise ValueError(f'{code} {key}: incomplete or duplicate party seat allocation')
            urls = [result['source_url']]
            for key in ('definitive_returns_url', 'corroboration_url'):
                if key in result:
                    urls.append(result[key])
            if (result['result_status'] not in STATUSES or not result['source'].strip()
                or any((parts := urlsplit(url)).scheme != 'https' or not parts.hostname for url in urls)):
                raise ValueError(f'{code} {key}: missing or invalid source metadata')


def render_seat_results(results, date_text):
    if not results:
        return ''
    cards = []
    for result in results:
        title = escape(result['chamber_name'])
        status = STATUSES[result['result_status']]
        when = escape(date_text(result['date']))
        rows = ''.join(
            f'<tr><th scope="row">{escape(row["party"])}</th><td>{row["seats_won"]:,}</td></tr>'
            for row in result['party_seats']
        )
        further = ''
        if result.get('definitive_returns_url'):
            further = f' · <a href="{escape(result["definitive_returns_url"])}">Definitive election records</a>'
        if result.get('corroboration_url'):
            further += f' · <a href="{escape(result["corroboration_url"])}">Independent institutional reference</a>'
        cards.append(f'''<article class="hist-method panel">
<h3>{title} · {when}</h3>
<p class="hist-kind">{status}</p>
<dl class="hist-figures"><div><dt>Seats at stake</dt><dd>{result['seats_at_stake']:,}</dd></div>
<div><dt>Full chamber size</dt><dd>{result['chamber_size']:,}</dd></div></dl>
<div class="hist-table-scroll">
<table><caption>{title}: seats won in this election</caption>
<thead><tr><th scope="col">Party or electoral group</th><th scope="col">Seats won</th></tr></thead>
<tbody>{rows}</tbody></table></div>
<p>{escape(result['note'])}</p>
<p class="timeline-source"><a href="{escape(result['source_url'])}">{escape(result['source'])}</a>{further}</p>
</article>''')
    return ('<section class="hist-era" id="seat-results"><h2>Seat results by party</h2>'
            '<p>These figures show seats won in a particular election, not later caucus membership or control.</p>'
            + ''.join(cards) + '</section>')
