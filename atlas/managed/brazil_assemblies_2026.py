"""2026 Brazilian state assembly and Federal District election archive."""

from collections import Counter
import csv
import hashlib
from html import escape
import json
from pathlib import Path
import re

from brazil_2026_states import AREAS
from brazil_chamber_2026 import DATE, ELECTED, FIELDS, RESULTS, TSE, VOTES

ROUTE = "/countries/bra/assemblies-2026"
DATA = Path(__file__).with_name("brazil-assemblies-2026.json")
SEAT_RULE = (
    "https://www.tse.jus.br/legislacao/compilada/res/2026/"
    "resolucao-no-23-748-de-26-de-fevereiro-de-2026"
)
SEATS = dict(
    zip(
        "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO".split(),
        (
            24,
            27,
            24,
            24,
            63,
            46,
            24,
            30,
            41,
            42,
            77,
            24,
            24,
            41,
            36,
            49,
            30,
            54,
            70,
            24,
            24,
            24,
            55,
            40,
            24,
            94,
            24,
        ),
        strict=True,
    )
)
REPORT_BASE = (
    "https://cdn.tse.jus.br/estatistica/sead/odsele/relatorio_resultado_totalizacao/"
    "Relatorio_Resultado_Totalizacao_2026_"
)
ROSTER_SHA = "556e06dcaf1cc6ba0a8853ca8e2a0313d2c24ae9435b6a957390956c1cc4c8c9"
AP_RECONCILIATION = (
    "Amapá’s nonfinal candidate records and the jurisdiction summary classify 11,044 rejected votes "
    "differently between annulled and under review. The combined rejected total reconciles. "
    "Candidate labels and summary totals are preserved as reported; the elected roster comes from SISTOT."
)


def validate(raw):
    areas = raw["areas"]
    if [a["area"] for a in areas] != list(SEATS):
        raise ValueError("Unexpected assembly jurisdiction coverage")
    party_seats = Counter()
    federation_seats = Counter()
    roster = []
    for a in areas:
        area, candidates = a["area"], a["candidates"]
        low, ap, df = area.lower(), area == "AP", area == "DF"
        office = "district_deputy" if df else "state_deputy"
        ballot = f"https://resultados.tse.jus.br/oficial/ele2026/6259/dados/{low}/{low}-c000{8 if df else 7}-e006259-u.json"
        report = f"{REPORT_BASE}{area}.zip"
        winners = [r for r in candidates if r["result"] in ELECTED]
        members = {p["party"]: p["federation"] for p in a["parties"]}
        pages = a["report_annex_pages"]
        if (
            a["office"] != office
            or a["seats"] != SEATS[area]
            or len(winners) != a["seats"]
            or a["ballot_source"] != ballot
            or a["seat_source"] != (report if ap else ballot)
            or a["report_url"] != report
            or not pages
            or pages != sorted(set(pages))
            or any(type(p) is not int or p < 1 for p in pages)
            or (ap and pages != [85])
            or a["ea20_status"] != ("reprocessing" if ap else "final")
            or any(
                not re.fullmatch(r"[0-9a-f]{64}", a[k])
                for k in ("ea20_sha256", "report_zip_sha256", "report_pdf_sha256")
            )
            or any(
                type(a[k]) is not int or a[k] < 0
                for k in (*FIELDS, "registered", "abstained")
            )
            or a["cast"] + a["abstained"] != a["registered"]
            or a["cast"]
            != sum(
                a[k]
                for k in ("valid", "blank", "null", "annulled", "annulled_under_review")
            )
            or a["valid"] != a["nominal"] + a["list_votes"]
            or len(members) != len(a["parties"])
            or sum(p["list_votes"] for p in a["parties"]) != a["list_votes"]
            or len({r["candidate_id"] for r in candidates}) != len(candidates)
            or len({r["number"] for r in candidates}) != len(candidates)
        ):
            raise ValueError(f"Assembly scope, totals or provenance mismatch: {area}")
        vote_status = Counter()
        for r in candidates:
            elected = r["result"] in ELECTED
            if (
                not re.fullmatch(r"\d{5}", r["number"])
                or not re.fullmatch(r"\d+", r["candidate_id"])
                or r["result"] not in RESULTS.values()
                or r["vote_status"] not in VOTES.values()
                or type(r["votes"]) is not int
                or r["votes"] < 0
                or members.get(r["party"]) != r["federation"]
                or (elected and r["vote_status"] != "valid")
                or (ap and not elected and r["result"] != "not_stated")
                or r["result_source"]
                != (("sistot" if elected else "") if ap else "ea20")
            ):
                raise ValueError(
                    f"Invalid assembly candidate row: {area}/{r['number']}"
                )
            vote_status[r["vote_status"]] += r["votes"]
        rejected = [
            a[k] - vote_status[k] for k in ("annulled", "annulled_under_review")
        ]
        if (
            vote_status["valid"] != a["nominal"]
            or (rejected != [-11044, 11044] if ap else min(rejected) < 0)
            or sum(p["all_list_votes"] for p in a["parties"])
            + vote_status["counted_as_list"]
            != a["list_votes"] + sum(rejected)
        ):
            raise ValueError(
                f"Assembly candidate and party vote totals mismatch: {area}"
            )
        for r in winners:
            party_seats[r["party"]] += 1
            if r["federation"]:
                federation_seats[r["federation"]] += 1
            roster.append(f"{area}:{r['candidate_id']}:{r['party']}")
    if (
        len(roster) != 1059
        or hashlib.sha256("\n".join(sorted(roster)).encode()).hexdigest() != ROSTER_SHA
    ):
        raise ValueError("SISTOT-cross-checked assembly roster changed")
    ordered = lambda c: dict(sorted(c.items(), key=lambda p: (-p[1], p[0])))
    return dict(
        country="BRA",
        date=DATE,
        seats_elected=len(roster),
        seats_by_office={"state_deputy": 1035, "district_deputy": 24},
        source_archive=TSE,
        seat_rule=SEAT_RULE,
        ap_reconciliation=AP_RECONCILIATION,
        totals={k: sum(a[k] for a in areas) for k in FIELDS},
        party_seats=ordered(party_seats),
        federation_seats=ordered(federation_seats),
        areas=[dict(a, name=AREAS[a["area"].lower()]) for a in areas],
    )


def table(label, columns, rows):
    headers = "".join(f'<th scope="col">{escape(c)}</th>' for c in columns)
    return (
        f'<div class="ct-table-wrap" role="region" tabindex="0" aria-label="{escape(label)}">'
        f"<table><caption>{escape(label)}</caption><thead><tr>{headers}</tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div>"
    )


def build_brazil_assemblies(target, shell, nav, assets):
    data = validate(json.loads(DATA.read_text(encoding="utf-8")))
    root = target / ROUTE.lstrip("/")
    root.parent.mkdir(parents=True, exist_ok=True)
    area_rows, details = [], []
    for a in data["areas"]:
        area, name = a["area"], a["name"]
        office = (
            "District deputy" if a["office"] == "district_deputy" else "State deputy"
        )
        area_rows.append(
            f'<tr><th scope="row"><a href="#state-{area}">{escape(name)}</a></th>'
            f"<td>{office}</td><td>{a['seats']}</td><td>{a['valid']:,}</td></tr>"
        )
        rows = []
        for c in a["candidates"]:
            if c["result"] in ELECTED:
                method = {
                    "quotient": "Electoral quotient",
                    "average": "Highest averages",
                }[c["result"]]
                rows.append(
                    f'<tr><th scope="row">{escape(c["candidate"])}</th><td>{escape(c["party"])}</td>'
                    f"<td>{escape(c['federation']) or 'None'}</td><td>{c['votes']:,}</td><td>{method}</td></tr>"
                )
        pages = ", ".join(map(str, a["report_annex_pages"]))
        sources = (
            f'<a href="{a["ballot_source"]}">{"Nonfinal" if area == "AP" else "Final"} TSE EA20 ballot snapshot</a> · '
            f'<a href="{a["report_url"]}">Official SISTOT elected roster, PDF {"p." if len(a["report_annex_pages"]) == 1 else "pp."} {pages} (ZIP)</a>'
        )
        note = f"<p>{escape(AP_RECONCILIATION)}</p>" if area == "AP" else ""
        details.append(
            f"<details open><summary>{escape(name)}: {a['seats']} elected</summary>"
            f'<p id="state-{area}">{office} · {a["cast"]:,} ballots · {a["valid"]:,} valid votes.</p>'
            + table(
                f"{name}: elected {office.lower()} candidates",
                ("Candidate", "Party", "Federation", "Candidate votes", "Allocation"),
                rows,
            )
            + f'<p>{sources}</p>{note}<p><a href="#assembly-jump">Back to jurisdictions</a></p></details>'
        )
    party_rows = [
        f'<tr><th scope="row">{escape(k)}</th><td>{n}</td></tr>'
        for k, n in data["party_seats"].items()
    ]
    body = f"""<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Brazil · Subnational legislatures</p>
<h1>2026 state and district assembly results</h1>
<p class="sub">1,035 state deputies in 26 states and 24 district deputies in the Federal District · 4 October 2026.</p>
</header>{nav}<p><a href="{ROUTE}.csv" download>Download candidate CSV</a> · <a href="{ROUTE}.json">Download results JSON</a></p>
<section class="ct-section"><h2 id="assembly-jump">Results by jurisdiction</h2>
{table("State and Federal District totals", ("Jurisdiction", "Office", "Seats", "Valid votes"), area_rows)}</section>
<section class="ct-section"><h2>Elected deputies</h2>{"".join(details)}</section>
<section class="ct-section"><h2>Seats by election-time party</h2>
<p>A federation competes together. Each elected deputy counts once in the party totals below. These are not current caucus memberships.</p>
{table("Subnational seats by party", ("Party", "Seats"), party_rows)}</section>
<section class="ct-section"><h2>Sources and method</h2>
<p>All 27 rosters were checked against the official SISTOT reports. Each jurisdiction elects its own deputies under open-list proportional representation; the national party totals simply add those local results.</p>
<p><a href="{TSE}">TSE Results Archive</a> · <a href="{SEAT_RULE}">TSE seat-allocation rule</a> ·
<a href="/countries/bra/chamber-2026">Separate federal Chamber results</a></p></section></div>"""
    css = '<link rel="stylesheet" href="/countries/profile-v2.css">' + assets
    root.with_suffix(".html").write_text(
        shell(
            "Brazil 2026 state and district assembly results · Election Atlas",
            "Official results for 1,059 state and district deputies.",
            ROUTE,
            body,
            css,
        ),
        encoding="utf-8",
    )
    root.with_suffix(".json").write_text(
        json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    columns = (
        "date",
        "area",
        "name",
        "office",
        "candidate_id",
        "number",
        "candidate",
        "party",
        "federation",
        "votes",
        "vote_status",
        "result",
        "result_source",
        "ballot_source",
        "seat_source",
        "ea20_status",
        "ea20_sha256",
        "report_url",
        "report_pdf_sha256",
    )
    with root.with_suffix(".csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for a in data["areas"]:
            writer.writerows(
                dict(a, date=DATE, **candidate) for candidate in a["candidates"]
            )
