# Latin America Election Atlas

Public project: https://atlas.blakeoxford.com. Explore national elections, historical voting blocs, constituency results where available, and country context across 23 Latin American countries. Spain and Portugal are separate Iberian peers, not part of the regional counts.

## Comparison and legislative coverage

- Country profiles preserve the selected election when switching between results, timeline, congress, comparison and the map where supported.
- The coverage ledger shows what is comparable, sourced, provisional, or not yet indexed. National presidential comparisons use compatible stages and report the denominator; Mexico uses INE federal-entity totals rather than comparing reconfigured districts. Both include downloadable data and a no-JavaScript view.
- Congressional coverage separates seats at stake from seats won by party and does not infer control from partial renewals. Historical timeline annotations distinguish documented interruptions, restricted ballots and results not yet indexed.
- The Iberian peer pages provide selected parliamentary results and democratic transitions with separate source links and JSON exports; they do not change the Latin America map or MCP coverage.

## Build

Use the Node release pinned in the root `.node-version` and Python 3.
The npm workspace and its lockfile are separate from the portfolio’s pnpm workspace.

```sh
npm ci
npm test
npm run dev
```

Atlas CI runs `npm test` and an Atlas-only dependency audit on relevant changes.
The Atlas CI job also checks the opted-in Python data boundaries with mypy (see `pyproject.toml` and `requirements-types.txt`). This is incremental: type checks cover annotated functions in the country, comparison, world, and timeline builders.
The test command discovers `test_*.py` unit modules in the managed package and its comparison, country, and Iberian packages. It also runs standalone data checks and the local Worker integration suite. Python Playwright scripts are separate browser checks.

[Deployment, testing and rollback](managed/README.md) · [Homepage UX review](managed/HOME-UX-REVIEW.md)

## Public MCP and search discovery

Atlas MCP is public and read-only. The Worker accepts browser requests from the Atlas origin and allows requests without an Origin header for non-browser MCP clients. The origin check is not authentication. JSON request bodies are capped at 32 KiB; the local MCP tests assert that disallowed origins and oversized bodies are rejected. Rejected requests do not change election data.

Atlas CI audits the separate npm workspace at high severity and above. The repository security workflow checks tracked files for credential patterns; it is not a substitute for keeping tokens out of the repository.

The sitemap covers canonical HTML routes, excluding errors, redirects, and API endpoints. Leave sitemap modification dates absent when there is no verified date of a substantive page change. Election dates, file checkout times, and rebuild times do not establish that date.

The canonical deploy builds static assets and the read-only MCP Worker from this checkout. Local build output, runtime state, historical deployment binaries and secrets are intentionally excluded. The datasets checked into the publication snapshot already drive the public Atlas. All election dates, source methods and coverage limits should be validated against the underlying records before publishing additions. [Sources and coverage](https://atlas.blakeoxford.com/regional#atlas-methodology).

To regenerate the optional regional publication inputs after source updates, see [Latam UI build](latam-ui/README.md) and the instructions in the data preparation script. Raw third-party archives are not part of this snapshot.
