from copy import deepcopy
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from brazil_assemblies_2026 import (
    DATA,
    ELECTED,
    ROUTE,
    SEATS,
    build_brazil_assemblies,
    validate,
)


class BrazilAssembliesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(DATA.read_text(encoding="utf-8"))
        cls.data = validate(cls.raw)

    def test_offices_seats_and_source(self):
        d = self.data
        self.assertEqual(
            d["seats_by_office"], {"state_deputy": 1035, "district_deputy": 24}
        )
        self.assertEqual(d["seats_elected"], 1059)
        self.assertEqual(
            d["totals"],
            dict(
                cast=124768485,
                valid=112797447,
                nominal=105509886,
                list_votes=7287561,
                blank=6950848,
                null=4468267,
                annulled=61717,
                annulled_under_review=490206,
            ),
        )
        for a in d["areas"]:
            self.assertEqual(a["seats"], SEATS[a["area"]])
            self.assertEqual(
                a["office"], "district_deputy" if a["area"] == "DF" else "state_deputy"
            )
            self.assertEqual(
                len([c for c in a["candidates"] if c["result"] in ELECTED]), a["seats"]
            )
        ap = next(a for a in d["areas"] if a["area"] == "AP")
        self.assertEqual(
            (ap["ea20_status"], ap["annulled"], ap["annulled_under_review"]),
            ("reprocessing", 1734, 11441),
        )
        self.assertEqual(ap["report_annex_pages"], [85])
        self.assertEqual(
            sum(c["result_source"] == "sistot" for c in ap["candidates"]), 24
        )
        self.assertTrue(
            all(
                c["result"] == "not_stated"
                for c in ap["candidates"]
                if not c["result_source"]
            )
        )
        self.assertIn("11,044", d["ap_reconciliation"])

    def test_reject_drift(self):
        for area, key, value in [
            ("DF", "office", "state_deputy"),
            ("AP", "ea20_status", "final"),
            ("SP", "seats", 93),
            ("AP", "annulled", 12778),
            ("AP", "report_annex_pages", [84]),
        ]:
            d = deepcopy(self.raw)
            next(a for a in d["areas"] if a["area"] == area)[key] = value
            with self.assertRaises(ValueError):
                validate(d)
        d = deepcopy(self.raw)
        d["areas"][0]["candidates"][0]["candidate_id"] = "9900000000"
        with self.assertRaises(ValueError):
            validate(d)

    def test_download_parity_and_navigation(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            build_brazil_assemblies(
                root, lambda _title, _desc, _route, body, _css: body, "NAV", ""
            )
            page = root / ROUTE.lstrip("/")
            html = page.with_suffix(".html").read_text(encoding="utf-8")
            for area in SEATS:
                self.assertIn(f'href="#state-{area}"', html)
                self.assertRegex(
                    html,
                    rf'<details open><summary>[^<]+</summary><p id="state-{area}">',
                )
            for term in (
                "District deputy",
                "Nonfinal TSE EA20",
                "11,044",
                "/countries/bra/chamber-2026",
            ):
                self.assertIn(term, html)
            self.assertEqual(
                json.loads(page.with_suffix(".json").read_text(encoding="utf-8")),
                self.data,
            )
            with page.with_suffix(".csv").open(encoding="utf-8", newline="") as f:
                actual = [
                    (
                        r["area"],
                        r["office"],
                        r["candidate_id"],
                        int(r["votes"]),
                        r["result_source"],
                    )
                    for r in csv.DictReader(f)
                ]
            expect = [
                (
                    a["area"],
                    a["office"],
                    r["candidate_id"],
                    r["votes"],
                    r["result_source"],
                )
                for a in self.data["areas"]
                for r in a["candidates"]
            ]
            self.assertEqual(len(actual), 11078)
            self.assertEqual(actual, expect)
