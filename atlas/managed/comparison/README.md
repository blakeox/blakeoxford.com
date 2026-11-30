# Argentina first-round comparison
This deliberately uses the same DINE source type for both years, not certified CNE national results mixed with provisional district tallies. It compares the 23 provinces and Buenos Aires City. Nation-wide totals, overseas and special rolls, the primaries, and the runoff are outside the comparison. There is no street-block or individual inference. Natural Earth reference boundaries use district names crosswalked to DINE codes, not polling-station geometries.

Raw general-election archives:
- [2019](https://www.argentina.gob.ar/sites/default/files/2019-provisorios_generales.zip)
- [2023](https://www.argentina.gob.ar/sites/default/files/2023_generales_1.zip)
- [DINE field definitions](https://www.argentina.gob.ar/sites/default/files/preservacionresultadoselectorales_1.0.7.pdf)

From `atlas/managed/comparison`, regenerate the checked-in snapshot with `python3 aggregate.py 2019.zip 2023.zip > argentina-dine.json` (put the large ZIPs outside Git). The ZIP checksums are in the snapshot. The loader filters ordinary domestic stations using `padron_tipo=NORMAL`, `mesa_tipo=NATIVOS`, presidential office and the two general election dates, and sums all source counts for ballots at those stations. This retains the source's reported COMANDO category where it occurs on ordinary station rows, but does not add special-roll rows. It counts station electors once per district/section/circuit/station. Electoral IDs are checked against the published names, not reused for lower levels across years. The denominator for vote share is positive ticket votes, not ballots. Shared-label Juntos por el Cambio comparison is a label-level change, not a claim of identical candidates, coalition membership, or voters.

The static turnout map and full district details work without JavaScript. The enhanced page adds a selectable measure and shareable district view. JSON, CSV and the read-only `argentina_election_comparison` MCP tool share the same calculated metrics. The CSV includes one row per district and series.

## Mexico 2018 vs. 2024 presidential elections

The published [INE district-count reports](https://www.ine.mx/computos-distritales/) provide one
JSON per federal entity for each of the presidential general elections. Download
`https://computos{year}.ine.mx/assets/JSON/PRESIDENTE/ESTATAL/Presidente_ESTATAL_{entity}.json`
for each entity ID 1–32 under the respective `raw/2018/` and `raw/2024/` directories;
then run `python comparison/aggregate_mexico.py raw > comparison/mexico-ine.json`.
The normalization validates source completeness, candidate-plus-other count reconciliation,
and INE turnout rounding. The embedded SHA-256 per year and entity pins the source snapshots.
The 2024 entity totals reconcile to the [final INE district-count summary](https://igualdad.ine.mx/wp-content/uploads/2025/01/INFOGRAFIA_Resultados_Computos_2024.pdf).
Use state-level entities rather than matching renumbered districts. Turnout and candidate
share follow the published source's denominators; the cross-year ticket series is a comparison
of two different Morena–PT-led coalitions, not a standalone party-vote series.
The comparison builds without network to `/compare/mex`, `/compare-mexico.json`, and
`/compare-mexico.csv`.
