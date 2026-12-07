# Argentina electoral history
The chronology is manually curated from linked primary records and openly available original historical research. It begins with a provincial precursor and the 1826 selection by Congress, not a national popular election. 1854 and 1860 refer to the convention used by the cited historical table; sources assigning an earlier election stage to 1853 or 1859 are not combined as separate events. The 1862 college share is withheld because source definitions disagree.

Dates can be exact ISO dates or years, never invented months or days. Interruption ranges overlap transition ballots by design: a vote does not mean the old regime ended that day. The Guide does not index every parliamentary or provincial election. Keep verified election figures in the stage and denominator named by their source, not as a single vote-share series. For 1983 and 1989, national DINE workbooks are in the sources (1983 uses the embedded spreadsheet). 2019 national certified figures are the GENERAL tab, separate from provisional district totals used in Compare. The 1916–1928 and 1958–1973 figures come from the works cited on the relevant cards; publishing the leading ticket does not claim complete party results.

Run `python managed/prepare.py` to build the history page and its JSON. Run `CHROMIUM_BIN=<chromium> python managed/test-history-browser.py <base-url>` against Cloudflare dev for the no-JavaScript route, source links, and responsive layout.

## Chile: selected electoral chronology and the 1988 plebiscite

Chile’s track covers selected events from the 1810 electoral rule to the March 1990 handover. Early congressional or electoral-college selection, direct voting, military rule, restricted consultations and transition plebiscites are shown as distinct events. The December 1989 elections precede the March handover.

The 1988 results use the Tribunal Calificador de Elecciones definitive ruling. The national total and all 13 regional rows reconcile, including blank and invalid ballots. The Biobío registration count is the published national count less the 12 legible regional counts. Use historical reporting regions, not present-day regional polygons. The HTML table shows the two options and their margin; full denominators and counts are in the JSON download.

The adjudicated 1925 data show the two named candidates by 22 historical provinces (no provincial turnout inferred). The separate national `dispersos` bucket includes ballots for other names, blank ballots and invalid ballots. The 1989 ministry table transcribes Tricel data and reports valid votes only. No absent total or geographic boundaries are inferred.

## Shared country timelines

Brazil's extended history covers selected events from the 1821 Portuguese Cortes through the 1993 plebiscite. It distinguishes direct and indirect presidential selection, the Estado Novo suspension, voting under military rule, and the 1985 handover. It is a sourced chronology, not a complete election results dataset. The page and JSON are linked from Brazil's archive timeline.

The build generates `/timelines`, a timeline for each country in the regional archive, and a JSON export next to each page. Data comes from the existing presidential and lower-house archives, plus separately sourced institutional records for Cuba. The index reflects the input dataset automatically as coverage grows. Month-only and year-only dates are kept at their original precision; the listing order within a partial date does not establish the actual order of events. Source notes and the dedicated Argentina and Chile chronologies remain separate from the comparative archive. Never infer no elections, dictatorship, or zero votes from an absent record.

### Congressional coverage
- Country timelines keep CLEA constituency coverage and its limitations alongside a chamber-specific view. Selected national electoral authority records add exact dates, Senate contests, and seats at stake. These counts are not party results or total membership; missing values are omitted.
- A verified national lower-house poll enriches a matching Atlas record only within the same calendar month; the original constituency result link and coverage note remain. The national sources, a distinct rules link when useful, and any preliminary-return status also travel in the JSON export.
- An absent Senate record means no archived row for that chamber, not that a country necessarily lacks a Senate. No party seat totals are inferred from partial returns.

### Historical exceptions and archive coverage

`coverage.json` records selected dates from the Argentina and Chile chronologies. Its three statuses are `election_interruption` (regular election for the named office or chamber did not take place), `restricted_ballot` (a ballot occurred but competition or oversight was restricted), and `archive_gap` (an individually sourced election occurred but the regular timeline has not indexed its returns). An interruption’s end date is the resumption ballot, not necessarily the transfer of power. Plebiscites can occur inside an interruption of regular elections. The renderer retires a specific archive-gap note when the same office/date has been indexed; it never generates gap claims from missing years. These annotations appear in the timeline and JSON, not as congressional results or in record totals.

After generating assets, run `python managed/history/test_coverage.py` to verify rendered annotations and that normal election routes keep their existing counts.
