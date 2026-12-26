# Latin America Election Atlas: managed Cloudflare deployment

The Atlas runs at https://atlas.blakeoxford.com on the `blakeoxford-voting-atlas` Worker. Cloudflare Workers Static Assets serves the 23-country map, HTML, fonts, and public datasets directly from the deployed Worker version. The only custom runtime routes are `/mcp` (the maintained Cloudflare Agents SDK handler) and a compatibility redirect from `/index.html` to `/argentina`. The MCP handler reads the same versioned public datasets through the native `ASSETS` binding. No production R2 binding, hand-maintained upload manifest, custom gzip negotiation, or custom ETag code is needed. The old private bucket remains as a rollback dependency only. Do not delete it while keeping the R2 release as a rollback.

## Build and verify

Run from the repository’s `atlas/` directory with the root `.node-version` and Python 3:

```sh
npm ci
npm test
```

`npm test` creates the versionable output with Cloudflare's official CLI and Vite integration, then runs the protocol and route suite against the local Cloudflare runtime. To rebuild without testing, use `npm run build`; to run the checked site locally after building, use `npm run dev`. Deployment does not provision additional infrastructure, enable workers.dev, or enable public preview URLs. Keep the compatibility date and dependency lock pinned and test releases before shipping upgrades.

The build assembles the committed publication snapshots from `styled/` and `latam-ui/output/`, overlays the Atlas Connect page, and lets Cloudflare upload and version the result. Election and demographic source notes are public on the site. New data still needs provenance and validation: do not automate unreviewed merges of official returns, reference geometry, or incompatible denominators.

## Release and verify

Atlas deploys separately from the portfolio. After approval, from a fresh, clean checkout of the exact current `main` commit, run `npm ci`, then `ATLAS_APPROVED_COMMIT=<full SHA> npm run deploy` from `atlas/` with the proper Cloudflare credentials. The command pins the production account, rejects changed or out-of-date source, rebuilds and tests, deploys without provisioning, then checks the live home page, country pages and MCP. Supply `--check-only` to `bash managed/deploy-production.sh` to verify release guards without building or deploying.

The equivalent **Deploy Atlas Worker** GitHub workflow is manual-only and requires the approved full main SHA. A failed smoke check means the release is not verified. Inspect the Cloudflare deployment and follow the rollback section if needed.

## Public MCP request limits

The Atlas Worker applies a Cloudflare Rate Limiting binding to eligible POST requests on `/mcp` and `/mcp/`, including validation failures after the origin and method checks. Requests share a budget of about 120 per minute across both paths, per Cloudflare location and connecting IP. This is an approximate burst guard, not a global quota; people behind a common gateway share a budget. HTML, static assets and browser preflight requests do not use it.

An exceeded budget returns HTTP 429 with `Retry-After: 60`; a binding outage returns 503. Clients should back off and retry, not send parallel retries. At release, verify the account-local namespace `1499261206` is reserved for Atlas; the Worker binding adds no zone-wide rule.

## Homepage and country profiles

The home page at `/` is the editorial entry point built by `home.py`, while `/regional` is the canonical map workspace. Legacy home URLs with map filters or known map anchors redirect in the browser. Home uses the same Natural Earth outlines, election archive, and portfolio theme as the map. Run `python managed/test-home.py <origin>` to check navigation and old bookmarks. The UX review is in `managed/HOME-UX-REVIEW.md`.

`/countries` is the country directory, with permanent three-letter routes such as `/countries/arg`. Country profiles are built by `managed/countries` from the Atlas archive, including historical trends, presidential round details, legislative constituency coverage, and country context where available. Argentina keeps its separate 2023 provincial and voting-circuit tools. No pages imply unsupported coverage.

## Regional map explorer

The live map workspace source is `latam-ui/explorer/regional.{html,css,js}`. The production builder copies the JS and CSS to versioned URLs; bump the suffix in the HTML and builder when shipping incompatible changes. Build-time vote inputs are documented in the [regional data guide](../latam-ui/README.md#election-data-inputs); the published snapshot still supplies context and geography. Run `python managed/test-regional.py <origin>` for the browser smoke test with the same Playwright setup as the navigation test.

## Recent elections

`/elections` is a static index of every presidential and lower-house record since 2020 in the existing regional elections dataset. `recent.py` generates it at build time from the same dataset as the map and MCP, so updates to that dataset appear in the index without separate editing. Unknown election dates are shown as year-only. It is an archive index, not a live election feed.

## Navigation

On phones the header keeps direct Map, Countries and Recent elections links visible. Countries has a progressive-enhancement name filter (all 23 links remain available without JavaScript). The regional map uses real SVG links to country profiles; “Highlight on map” is a separate analysis control. Each profile links back to all countries and to a highlighted map view. Run `python managed/test-wayfinding.py <origin>` to verify the round-trip, including keyboard interaction.

Edit `navigation.py` to update destinations and labels on every Atlas page. `prepare.py` renders the shared header at build time; the menu uses native HTML disclosures, with a small script for the mobile toggle and Escape behavior. Colors and typography use the same theme tokens as the rest of the Atlas. The portfolio links are in the footer.

Run the full Chromium suite locally from `atlas/` after `npm ci`:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m playwright install chromium
npm run build
.venv/bin/python managed/run-browser-tests.py
```

Atlas Browser CI runs the same suite on relevant PRs. The runner starts and stops a loopback-only Worker. Pass test basenames to run a subset, or set `CHROMIUM_BIN` for a non-default executable.

## Rollback

Use Workers & Pages → blakeoxford-voting-atlas → Deployments to roll back to the immediately previous verified version. Production URLs stay the same. The prior R2 release is version `db5e7b26-c8ae-4c94-94de-6c8b11e513f7` and remains deployable without DNS changes.

### Brazil state executive results

Governor results use the two [TSE 2022 archives](https://dadosabertos.tse.jus.br/dataset/resultados-2022) cited by name, URL and SHA-256 in `governors-bra-2022.json`. Download the candidate and ballot-total ZIPs and save them as `votacao_candidato_munzona.zip` and `detalhe_votacao_munzona.zip` in a scratch directory. Run `python3 managed/extract-governors.py <scratch-dir> > managed/governors-bra-2022.json` from `atlas/`, then `npm test`. TSE periodically regenerates the archives; after a changed hash, review the vote and turnout differences before promoting. The extractor matches the regular statewide election dates and excludes supplemental elections. Read the ballot flags before assuming a candidate vote is valid.
