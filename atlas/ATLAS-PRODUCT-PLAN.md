# Atlas product plan

This is a living plan for a comparative election atlas across Latin America and the wider Spanish- and Portuguese-speaking world. Coverage must be explicit: a country can be discoverable before its returns or subnational results are available, but an absent dataset must never be presented as zero or as evidence that an election did not occur.

## Current evidence and direction

- The 23-country Latin American map, profiles and timelines exist. A cross-country workspace compares sourced presidential and parliamentary measures across Latin America, Iberia and selected Portuguese-speaking countries, with explicit gaps. Specialized subnational comparisons remain uneven across countries.
- Spain and Portugal have selected parliamentary profiles and comparisons, outside Latin American totals. Portugal has constituency returns for 2024 and 2025; maps, earlier years, and equivalent drilldowns elsewhere remain gaps.
- Geographic expansion must explicitly account for the nine [CPLP member states](https://www.cplp.org/estados-membros/): Angola, Brazil, Cabo Verde, Equatorial Guinea, Guinea-Bissau, Mozambique, Portugal, São Tomé and Príncipe, and Timor-Leste. Angola's 2022 national profile, Cabo Verde's 2026 national and constituency-seat profile, Timor-Leste's 2023 national parliamentary profile, and Mozambique's 2024 presidential and constituency-seat profile have merged to main. A Guinea-Bissau 2023 profile and constituency tables have merged to main, with the source discrepancies disclosed; a São Tomé and Príncipe 2026 profile has merged to main. Equatorial Guinea’s 2022 profile has merged to main, including contested-election context and unreconciled geographic totals. Other unindexed cases need sourced national records, electoral-system context, comparable historical series, and local data before being represented as covered. Equatorial Guinea is also Spanish-speaking; do not double-count it or treat language as the only criterion for inclusion.
- The homepage and main navigation link to the cross-country comparison workspace. The coverage ledger lists available country-level comparison routes; the mobile layout and direct geographic-result links were deployed in release 3989b0be.
- Source quality, election stage, electoral system, dates, denominator and geographic boundaries constrain valid comparisons. Preserve primary-source links and clear gaps; do not imply that a first-round leader is necessarily the winner, that parliamentary votes are direct presidential votes, or that administrative boundaries are stable across time.
- The national-comparison reconciler excludes partial candidate lists whose recomputed shares differ materially from published shares; use the complete TSE candidate return for Brazil 2022 and official national party totals for Uruguay 2024; the archived maps still omit one candidate or party in each case.

## Execution order

1. **Foundation:** inventory existing datasets, source provenance, geographic coverage and election types; document the scope of each place and the basis for inclusion. Reconcile branch divergence without deleting newer results. Preserve the source-review gates on research PRs.
2. **Core:** make comparison a first-class journey: select countries, inspect comparable measures with dates and denominators, then follow each result to its source and available geographic detail. Support clear empty and partial-coverage states and shareable URLs. Include Latin American countries and Iberian peers without conflating direct presidential and legislative elections. Extend the geographic inventory to the wider Spanish- and Portuguese-speaking world through sourced, reviewable increments.
3. **Stabilization:** validate data reconciliation and links, desktop and mobile journeys, keyboard and no-JavaScript access, reflow, visual hierarchy, and actual failure states. Test with representative countries with different electoral systems and uneven coverage; check that outputs and downloads agree.
4. **Hardening:** maintain explicit source and revision history, uncertainty and electoral-context warnings, coverage boundaries, source checks, and accessible alternatives. Contain each data release and make rollback to a prior verified Worker version possible.
5. **Optimization:** streamline repeatable imports and checks, measure whether users reach comparisons and drilldowns, and simplify navigation based on observed friction. Do not automate unsupervised publication of unverified returns.

## PR and data-source status (2026-12-07)

- Paraguay 2023: a signed national presidential list supplement has merged to main; its 13 lists reconcile to 2,939,087 list votes, with blank and invalid ballots separate. The 17-department drilldown has merged to main. The mirror is independently checked against signed TSJE vote tables for all 17 departments. The 2018 layer has merged to main: all 34 contests match signed TSJE tables, except one unprinted San Pedro list verified in the TSJE yearbook. The yearbook includes blank ballots in its valid-vote total; Atlas reports list votes separately.
- Equatorial Guinea 2022: candidate votes reconcile to the African Union combined table, but the government’s 94.9% and its general and diplomatic subtotals do not reconcile with the same national totals. The published profile keeps scopes separate and cites UN reporting of disputed election conditions; a geographic vote breakdown remains unavailable.
- São Tomé and Príncipe 2026: the court's signed national notice has percentages that do not reconcile to its counts; its MCI/PS-PUN count also differs from one published transcription. The reviewed profile calculates shares from the court counts and distinguishes press-reported constituency seats from court-verified votes. Local vote totals remain unindexed.
- Guinea-Bissau 2023: the gazette and commission slides disagree on national turnout, and slides for constituencies 11 and 16 contain arithmetic discrepancies. The published profile preserves and labels the figures; the interrupted 2025 election has no published official result.
- Ecuador first rounds: a 2023 CNE proclamation and the EU mission’s complete 2025 candidate table have merged to main for comparable first-round results. The EU turnout table and a CNE-sourced academic table differ by 4,078 voters; comparisons use only the sum of candidate votes and do not compute turnout.
- Guatemala 2023: final first-round and runoff counts have merged to main with candidate identities from the EU observation mission. The separate archive map uses different counts; local geographic returns still need reconciliation. The mission excludes its separately listed invalid votes from the first-round ballots-cast denominator.
- Country profiles and CSV downloads: reviewed Brazil, Uruguay, Paraguay, Guatemala and Ecuador national supplements are connected to the profile journey in release 3989b0be; the independent archive map retains its own data and provenance. This does not resolve missing subnational results.
- Dominican municipal source extracts are staged as research; Jínova adjudication and election-era geography remain gates for Dominican publication.
- Brazil’s sourced historical timeline, Cabo Verde, Angola and Timor-Leste profiles, cross-country comparison, Costa Rica certified results and the esbuild update have merged to main. Brazil 2022 and Uruguay 2024 complete first-round national comparisons also reached main in #1342. Atlas release 3989b0be was deployed as Worker version 24075bac-81eb-480a-8c86-12fd2c3bad4d; live MCP and route checks passed. The first parallel world-profile browser run observed an unstyled intermediate state before its stylesheet loaded; the sequential live run passed.

- Portugal constituency returns: the 2024 and 2025 dataset covering all 22 constituencies is deployed in release 862d9023. The CNE notes accounting corrections and overseas register discrepancies; list identities and rejected candidacies must remain distinct. Boundary maps and additional years remain gaps.

- Cross-country journey: direct geographic links and explicit local-data gaps are connected to the coverage ledger in release 3eab02da, so comparison readers can reach indexed drilldowns without searching through country profiles.

- Comparison readability: an aligned two-country election snapshot is deployed, preserving election dates, denominators, contested-seat scope, and links to detailed sources. It does not equate presidential votes with legislative seats.

- Chile 2021 and 2025: certified first-round national and regional returns and the existing runoff records are deployed in profiles and comparisons. The 2021 tribunal decision contains a prose typo; its table and workbook agree. Voting rules differ between cycles.

## Release controls

Work in isolated branches; keep unrelated local changes untouched. Validate the specific changes and required CI before merging. A deployment requires the intended Cloudflare account and a verified build; rollback uses the previous verified Worker deployment, not a tool uninstall. When a dependency, source or authentication check fails, stop the affected release and record the failure and next action.

## Comparison review

Legislative seat summaries are published for indexed Latin American and wider-world elections; the cards distinguish partial renewals, preliminary and secondary-source allocations, and presidential ballots.

- Portugal and Cabo Verde presidential elections: adding official 2026 national comparisons and Cabo Verde constituency detail, retaining published accounting discrepancies and overseas scope. Portugal’s runoff includes CNE-documented omissions; no adjusted counts are inferred.

- Haiti 2016: the CEP preliminary scan provides all ten departments, 27 candidates and no-candidate choices. This geographic table differs from the January 2017 final national tally and must remain explicitly preliminary; the final geographic breakdown is not indexed.

- Panama 2024: integrating the tribunal’s complete presidential returns for 12 published geographic groupings, 39 circuits and a separate advance-vote category. Combined comarca boundaries and source percentage errors remain explicit; the official national tally reconciles to the proclamation.

- Guatemala 2023 local results: FOCO's tabulation of tribunal preliminary reporting covers 22 departments, with the Central District separate. Overseas voting is excluded from the local view; blank and invalid ballots are combined. FOCO's national figures differ from certified national results, which remain separate.

- Timor-Leste 2022: adding court-certified presidential rounds and Ministry of State Administration runoff votes for 13 domestic areas and five overseas locations. The court omits abandoned ballots from its published accounting breakdown; the observation report records them separately. First-round local counts and parliamentary local results remain gaps.

- Bolivia 2025: adding the tribunal’s official national first-round and runoff counts and runoff results for nine departments, 22 overseas countries and their 66 reported locations. Domestic municipality results and first-round local returns remain gaps in this view; the annulled 2019 election remains excluded.

- Honduras 2025: adding the declared national presidential candidate totals with the incomplete 98.18% record coverage visible in comparison and profile downloads. The gazette truncates its percentages; Atlas recomputes shares from the candidate totals. Verified presidential department results and any later reconciliation remain open research, not inferred geographic coverage.

- Spain 2023: adding certified Congress seat allocations across all 52 constituencies, reconciled to the 350-seat national allocation. This seat-only view does not imply that all competing lists or votes are indexed. The later 2026 election remains separate pending a certified national return.

- Peru 2026: adding the JNE's signed first-round national return and organization totals for 25 domestic areas and five overseas continents, plus the certified national runoff. Every area and organization reconciles to the national return; votes for the excluded PTE-Perú ticket were assigned to invalid ballots. The first-round and runoff tables do not imply that finer local results are indexed.

- Comparison recovery: preserve selection changes in browser history, explain unavailable country codes in shared links, and identify the all-country fallback when JavaScript is disabled. Validate Back, Forward, reset, shared links, keyboard use and mobile reflow before release.

- Peru 2026 runoff: add the signed JNE proclamation's 25 domestic areas and five overseas continents, reconciled by organization and ballot category to the certified national result. Keep the two rounds distinct and retain the gap for provinces and districts. A separate ONPE-derived secondary site reports different figures for some areas, so the signed JNE proclamation is the authority for this view.

- Costa Rica 2026: add TSE presidential returns for seven provinces, 84 cantons and 492 administrative districts, plus an overseas total. The workbook's Heredia summary sheet has erroneous Esperanza Nacional cells; use its electoral-district sheets and cross-check all cantons against its separate canton table. The workbook's corrected electorate differs from the declaration, so disclose the discrepancy and avoid comparing turnout. Overseas country detail remains a gap.

- Costa Rica 2022 and 2026 comparison: add the TSE's complete 25-party first-round return and seven-province, 82-canton and 488-district breakdown, then include both 2022 and 2026 in same-stage national comparison. The 2022 workbook's corrected blank-ballot count is inconsistent in two summary rows and its Guanacaste district sheet omits Matambú; reconcile against the corrected canton and electoral-district sheets. The 2022 geographic view uses party labels and does not assume unchanged boundaries.
