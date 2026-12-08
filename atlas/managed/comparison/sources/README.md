# Brazil 2022 first-round supplement

The PPEG archive snapshot in the Atlas omits one candidate from Brazil's 2022 first round. The comparison view uses the complete TSE candidate return instead; it does not rewrite the archive or imply that the archive map has complete candidate coverage.

`brazil-2022-first.json` records the official archive URL, digest, member, candidate totals and valid-vote denominator. To reproduce the check, download the ZIP from the URL recorded there and run:

```sh
python3 atlas/managed/comparison/sources/extract_brazil_2022.py /path/to/votacao_candidato_munzona_2022.zip
```

The verifier checks the digest, first-round national election and office codes, election date, valid-vote destination, all 27 states plus overseas (`ZZ`), candidate labels and vote totals. TSE can regenerate archives, so a digest mismatch requires source review before changing the pin. The original archive map may still omit Léo Péricles; the supplement is used only in comparison outputs.

# Uruguay 2024 first-round supplement

The PPEG snapshot omits Partido Avanzar Republicano. The electoral court's signed Act 10755 and the national statistics agency's table give all 11 national party totals, including 1,909 votes for that party and 2,324,147 votes in total. The statistics table defines this denominator as votes for parties and excludes ballots containing only a referendum choice. The official journal identifies Felipe Martín Pérez Banchero as the party's presidential candidate. The comparison supplement records these sources and leaves the incomplete archive and map unchanged.

# Paraguay 2023 presidential supplement

`paraguay-2023-first.json` transcribes all 13 list totals from the signed TSJE Acuerdo y Sentencia 15/2023, printed page 82 (PDF page 83), archived by Paraguay's legislative digest. The source SHA-256 pins the 112-page scanned copy reviewed. The 2,939,087 list votes plus 68,288 blank and 13,694 invalid ballots equal 3,021,069 ballots cast. The signed table labels lists rather than individual candidates, so the comparison uses list names and explicitly identifies them as such. The incomplete archive and its map are unchanged.

# Ecuador 2023 and 2025 first rounds

`ecuador-2023-2025-first.json` records the eight candidate totals in the CNE's 2023 definitive proclamation and the 16 candidate totals printed in the EU Election Observation Mission's 2025 final report. The 2023 proclamation embeds a results report labeled preliminary. For 2025, the signed CNE proclamation independently confirms the leading two totals, and a CNE-sourced academic table corroborates all 16 and the 10,251,189 valid-vote total. The EU report's separate turnout table gives 11,264,489 voters; the academic table's valid, blank and invalid votes sum to 11,260,411, a 4,078 difference. We do not calculate turnout or reconcile those totals by assumption. The comparison denominator is explicitly the sum of candidate votes.

# Guatemala 2023 presidential rounds

`guatemala-2023-first.json` transcribes all 22 organization totals from the signed TSE declaration 1328-2023 (PDF page 2; SHA-256 pinned in the file). The EU election observation mission final report (annex 5) supplies candidate identities and corroborates the counts. The EU report says its 56,832 separately listed invalid votes are not included in the 5,565,598 ballots-cast denominator; we use only the 4,212,460 valid candidate votes and do not calculate turnout. TSE declaration 1659-2023 states the runoff winner received 2,442,718 votes; the EU report's final runoff table supplies both candidates and the 4,010,382 total. Its other runoff ballot statistics are marked preliminary and are not used. The archive map retains different archived counts and is not linked from the supplemented results.
