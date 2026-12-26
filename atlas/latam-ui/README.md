# Latin America Atlas UI patch

This release layer expands the regional landing page from 19 to 23 selectable countries. The existing Argentina and South America detail pages retain their scope, data and URL routes. The only edits to those pages are shared navigation and masthead/footer branding copy.

## Build

Run this optional snapshot generator from the repository root, using a fresh scratch output path. The normal build uses the committed geography and context snapshots and the explorer source in `latam-ui/explorer/`.

```sh
python3 atlas/latam-ui/build.py --geography atlas/latam-ui/source/ne-countries.geojson --output /tmp/atlas-regional-preview
node --check /tmp/atlas-regional-preview/regional.js
```

Default inputs are the **unmodified 19-country** `atlas/styled/` base, the Natural Earth 1:50m file at the explicit `--geography` path above, and `atlas/latam-data/` country data. `--base`, `--data`, `--geography` and `--output` override these paths. Output is a ten-file patch (the five HTML pages, regional JS/CSS, and three merged JSON files). Do not write output over styled; overlay the patch during release staging. The production builder `atlas/managed/prepare.py` owns the Connect AI link and documentation shell. The existing `<header><p class="eyebrow">Election atlas` shell marker is unchanged.

## Election data inputs

`atlas/styled/regional-votes.json` is the original 19-country input. `atlas/latam-data/votes-extra.json` adds four disjoint countries. `build.py --votes-only` validates and combines them; production then applies `latam-data/official/` updates. The map, pages and MCP read the same resulting `regional-votes.json`. The former merged snapshot under `latam-ui/output/` is generated output, not a third checked-in source.

## Contracts

`votes-extra.json` contains exactly the four ISO keys `MEX`, `CUB`, `DOM`, `HTI`, using the existing regional election schema:
- Country object: `{name, region, blocs, leg, pres, note?, url?}`. Use region `Mexico` for MEX and `Caribbean` for the other three. Missing series are arrays, never synthetic observations.
- Presidential object: `{year, date, runDate, first, run, src, note?, url?}`, with existing four-element candidate rows `[name, ballotLabel, percent, votes]`. Source links are for HTTPS only.
- Legislative object: `{id, year, month, areas, parties, omitted, src?, url?}`. New areas have no mapped boundary; `area[4]` is null or absent until separately audited. District tables remain usable.
- Blocs keep the existing historical source schema and cutoff, with no inferred classifications.

`context-extra.json` is keyed by the same ISO codes, with World Bank indicator IDs for 2023 fields. Omitted fields or nulls stay missing. Country context facts are not voting facts.

No changes are made to the original historical election returns or ADM1 shape indices. Country outline projection matches the earlier regional map, with geometry-derived bounds and explicit zoom for each group. Other places drawn in neutral gray are map context, not included comparison countries. Regions in shareable URLs: `south`, `central`, `mexico`, `caribbean`, and `all`. The UI labels Caribbean as **Selected Caribbean**, not all of the Caribbean or a strict linguistic definition of Latin America; Belize remains in Central America.

## Smoke tests

After generating a scratch snapshot as above, run `node atlas/latam-ui/logic-test.cjs /tmp/atlas-regional-preview` to validate all 23 map hits and key drilldowns without browser dependencies.

Use a complete directory (base assets plus this patch) served over HTTP; the preview server must route `/` to regional.html, as production does. Run `node atlas/latam-ui/smoke.cjs <origin>` with Playwright and its Chromium installed (override with `CHROMIUM_BIN` if needed). The smoke test covers desktop and phone-sized widths, all regions, Mexico's table-only legislative results, latest national result links, and missing Cuba presidential data.
