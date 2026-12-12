"""Reproduce the assembly snapshot from 27 TSE JSON files and SISTOT archives.

Run with the downloaded files named as lowercase UF.json and UF.zip.
The matching first-round PDFs and text are derived in a temporary directory.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from pathlib import Path
from collections import Counter

controls = dict(
    zip(
        "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO".split(),
        [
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
        ],
    )
)
F = dict(
    cast="tv",
    valid="vv",
    nominal="vnom",
    list_votes="vl",
    blank="vb",
    null="tvn",
    annulled="van",
    annulled_under_review="vansj",
)
E = {"Eleito por QP": "quotient", "Eleito por média": "average"}
S = E | {"Suplente": "alternate", "Não eleito": "not_elected", "": "not_stated"}
V = {
    "Válido": "valid",
    "Válido (legenda)": "counted_as_list",
    "Anulado": "annulled",
    "Anulado sub judice": "annulled_under_review",
}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def reconcile(input_dir, scratch):
    if sys.flags.optimize:
        raise RuntimeError("Do not disable verification assertions")
    records = []
    for uf, seats in controls.items():
        a = uf.lower()
        path = input_dir / (a + ".json")
        zpath = input_dir / (a + ".zip")
        pdf = scratch / (a + ".pdf")
        txt = scratch / (a + ".txt")
        raw = json.loads(path.read_bytes())
        (office,) = raw["carg"]
        ap = uf == "AP"
        kind = "district_deputy" if uf == "DF" else "state_deputy"
        assert (
            raw["cdabr"],
            raw["ele"],
            raw["t"],
            raw["tpabr"],
            raw["s"]["pst"],
            raw["f"],
            office["cd"],
            int(office["nv"]),
        ) == (a, "6259", "1", "uf", "100,00", "o", "8" if uf == "DF" else "7", seats), (
            uf
        )
        assert (raw["and"], raw["tf"]) == (("p", "n") if ap else ("f", "s")), uf
        with ZipFile(zpath) as archive:
            (entry,) = [
                name
                for name in archive.namelist()
                if name.startswith("6259") and name.endswith(".pdf")
            ]
            pdf.write_bytes(archive.read(entry))
        subprocess.run(["pdftotext", "-layout", pdf, txt], check=True)
        reports = {}
        for i, page in enumerate(txt.read_text(encoding="utf-8").split("\f"), 1):
            if not ("Anexo XII - Resultado de votação - Eleitos(as)" in page):
                continue
            for n, v, st in re.findall(
                r"^\s*\*\s*(\d{5})\s*-\s+.+?\s{2,}([\d.]+)\s+Válido\s+Eleito por (QP|média)\s*$",
                page,
                re.M,
            ):
                assert n not in reports, (uf, n)
                reports[n] = (int(v.replace(".", "")), E["Eleito por " + st], i)
        assert len(reports) == seats, (uf, len(reports), seats)
        parties = []
        candidates = []
        matched = set()
        reported = set()
        for g in office["agr"]:
            fed = g["com"] if g["tp"] == "f" else ""
            for p in g["par"]:
                parties.append(
                    dict(
                        party=p["sg"],
                        federation=fed,
                        list_votes=int(p["tvtl"]),
                        all_list_votes=int(p["tval"]),
                    )
                )
                for c in p["cand"]:
                    n = c["n"]
                    votes = int(c["vap"])
                    winner = c["e"] == "s"
                    rank = S[c["st"]]
                    src = "" if ap else "ea20"
                    assert winner == (rank in E.values()), (uf, n)
                    if winner:
                        reported.add(n)
                    if n in reports:
                        rv, rr, _ = reports[n]
                        assert (rv, V[c["dvt"]]) == (votes, "valid"), (
                            uf,
                            n,
                            rv,
                            votes,
                            c["dvt"],
                        )
                        assert ap or rr == rank, (uf, n, rr, rank)
                        matched.add(n)
                        if ap:
                            rank, src = rr, "sistot"
                    elif ap:
                        rank = "not_stated"
                    candidates.append(
                        dict(
                            candidate_id=c["sqcand"],
                            number=n,
                            candidate=c["nmu"],
                            party=p["sg"],
                            federation=fed,
                            votes=votes,
                            vote_status=V[c["dvt"]],
                            result=rank,
                            result_source=src,
                        )
                    )
        assert matched == set(reports) and (
            (not reported) if ap else reported == matched
        ), (uf, reported ^ matched)
        totals = {k: int(raw["v"][v]) for k, v in F.items()}
        assert totals["cast"] + int(raw["e"]["a"]) == int(raw["e"]["esa"])
        assert (
            totals["cast"]
            == sum(
                totals[k]
                for k in ("valid", "blank", "null", "annulled", "annulled_under_review")
            )
            and totals["valid"] == totals["nominal"] + totals["list_votes"]
        ), (uf, totals)
        assert sum(p["list_votes"] for p in parties) == totals["list_votes"]
        n = Counter()
        for c in candidates:
            n[c["vote_status"]] += c["votes"]
        rejected = {k: totals[k] - n[k] for k in ("annulled", "annulled_under_review")}
        assert (
            n["valid"] == totals["nominal"]
            and (
                list(rejected.values()) == [-11044, 11044]
                if ap
                else min(rejected.values()) >= 0
            )
            and sum(p["all_list_votes"] for p in parties) + n["counted_as_list"]
            == totals["list_votes"] + sum(rejected.values())
        ), (uf, n, rejected, totals)
        url = f"https://resultados.tse.jus.br/oficial/ele2026/6259/dados/{a}/{a}-c000{office['cd']}-e006259-u.json"
        report = f"https://cdn.tse.jus.br/estatistica/sead/odsele/relatorio_resultado_totalizacao/Relatorio_Resultado_Totalizacao_2026_{uf}.zip"
        records.append(
            dict(
                area=uf,
                office=kind,
                seats=seats,
                ballot_source=url,
                seat_source=report if ap else url,
                ea20_sha256=sha(path),
                ea20_status="reprocessing" if ap else "final",
                report_url=report,
                report_zip_sha256=sha(zpath),
                report_pdf_sha256=sha(pdf),
                report_annex_pages=sorted({p for _, _, p in reports.values()}),
                registered=int(raw["e"]["esa"]),
                abstained=int(raw["e"]["a"]),
                **totals,
                parties=parties,
                candidates=sorted(
                    candidates,
                    key=lambda c: (
                        c["result"] not in E.values(),
                        -c["votes"],
                        c["candidate_id"],
                    ),
                ),
            )
        )
        print(uf, seats, len(candidates), records[-1]["report_annex_pages"])
    w = sorted(
        ":".join((r["area"], c["candidate_id"], c["party"]))
        for r in records
        for c in r["candidates"]
        if c["result"] in E.values()
    )
    print(
        "total",
        len(w),
        "candidates",
        sum(len(r["candidates"]) for r in records),
        "hash",
        hashlib.sha256("\n".join(w).encode()).hexdigest(),
        "votes",
        {k: sum(r[k] for r in records) for k in F},
    )
    return (
        '{"areas": [\n'
        + ",\n".join(
            json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in records
        )
        + "\n]}\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_dir", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as d:
        args.output.write_text(reconcile(args.input_dir, Path(d)), encoding="utf-8")
