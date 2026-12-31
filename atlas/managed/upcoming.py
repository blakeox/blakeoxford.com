"""Source-backed, selected election dates, distinct from certified results."""
from calendar import monthrange
from datetime import date
from html import escape
from peru_governors import ROUTE as PER_GOVERNORS_ROUTE
from subnational.mexico_state_2027 import DATE as MEX_STATE_DATE, ROUTE as MEX_STATE_ROUTE
import json

LABELS = {'scheduled': 'Official schedule', 'preliminary': 'Preliminary date',
          'statutory': 'Statutory estimate', 'announced': 'Authority-announced date'}
COUNTRIES = {
    'BLZ': ('Belize', 'Central America'),
    'PER': ('Peru', 'South America'), 'SLV': ('El Salvador', 'Central America'),
    'CRI': ('Costa Rica', 'Central America'), 'MEX': ('Mexico', 'Mexico'), 'GTM': ('Guatemala', 'Central America'),
    'HTI': ('Haiti', 'Selected Caribbean'), 'ARG': ('Argentina', 'South America'),
    'COL': ('Colombia', 'South America'), 'ESP': ('Spain', 'Iberian peers'),
    'PRT': ('Portugal', 'Iberian peers'),
}
CEP = 'https://cephaiti.ht/wp-content/uploads/2026/11/NOTE-83-word.pdf'
CNE = 'https://www.cne.pt/content/calendario'
SANTA_FE_DECREE = 'https://www.paralelo28.com.ar/wp-content/uploads/2026/12/DEC-2026-00002759-APPSF-PE.pdf#page=3'
EVENTS = (
    ('per-regional-runoffs', 'PER', 'Regional runoffs', '2026-12-06', None, 'scheduled',
     'JNE Resolution 4844-2026-JNE', 'https://busquedas.elperuano.pe/dispositivo/NL/2579707-1',
     'JNE confirms 15 regions; the runoff is held where no ticket reached 30% of valid votes.'),
    ('slv-general', 'SLV', 'Presidential, legislative and municipal elections', '2027-02-28', None, 'scheduled',
     'TSE official call', 'https://tse.gob.sv/publico/prensa/388', 'Domestic polling day; remote voting opens earlier.'),
    ('blz-municipal', 'BLZ', 'Municipal elections', '2027-03-03', None, 'announced',
     'Elections and Boundaries Department', 'https://elections.gov.bz/',
     'The election authority lists this date. The writ and nomination notice have not been verified here.'),
    ('mex-legislative-local', 'MEX', 'Federal Chamber and concurrent local elections', MEX_STATE_DATE, None, 'scheduled',
     'INE federal election calendar', 'https://ine.mx/elecciones-2027/', 'All 500 federal Chamber seats are up. This is not a presidential election.'),
    ('gtm-general', 'GTM', 'General election and Central American Parliament', '2027-06-27', None, 'preliminary',
     'TSE preliminary calendar', 'https://tse.org.gt/images/2026/11/Cronograma_preliminar.pdf', 'The tribunal has not finalized the polling or presidential runoff date.'),
    ('hti-first', 'HTI', 'Presidential and legislative first round', '2027-07-18', None, 'scheduled',
     'CEP revised calendar briefing', CEP, 'Official revised plan, subject to subsequent calendar changes.'),
    ('hti-second', 'HTI', 'Second round and local elections', '2027-10-04', None, 'scheduled',
     'CEP revised calendar briefing', CEP, 'Runoffs where needed and elections for local authorities.'),
    ('arg-neuquen-general-2027', 'ARG', 'Neuquén provincial elections', '2027-02-14', None, 'scheduled',
     'Neuquén Decree 1860/2026', 'https://boficial.neuquen.gov.ar/LeyesDecretosDetalle?Id=426435',
     'Governor and vice governor, 35 provincial deputies, and designated municipal and school-district offices.'),
    ('arg-chubut-general-2027', 'ARG', 'Chubut provincial elections', '2027-03-21', None, 'scheduled',
     'Chubut Decree 1872/2026', 'https://electoralchubut.gob.ar/wp-content/uploads/2026/11/DTO-1872.pdf',
     'Governor and vice governor, 27 provincial deputies, judicial council representatives in three constituencies, and rural commune offices. Municipalities may opt in.'),
    ('arg-tucuman-general-2027', 'ARG', 'Tucumán provincial elections', '2027-05-09', None, 'scheduled',
     'Tucumán Provincial Electoral Board Resolution 11/2026', 'https://boletin.tucuman.gov.ar/Aviso/Detalle/620054/2',
     'Governor and vice governor, provincial legislators, mayors, councilors and commune commissioners.'),
    ('arg-salta-general-2027', 'ARG', 'Salta provincial elections', '2027-05-16', None, 'scheduled',
     'Salta Decree 762/2026', 'https://boletinoficialsalta.gob.ar/instrumento.php?cXdlcnR5dGFibGE9RHw3NjIvMjYmZGF0YT0yMjMwOXF3ZXJ0eQ=%3D',
     'Governor and vice governor, provincial senators and deputies in listed departments, selected municipal contests, and charter delegates for Rivadavia Banda Sur.'),
    ('arg-santa-fe-paso-2027', 'ARG', 'Santa Fe provincial and selected municipal primaries (PASO)', '2027-04-18', None, 'scheduled',
     'Santa Fe Decree 2759/2026, arts. 2–3 (facsimile)', SANTA_FE_DECREE,
     'Open, simultaneous and compulsory primaries for governor and vice governor, 50 provincial deputies, 19 provincial senators and selected municipal offices.'),
    ('arg-santa-fe-general-2027', 'ARG', 'Santa Fe provincial and selected municipal elections', '2027-06-13', None, 'scheduled',
     'Santa Fe Decree 2759/2026, art. 1 (facsimile)', SANTA_FE_DECREE,
     'Provincial general election for governor and vice governor, 50 deputies and one senator per department (19). Selected municipal contests are concurrent.'),
    ('arg-general', 'ARG', 'National elections', '2027-10-24', None, 'statutory',
     'National Electoral Code, art. 53', 'https://www.argentina.gob.ar/normativa/nacional/ley-19945-19442/actualizacion',
     'Fourth Sunday in October under the current code. This is not a formal election call.'),
    ('col-territorial', 'COL', 'Territorial elections', '2027-10-31', None, 'scheduled',
     'Registraduría Resolution 12338', 'https://www.registraduria.gov.co/Resolucion-12338-del-20-de-octubre-de-2026.html',
     'Governors, mayors, departmental assemblies, councils and local boards.'),
    ('esp-parliament', 'ESP', 'Congress of Deputies and Senate elections', '2026-11-29', None, 'scheduled',
     'Official call (BOE)', 'https://www.boe.es/buscar/doc.php?id=BOE-A-2026-20742',
     'Polling has passed; the official count and proclamation are separate steps. Results are not reported here.'),
    ('esp-local', 'ESP', 'Ordinary municipal elections', '2027-05-23', None, 'statutory',
     'BOE electoral law, art. 42.3', 'https://www.boe.es/buscar/pdf/1985/BOE-A-1985-11672-consolidado.pdf#page=21',
     'Fourth Sunday in May under the ordinary statutory cycle, not a formal election call.'),
    ('prt-parish', 'PRT', 'Select parish assembly by-elections', '2027-01-10', None, 'scheduled',
     'CNE official notice list', 'https://www.cne.pt/content/eleicoes-referendos',
     'Ferreira do Alentejo, Paçô and Rapoula do Côa. Not a national or general local election.'),
    ('prt-midoes-parish-2027', 'PRT', 'Midões parish assembly by-election', '2027-02-28', None, 'scheduled',
     'CNE official call (Despacho 15408/2026)', 'https://www.cne.pt/content/af-de-midoes-tabuacoimbra',
     'Midões parish, municipality of Tábua, Coimbra district; CNE electoral calendar approved 29 December 2026. Not a national or general local election.'),
    ('cri-municipal', 'CRI', 'Municipal elections', '2028-02-06', None, 'announced',
     'TSE notice, final sentence', 'https://www.tse.go.cr/comunicado1202.html#:~:text=Las%20Elecciones%20Municipales%20se%20celebrar%C3%A1n%20el%20domingo%206%20de%20febrero%20de%202028%20en%20los%2084%20cantones%20del%20pa%C3%ADs',
     'The final sentence of the August 3, 2026 TSE notice gives the polling day for all 84 cantons. This is not the formal election call.'),
    ('prt-azores', 'PRT', 'Azores regional legislature', '2028-09', '2028-10', 'preliminary',
     'CNE indicative calendar', CNE, 'September–October window; no polling day has been announced.'),
)

FIELDS = ('id', 'country_code', 'title', 'date', 'through', 'confidence',
          'authority', 'source_url', 'note')


def entries():
    rows = []
    for record in EVENTS:
        row = dict(zip(FIELDS, record, strict=True))
        code = row['country_code']
        row['country'], row['region'] = COUNTRIES[code]
        row['profile'] = ('/iberia/' if row['region'] == 'Iberian peers' else '/countries/') + code.lower()
        if row['id'] == 'per-regional-runoffs':
            row['detail_url'], row['detail_label'] = PER_GOVERNORS_ROUTE, 'Runoff roster'
        if row['id'] == 'mex-legislative-local':
            row['detail_url'], row['detail_label'] = MEX_STATE_ROUTE, 'State contest roster'
        row['precision'] = 'month' if row['through'] else 'day'
        rows.append(row)
    return sorted(rows, key=lambda row: (row['date'], row['id']))


def format_date(row):
    if row['precision'] == 'day':
        return date.fromisoformat(row['date']).strftime('%b %d, %Y').replace(' 0', ' ')
    first, last = (date.fromisoformat(row[key] + '-01') for key in ('date', 'through'))
    return f'{first:%b}–{last:%b %Y}'


def card(row):
    day = escape(row['date'])
    detail = f' · <a href="{row["detail_url"]}">{escape(row["detail_label"])}</a>' if row.get('detail_url') else ''
    return f'''<article id="{escape(row['id'])}" class="panel up-card" data-event
 data-region="{escape(row['region'])}" data-year="{day[:4]}" data-confidence="{row['confidence']}" data-until="{escape(row['through'] or day)}">
 <p class="up-meta"><time datetime="{day}">{format_date(row)}</time> · <span class="up-confidence">{LABELS[row['confidence']]}</span></p>
 <h3>{escape(row['country'])}: {escape(row['title'])}</h3><p>{escape(row['note'])}</p>
 <p class="up-links"><a href="{escape(row['source_url'], quote=True)}">{escape(row['authority'])}</a>
 <a href="{row['profile']}">{escape(row['country'])} profile</a>{detail}</p></article>'''


def build_upcoming(target, page_shell):
    rows = entries()
    today = date.today().isoformat()
    def active(row):
        if not row['through']:
            return row['date'] >= today
        year, month = map(int, row['through'].split('-'))
        return date(year, month, monthrange(year, month)[1]).isoformat() >= today
    future = [row for row in rows if active(row)]
    past = [row for row in rows if not active(row)]
    next_vote = next((row for row in future if row['confidence'] == 'scheduled'), None)
    hero_link = '' if not next_vote else f'<a data-next-vote href="#{next_vote["id"]}">Next officially scheduled: {escape(next_vote["country"])} · {format_date(next_vote)}</a>'
    region_opts = ''.join(f'<option>{escape(name)}</option>' for name in dict.fromkeys(region for _,region in COUNTRIES.values()))
    year_opts = ''.join(f'<option>{year}</option>' for year in sorted({row['date'][:4] for row in rows}))
    confidence_opts = ''.join(f'<option value="{key}">{label}</option>' for key,label in LABELS.items())
    body = f'''<div class="up-page"><header><p class="eyebrow">Election calendar</p>
<h1>Upcoming elections</h1><p class="sub">Selected dates across Latin America, with Spain and Portugal as comparison peers.</p>
<p class="up-next">{hero_link}</p><p><a href="/elections">Recent results</a> · <a href="/upcoming.json">Calendar data (JSON)</a></p></header>
<form class="panel up-filter" hidden><div class="up-field"><label for="up-region">Region</label><select id="up-region" data-filter="region"><option value="">All regions</option>{region_opts}</select></div>
<div class="up-field"><label for="up-year">Year</label><select id="up-year" data-filter="year"><option value="">All years</option>{year_opts}</select></div>
<div class="up-field"><label for="up-confidence">Date confidence</label><select id="up-confidence" data-filter="confidence"><option value="">All dates</option>{confidence_opts}</select></div>
<button type="reset">Reset</button><p role="status" aria-live="polite"></p></form>
<section aria-labelledby="up-events"><h2 id="up-events">Future voting dates</h2><p class="panel up-empty" hidden>No elections match these filters.</p>
<div class="up-grid">{''.join(map(card, future))}</div></section>
<details class="panel up-archive" {'open' if past else ''}><summary>Past scheduled dates <span>Not a results list</span></summary>
<div class="up-grid">{''.join(map(card, reversed(past)))}</div></details>
<section class="panel up-method"><h2>How to read the calendar</h2><p>Official schedules may still change. An authority-announced date comes from the election authority, but is not itself a formal call. Preliminary dates come from an indicative calendar and may represent a window. Statutory dates are estimates from current election law, not an official call. This is a selected calendar; no entry does not mean no election.</p></section></div>'''
    assets = '<link rel="stylesheet" href="/upcoming-v1.css"><script defer src="/upcoming-v1.js"></script>'
    (target / 'upcoming.html').write_text(page_shell('Upcoming elections · Election Atlas',
        'Official, preliminary and estimated voting dates across Latin America and the Iberian peers.',
        '/upcoming', body, assets), encoding='utf-8')
    (target / 'upcoming.json').write_text(json.dumps({'coverage': 'selected_election_dates',
        'confidence': LABELS, 'events': rows}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
