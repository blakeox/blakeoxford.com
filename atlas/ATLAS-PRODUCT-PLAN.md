# Atlas product plan

This is a living plan for a comparative election atlas across Latin America and the wider Spanish- and Portuguese-speaking world. Coverage must be explicit: a country can be discoverable before its returns or subnational results are available, but an absent dataset must never be presented as zero or as evidence that an election did not occur.

## Current evidence and direction

- The 23-country Latin American map, profiles and timelines exist. A cross-country workspace compares sourced presidential and parliamentary measures across Latin America, Iberia and selected Portuguese-speaking countries, with explicit gaps. Specialized subnational comparisons remain uneven across countries.
- Spain and Portugal have selected parliamentary profiles and comparisons, outside Latin American totals. This does not yet cover the wider Spanish- and Portuguese-speaking world or provide equivalent drilldowns.
- Geographic expansion must explicitly account for the nine [CPLP member states](https://www.cplp.org/estados-membros/): Angola, Brazil, Cabo Verde, Equatorial Guinea, Guinea-Bissau, Mozambique, Portugal, São Tomé and Príncipe, and Timor-Leste. Angola's 2022 national profile, Cabo Verde's 2026 national and constituency-seat profile, Timor-Leste's 2023 national parliamentary profile, and Mozambique's 2024 presidential and constituency-seat profile have merged to main. A Guinea-Bissau 2023 profile and constituency tables have merged to main, with the source discrepancies disclosed; a São Tomé and Príncipe 2026 profile has merged to main. Equatorial Guinea’s 2022 profile has merged to main, including contested-election context and unreconciled geographic totals. Other unindexed cases need sourced national records, electoral-system context, comparable historical series, and local data before being represented as covered. Equatorial Guinea is also Spanish-speaking; do not double-count it or treat language as the only criterion for inclusion.
- The homepage and main navigation link to the cross-country comparison workspace. The coverage ledger lists available country-level comparison routes; review its narrow-screen table and continue improving discovery of geographic drilldowns.
- Source quality, election stage, electoral system, dates, denominator and geographic boundaries constrain valid comparisons. Preserve primary-source links and clear gaps; do not imply that a first-round leader is necessarily the winner, that parliamentary votes are direct presidential votes, or that administrative boundaries are stable across time.
- The national-comparison reconciler excludes partial candidate lists whose recomputed shares differ materially from published shares; use the complete TSE candidate return for Brazil 2022 and official national party totals for Uruguay 2024; the archived maps still omit one candidate or party in each case.

## Execution order

1. **Foundation:** inventory existing datasets, source provenance, geographic coverage and election types; document the scope of each place and the basis for inclusion. Reconcile branch divergence without deleting newer results. Preserve the source-review gates on research PRs.
2. **Core:** make comparison a first-class journey: select countries, inspect comparable measures with dates and denominators, then follow each result to its source and available geographic detail. Support clear empty and partial-coverage states and shareable URLs. Include Latin American countries and Iberian peers without conflating direct presidential and legislative elections. Extend the geographic inventory to the wider Spanish- and Portuguese-speaking world through sourced, reviewable increments.
3. **Stabilization:** validate data reconciliation and links, desktop and mobile journeys, keyboard and no-JavaScript access, reflow, visual hierarchy, and actual failure states. Test with representative countries with different electoral systems and uneven coverage; check that outputs and downloads agree.
4. **Hardening:** maintain explicit source and revision history, uncertainty and electoral-context warnings, coverage boundaries, source checks, and accessible alternatives. Contain each data release and make rollback to a prior verified Worker version possible.
5. **Optimization:** streamline repeatable imports and checks, measure whether users reach comparisons and drilldowns, and simplify navigation based on observed friction. Do not automate unsupervised publication of unverified returns.

## PR and data-source status (2026-12-07)

- Paraguay 2023: the 17-department drilldown has merged to main. The mirror is independently checked against signed TSJE vote tables for all 17 departments. The 2018 layer has merged to main: all 34 contests match signed TSJE tables, except one unprinted San Pedro list verified in the TSJE yearbook. The yearbook includes blank ballots in its valid-vote total; Atlas reports list votes separately.
- Equatorial Guinea 2022: candidate votes reconcile to the African Union combined table, but the government’s 94.9% and its general and diplomatic subtotals do not reconcile with the same national totals. The published profile keeps scopes separate and cites UN reporting of disputed election conditions; a geographic vote breakdown remains unavailable.
- São Tomé and Príncipe 2026: the court's signed national notice has percentages that do not reconcile to its counts; its MCI/PS-PUN count also differs from one published transcription. The reviewed profile calculates shares from the court counts and distinguishes press-reported constituency seats from court-verified votes. Local vote totals remain unindexed.
- Guinea-Bissau 2023: the gazette and commission slides disagree on national turnout, and slides for constituencies 11 and 16 contain arithmetic discrepancies. The published profile preserves and labels the figures; the interrupted 2025 election has no published official result.
- Peru 2026 runoff reference counts and Dominican municipal source extracts are staged as research; Jínova adjudication and election-era geography remain gates for Dominican publication.
- Brazil’s sourced historical timeline, Cabo Verde, Angola and Timor-Leste profiles, cross-country comparison, Costa Rica certified results and the esbuild update have merged to main. Brazil 2022 and Uruguay 2024 complete first-round national comparisons also reached main in #1342. Atlas release 866aff10 is deployed as Worker version cde60126-75ed-4bb6-b658-83214cd996af; live MCP and route checks passed. The first parallel world-profile browser run observed an unstyled intermediate state before its stylesheet loaded; the sequential live run passed.

## Release controls

Work in isolated branches; keep unrelated local changes untouched. Validate the specific changes and required CI before merging. A deployment requires the intended Cloudflare account and a verified build; rollback uses the previous verified Worker deployment, not a tool uninstall. When a dependency, source or authentication check fails, stop the affected release and record the failure and next action.

## Comparison review

Legislative seat summaries are published for indexed Latin American and wider-world elections; the cards distinguish partial renewals, preliminary and secondary-source allocations, and presidential ballots.
