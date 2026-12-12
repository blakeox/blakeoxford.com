# 2026 presidential source notes

Cabo Verde: the 20 November 2026 CNE gazette, Edital 02/EleiçãoPresidencial/2026, is transcribed by constituency from https://boe.incv.cv/Bulletins/DownloadAct?id=114872 (SHA-256 `01dc3498b9e15993d90d9e3fb739a3d45d48d49e69bed9ae335bcb4c2cecc6a2`). It contains ten domestic and three overseas constituencies. The candidate counts and all published national categories sum from the constituencies. Santiago Sul's published valid, blank and invalid counts sum to one more than its published voters; the same discrepancy appears nationally. Preserve the printed counts. The CNE's proclamation and a court's procedural rejection of a candidate challenge are linked on the result page.

Portugal: first-round and runoff counts are transcribed from the CNE's official gazette tables linked in the data. The runoff source explicitly identifies omissions and a net register discrepancy; published results are not adjusted here. Both candidate lists sum to the official valid-vote denominator. These results include overseas voters but do not establish official subnational presidential returns.

Brazil: both rounds use the final national TSE results files recorded with SHA-256 digests in `brazil-2026.json`. To reproduce, download each file, verify the digest, then flatten `carg[0].agr[].par[].cand[]`: the containing party supplies `sg`, and `sqcand`, `seq`, `nmu`, `vap`, `st`, and `dvt` give identity, ranking, ballot label, votes, outcome, and vote type. The files must be official and final for the national scope. Compare with the national `v` block before publishing. Technical null votes (`vnt`) are included in total null votes (`tvn`). No turnout percentage is calculated from the registered-voter total: TSE separately notes 39 duplicate temporary-transfer records. No subnational or congressional figures are implied.

### Brazil 2026 state-level presidential returns

`brazil-2026-states.json` records final TSE returns for the 26 states, the
Federal District and the separate overseas reporting area (ZZ), in both rounds.
Each record includes the exact official JSON URL and its SHA-256. The fixture
uses TSE field names (`vv` valid, `tv` cast, `vb` blank, `tvn` total null, `vnt`
technical null already included in total null). The candidate vote mapping is
keyed by TSE candidate ID (`sqcand`). The loader verifies the full roster, each
area’s ballot arithmetic, and per-candidate and ballot-category rollups to the
published national controls. This dataset does not include state offices or
municipal-level results.
